#!/usr/bin/env python3
"""Boot a verified VM build with no network or physical disks. Capture real QEMU scanouts."""
from pathlib import Path
import argparse, hashlib, json, os, threading, struct, subprocess as sp, time

base = Path(__file__).resolve().parents[1]
lab = Path(os.environ.get("T540_LINUX",base / "../../../../sm-t540-linux")).resolve()
work = base / "work"
vm = work / "vm"
images = vm / "images"
os.chdir(vm)
parser = argparse.ArgumentParser()
parser.add_argument("--seconds",type=int,default=300)
parser.add_argument("--display",choices=("none","gtk","sdl"),default="none")
parser.add_argument("--width",type=int,default=800)
parser.add_argument("--height",type=int,default=480)
opt = parser.parse_args()
if (vm/"disk.sums").read_bytes() != (images/"SHA256SUMS").read_bytes():
    raise SystemExit("Run vm/prepare.sh for this build")
vb = (images/"vbmeta.img").read_bytes()
size = 256 + sum(struct.unpack_from(">QQ",vb,12))
digest = hashlib.sha256(vb[:size]).hexdigest()
args = ("console=ttyAMA0 earlycon rdinit=/init printk.devkmsg=on loglevel=8 enforcing=1 "
        "androidboot.vm_console=1 androidboot.hardware=gtactivexlwifi androidboot.boot_devices=any "
        f"androidboot.vbmeta.size={size} androidboot.vbmeta.digest={digest} "
        "androidboot.vbmeta.hash_alg=sha256 androidboot.veritymode=enforcing panic=1")
os.environ["TMPDIR"] = str(vm)
if (vm/"usr/lib/qemu").exists():
    os.environ.setdefault("QEMU_MODULE_DIR", str(vm/"usr/lib/qemu"))
qemu = os.environ.get("QEMU",str(lab/"work/usr/bin/qemu-system-aarch64"))
for path in ("uart.in","uart.out"):
    if not Path(path).exists():
        os.mkfifo(path,0o600)
    if not Path(path).is_fifo():
        raise SystemExit("Expected a serial FIFO")
rx = os.open("uart.out",os.O_RDWR)
tx = os.open("uart.in",os.O_RDWR)
def read_console():
    with open("boot.log", "wb", buffering=0) as log:
        while chunk := os.read(rx,65536):
            log.write(chunk)

cmd = [qemu,"-machine","virt","-global","virtio-mmio.force-legacy=false","-cpu","max",
       "-smp","8","-m","4096","-nodefaults","-nic","none","-no-reboot",
       "-device",f"virtio-gpu-device,xres={opt.width},yres={opt.height}",
       "-device","virtio-keyboard-device","-device","virtio-tablet-device",
       "-device","virtio-rng-device","-display",opt.display,"-serial","pipe:uart",
       "-qmp","stdio","-kernel","images/Image",
       "-initrd","images/initrd.gz","-append",args,
       "-drive","if=none,file=disk,format=raw,id=disk0,snapshot=on",
       "-device","virtio-blk-device,drive=disk0"]
with sp.Popen(cmd, stdin=sp.PIPE,stdout=sp.PIPE,text=True) as proc:
    threading.Thread(target=read_console,daemon=True).start()
    def request(command, **kw):
        proc.stdin.write(json.dumps(dict(execute=command,arguments=kw))+"\n")
        proc.stdin.flush()
        for line in proc.stdout:
            msg=json.loads(line)
            if "return" in msg: return
            if "error" in msg: raise RuntimeError(msg)
        raise EOFError
    try:
        request("qmp_capabilities")
        start=time.monotonic()
        while proc.poll() is None and time.monotonic()-start < opt.seconds:
            time.sleep(5)
            if Path("stop").exists():
                Path("stop").unlink()
                break
            if Path("console.in").exists():
                os.write(tx, Path("console.in").read_bytes()+b"\n")
                Path("console.in").unlink()
            request("screendump",filename="screen.tmp.ppm")
            os.replace("screen.tmp.ppm","screen.ppm")
            print(round(time.monotonic()-start),hashlib.sha256(Path("screen.ppm").read_bytes()).hexdigest()[:12],flush=True)
    except (BrokenPipeError,EOFError):
        pass
    finally:
        if proc.poll() is None: proc.terminate()
