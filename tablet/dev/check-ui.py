# SPDX-License-Identifier: Apache-2.0
"""Verify the cold-boot VM run and a substantial screen change after input."""
from pathlib import Path
import re
import sys


def frame(name):
    data = Path(name + ".raw").read_bytes()
    if len(data) != 1200*1920*4 or len(set(data[1::4])) < 4:
        sys.exit("Missing or flat frame: " + name)
    return data


def green(image, x, y):
    return image[4 * (1200 * y + x) + 1]


# Sample the fill away from the icon and text in the stock en-US dark layout.
before, focus = frame("display"), frame("focus")
points = [(940, 1775), (850, 1830), (820, 1810)]
focused = all(175 < green(focus, x, y) < green(before, x, y) - 8 for x, y in points)
if sys.argv[1:] == ["--focused"]:
    sys.exit(0 if focused else 1)
if not focused:
    sys.exit("Start did not receive keyboard focus")
log = Path("disk.log").read_text(errors="replace")
for pattern in (r"comm=\"RenderThread\".*scontext=u:r:system_server:.*tclass=process.*",
                r"name: \(crash_dump(?:32|64)\)", r"Fatal signal", r"t540_vm_logcat"):
    if re.search(pattern, log):
        sys.exit("Unexpected crash, rendering denial or debug service: " + pattern)
after = frame("after-start")
# The language picker has two suggested rows, a gap and a list below.
bg = green(after, 900, 480)
if bg > 40 or not all(green(after, 900, y) > bg + 10 for y in (300, 390, 550, 800)):
    sys.exit("Missing language picker layout")
if any(green(after, x, y) > 120 for x, y in points):
    sys.exit("Start button still visible")
# Ignore status/navigation bars. A moving mouse pointer alone must not pass.
rows = slice(100*1200*4, 1820*1200*4, 4)
changed = sum(abs(a-b) > 20 for a, b in zip(before[rows], after[rows]))
if changed < 12000:
    sys.exit(f"Screen change below threshold: {changed}")
print(f"PASS: interactive framebuffer, {changed} changed pixels, no crash helper or trace service")
