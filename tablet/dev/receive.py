"""Read only the four T540 recovery-copy LUNs through desktop UDisks."""
from pathlib import Path
from gi.repository import Gio, GLib
import os, hashlib
os.umask(0o077)
dest = Path("work/dev-backup")
dest.mkdir(exist_ok=True)
usb = Path("/sys/bus/usb/devices/8-5.4.2").resolve(strict=True)
if not (usb/"product").read_text().startswith("T540-GKI618-mod44-none-scmfound-ponbound-copy-ro-"):
    raise SystemExit("Unexpected USB profile")
bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
for name, sectors in (("vbmeta",256), ("system",9633792), ("vendor",1835008), ("product",1228800)):
    block, = [b for b in Path("/sys/block").glob("sd*") if b.resolve().is_relative_to(usb)
              and int((b/"size").read_text()) == sectors and int((b/"ro").read_text()) == 1]
    result, fds = bus.call_with_unix_fd_list_sync("org.freedesktop.UDisks2",
        "/org/freedesktop/UDisks2/block_devices/"+block.name,
        "org.freedesktop.UDisks2.Block", "OpenForBackup", GLib.Variant("(a{sv})", ({},)),
        None, Gio.DBusCallFlags.NONE, 60000, None, None)
    img = dest/(name+".img")
    tmp = dest/(name+".part")
    if img.exists() and img.stat().st_size:
        raise SystemExit("Existing backup")
    sha = hashlib.sha256()
    with os.fdopen(fds.get(result.unpack()[0]), "rb") as src, tmp.open("xb") as out:
        if os.fstat(src.fileno()).st_rdev != os.stat("/dev/"+block.name).st_rdev:
            raise SystemExit("Device changed")
        while chunk := src.read(4<<20):
            sha.update(chunk)
            out.write(chunk)
        if out.tell() != sectors*512:
            raise SystemExit("Wrong length")
        out.flush()
        os.fsync(out.fileno())
    tmp.rename(img)
    with (dest/"SHA256SUMS").open("a") as hashes:
        print(sha.hexdigest(), " "+img.name, file=hashes)
    print(name, "saved", flush=True)
