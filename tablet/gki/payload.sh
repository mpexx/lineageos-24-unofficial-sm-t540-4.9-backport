# Reuse the exact Android 17 interoperability payload tested on ACK 6.18.39.
# Never import another kernel, module, init or device node.
echo 'f01c020a28fc6c5f0840043c2419f500609bea5777bbc9dc7f61d41c98191858  work/kmcheck/initrd.gz' | sha256sum -c -
client=$(mktemp -d "$d/client.XXXXXXXX")
gzip -dc work/kmcheck/initrd.gz | (cd "$client" && cpio -id --quiet --no-absolute-filenames 'lib/*' 'ram.sha256' 'apex/*' 'linkerconfig/*' 'system/*' 'product/*' 'vendor/*')
python3 - "$client" >>"$d/manifest" <<'PY'
from pathlib import Path
import sys
base = Path(sys.argv[1])
for p in sorted(base.rglob("*")):
    if p.is_symlink() or not (p.is_dir() or p.is_file()):
        raise ValueError(p)
    name = p.relative_to(base)
    if p.is_dir():
        print(f"dir /{name} 0755 0 0")
    else:
        print(f"file /{name} {p} 0755 0 0")
PY
# The diagnostic has no Android policy loaded yet. Give Bionic an
# xattr-capable, volatile filesystem without touching any physical disk.
truncate -s 0 "$d/props.ext4"
truncate -s 32M "$d/props.ext4"
mke2fs -q -t ext4 -b 4096 -N 4096 -O ^has_journal "$d/props.ext4"
echo "file /props.ext4 $d/props.ext4 0600 0 0" >>"$d/manifest"
