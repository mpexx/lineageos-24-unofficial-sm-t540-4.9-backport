"""Exercise the radio actions from packed init text, without a radio or sockets."""
import collections
import pathlib
import sys


actions, services = {}, {}
for line in pathlib.Path(sys.argv[1]).read_text().splitlines():
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    if line.startswith("on "):
        body = actions[tuple(line[3:].split(" && "))] = []
    elif line.startswith("service "):
        body = services[line.split()[1]] = []
    else:
        body.append(line.strip())

assert len(services) == 8
assert all({"disabled", "oneshot"}.issubset(commands) for commands in services.values())
auto = "start vendor.t540_watch" in actions[("boot",)]
assert ("timeout_period 120" in services["vendor.t540_watch"]) == (not auto)
assert "capabilities NET_BIND_SERVICE SETUID SETGID" in services["vendor.rmt_storage"]


class Trial:
    def __init__(self):
        self.props = {}
        self.started = []
        self.loads = 0
        for event in ("init", "post-fs-data", "early-boot", "boot"):
            self.dispatch(event)
        assert self.started == (["vendor.t540_watch"] if auto else []) and not self.loads

    def dispatch(self, event):
        events = collections.deque([event])
        for _ in range(80):
            if not events:
                return
            name = events.popleft()
            if "=" in name:
                prop, value = name.split("=", 1)
                self.props[prop] = value
                name = "property:" + name
            for conditions, commands in actions.items():
                # Actions with an explicit event only run on that event.
                if name not in conditions or (not conditions[0].startswith("property:")
                                               and conditions[0] != name):
                    continue
                if any(c != name and self.props.get(c[9:].split("=")[0]) != c.split("=")[1]
                       for c in conditions):
                    continue
                for command in commands:
                    op, *args = command.split()
                    if op == "setprop":
                        events.append("=".join(args))
                    elif op == "trigger":
                        events.append(args[0])
                    elif op == "start":
                        self.started.append(args[0])
                        events.append("init.svc." + args[0] + "=running")
                    elif op == "stop":
                        # Even a repeated stop may publish the stopped property.
                        events.append("init.svc." + args[0] + "=stopped")
                    elif op == "write" and args[0].endswith("/boot_wlan"):
                        self.loads += 1
        raise AssertionError("radio event loop")

    def check_stopped(self):
        assert self.props["vendor.t540.radio.state"] == "stopped"
        assert all(self.props["init.svc." + s] == "stopped" for s in self.started)
        before = len(self.started)
        self.dispatch("debug.t540.radio.request=once")
        self.dispatch("vendor.t540.rmt.ready=1")
        assert len(self.started) == before


for failed in ("t540_watch", "rmt_storage", "tftp_server", "pd_mapper", "timeout", "stop"):
    t = Trial()
    t.dispatch("debug.t540.radio.request=once")
    assert t.started == ["vendor.t540_watch"]
    if failed != "t540_watch":
        t.dispatch("vendor.t540.radio.guarded=1")
        assert "vendor.rmt_storage" in t.started and "vendor.per_mgr" not in t.started
    if failed in ("timeout", "stop"):
        t.dispatch("vendor.t540.rmt.ready=1")
        assert t.started[-3:] == ["vendor.per_mgr", "vendor.per_proxy", "cnss-daemon"]
        assert t.loads == 1
        t.dispatch("debug.t540.radio.request=stop" if failed == "stop"
                   else "init.svc.vendor.t540_watch=stopped")
    else:
        t.dispatch(f"init.svc.vendor.{failed}=stopped")
        assert not t.loads and "vendor.per_mgr" not in t.started
    t.check_stopped()
print("PASS", "automatic boot" if auto else "idle boot",
      "with preparation failures, guard exit, stop and no retrigger (init model)")
