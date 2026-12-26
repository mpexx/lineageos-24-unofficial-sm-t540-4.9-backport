"""Stage the two stock HIDL declarations for an isolated checkvintf run."""
from pathlib import Path
import os
import subprocess as sp
import sys
import xml.etree.ElementTree as ET

image = Path(os.environ.get("T540_LINUX", "../../../../sm-t540-linux")) / "work/stock/raw/vendor.img"
stock = ET.fromstring(sp.check_output(["debugfs", "-R", "cat /etc/vintf/manifest.xml", image]))
fragment = ET.Element("manifest", version="1.0", type="device")
for name, service in (("keymaster", "@4.0::IKeymasterDevice/default"),
                      ("gatekeeper", "@1.0::IGatekeeper/default")):
    hal, = [e for e in stock.findall("hal") if e.findtext("name") == "android.hardware." + name]
    if hal.get("format") != "hidl" or hal.findtext("fqname") != service:
        sys.exit("Unexpected stock interface: " + name)
    fragment.append(hal)
with Path(sys.argv[1]).open("xb") as file:
    ET.ElementTree(fragment).write(file)
