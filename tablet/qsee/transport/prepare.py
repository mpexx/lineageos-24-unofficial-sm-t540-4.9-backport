"""Rebase only the SCM and MDT changes onto a private copy of the tablet ACK."""
import hashlib
from pathlib import Path
import re
import shutil
import subprocess as sp

root = Path(__file__).resolve().parents[3]
work = root / "work/qsee/transport"
work.mkdir(parents=True, exist_ok=True)
ack = root / "work/tablet618"
src = work / "linux"
base = "8cd9520d35a6c38db6567e97dd93b1f11f185dc6"
tip = "4855f9e2f0a1e44e32404c7c4ce56e5052fd04ce"
rev = "2f3e382098ef130bec6414b2defdd53252d32848"
diff = work / "tee.diff"
if not diff.exists():
    sp.run(["curl", "-fsSL", "--max-time", "90", "-H", "Accept: application/vnd.github.diff",
            f"https://api.github.com/repos/wrobelda/linux/compare/{base}...{tip}",
            "-o", diff], check=True)
if hashlib.sha256(diff.read_bytes()).hexdigest() != "6efd0b5fc73b6d0bad38c1f50d47077a4718169be6ab32fa0c8871b6f76fae74":
    raise SystemExit("Unexpected QSEECom diff")
if not src.exists():
    sp.run(["git", "clone", "--quiet", "--local", "--no-hardlinks", str(ack), str(src)], check=True)
if src.resolve() == ack.resolve() or src.is_symlink():
    raise SystemExit("Expected isolated test tree")
if sp.check_output(["git", "rev-parse", "HEAD"], cwd=src, text=True).strip() != rev:
    raise SystemExit("Unexpected ACK revision")

# Only apply explicitly selected hunks. Keep ACK platform matching, DMA policy,
# public UAPI and TEE devices unchanged. Re-anchor against the pinned kernel.
selected = {
    "drivers/firmware/qcom/qcom_scm.c": [1,108,2095,2112,2129,2230],
    "drivers/soc/qcom/mdt_loader.c": [292,5,51,138],
    "include/linux/firmware/qcom/qcom_scm.h": [6,167,180,187],
    "include/linux/soc/qcom/mdt_loader.h": [15,37],
}
for path, indices in selected.items():
    text = sp.check_output(["git", "show", f"HEAD:{path}"], cwd=src, text=True)
    body = diff.read_text().split(f"+++ b/{path}\n")[1].split("diff --git")[0]
    hunks = {int(i): h for i,h in re.findall(r"^@@ -(\d+),.*?@@[^\n]*\n(.*?)(?=^@@ |\Z)",body,re.M|re.S)}
    for index in indices:
        lines = hunks[index].splitlines(keepends=True)
        if index == 108:
            lines = lines[:-3]  # 6.18 has no RSCTABLE_BUFFER_NOT_SUFFICIENT here.
        if index == 292:
            lines = lines[3:-3]
        if index == 37:
            lines = [" static inline ssize_t qcom_mdt_get_size(const struct firmware *fw)\n", " {\n"] + lines
        if index in (15,37):
            lines = lines[:-3]  # different PAS helper following this block
        before = "".join(l[1:] for l in lines if l.startswith((" ", "-")))
        after = "".join(l[1:] for l in lines if l.startswith((" ", "+")))
        if text.count(before) != 1:
            raise SystemExit(f"Cannot anchor {path} hunk {index}: {before[:120]!r}")
        text = text.replace(before, after)
    (src/path).write_text(text)
shutil.copytree(ack/"drivers/gtactivexlwifi", src/"drivers/gtactivexlwifi", dirs_exist_ok=True)
shutil.copyfile(ack/"drivers/Makefile", src/"drivers/Makefile")
print("Prepared isolated SCM + MDT tree", rev)
