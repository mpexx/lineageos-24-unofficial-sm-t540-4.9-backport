"""Check the isolated test builds without initiating a flash."""
from pathlib import Path
import os
import runpy
import subprocess as sp

root = Path(__file__).resolve().parents[3]
os.chdir(root)
decode = runpy.run_path("tablet/qsee/status.py")["decode"]
work = root / "work"
for profile, vm_status in (("lifecycle", "assembled"), ("sessions", "offline"), ("kmprobe", "factoryoffline"), ("entropy", "rngoffline"), ("halcheck", "haloffline"), ("kmcheck", "haloffline")):
    folder = work/profile
    sp.run(["sha256sum", "-c", "SHA256SUMS"], check=True, cwd=folder)
    sp.run(["avbtool", "verify_image", "--image", "boot.img", "--key", "../avb.pem"],
           check=True, cwd=folder)
    sp.run(["cmp", work/"qsee/board.dtb", folder/"board.dtb"], check=True)
    for offset in ["80000", "11c000", "10c000"]:
        log = (folder/f"virt-{offset}.log").read_text(errors="replace")
        result, = [line for line in log.splitlines() if line.startswith("T540-ACK618-QSEE-")]
        if (result != f"T540-ACK618-QSEE-unreported-unknown-no-qtee-na-km-{vm_status}" or
                decode(result) != 4 or "T540 QSEE RAM TEST PASS" not in log or
                "reboot: Power down" not in log or "Kernel panic" in log or
                "module verification failed" in log):
            raise SystemExit(f"Unexpected result for {profile} at {offset}")
sp.run(["cmp", work/"sessions/Image", work/"lifecycle/Image"], check=True)
sp.run(["cmp", work/"sessions/Image", work/"kmprobe/Image"], check=True)
sp.run(["cmp", work/"sessions/Image", work/"entropy/Image"], check=True)
sp.run(["cmp", work/"sessions/Image", work/"halcheck/Image"], check=True)
sp.run(["cmp", work/"sessions/Image", work/"kmcheck/Image"], check=True)
for status, rc in [("kmverified", 0), ("kmverifiednodelete", 0), ("kmverifiednodelete-shared0-clock0", 0), ("kmverifiednodelete-shared0-clock-1000", 4), ("kmsignnodelete", 4), ("kmgenerate", 4), ("kmverified-listener10", 4),
                   ("halentropy", 0), ("halentropy-listener11", 4), ("configfailed", 4),
                   ("rngok", 0), ("rngok-listener8192", 4), ("rngresult-64", 4),
                   ("factoryblocked",0),("layout",4),("nosend",4),("factoryoffline",4),
                   ("cycle",0),("sessions",0),("notfound",1),("loadfail",4),("retain",4),("residual",4)]:
    if decode("T540-ACK618-QSEE-0x1400000-skipped-no-qtee-na-km-"+status) != rc:
        raise SystemExit(f"Incorrect classification for {status}")
for bad in ("T540-ACK618-QSEE-unreported-unknown-no-qtee-na-km-sessions",
            "T540-ACK618-QSEE-0x1400000-skipped-no-qtee-na-km-cycle-extra"):
    try:
        decode(bad)
    except ValueError:
        continue
    raise SystemExit("Accepted an invalid descriptor")
print("Diagnostic BOOT checks passed. Hardware must be tested separately.")
