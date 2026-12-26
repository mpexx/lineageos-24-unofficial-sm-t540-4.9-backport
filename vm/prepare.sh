#!/bin/bash
# Attach only a temporary virtual disk with copies of this build's partitions.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p work/vm
cd work/vm/images
sha256sum -c SHA256SUMS
avbtool verify_image --image vbmeta.img --key ../../avb.pem

tmp=$(mktemp -d ../prepare.XXXXXXXX)
trap 'rm -f "$tmp"/{gpt,raw,disk}; rmdir "$tmp"' EXIT
disk=$tmp/disk
export TMPDIR="$(realpath "$tmp")"
echo 'label: gpt' >"$tmp/gpt"
for spec in system:9633792 vendor:1835008 product:1228800 vbmeta:256 boot:131072 userdata:12582912 metadata:131072; do
    echo "size=${spec#*:}, name=${spec%:*}" >>"$tmp/gpt"
done
truncate -s 14G "$disk"
sfdisk --no-reread --no-tell-kernel "$disk" <"$tmp/gpt"
for name in system vendor product vbmeta boot; do
    read -r start size < <(sfdisk --json "$disk" | python3 -c 'import json,sys; p,=[p for p in json.load(sys.stdin)["partitiontable"]["partitions"] if p["name"]==sys.argv[1]]; print(p["start"],p["size"])' "$name")
    case "$name" in
      system|vendor|product) simg2img "$name.img" "$tmp/raw" ;;
      *) cp "$name.img" "$tmp/raw" ;;
    esac
    test "$(stat -c %s "$tmp/raw")" = "$((size*512))"
    dd if="$tmp/raw" of="$disk" bs=1M seek="$((start*512))" oflag=seek_bytes conv=notrunc,sparse status=none
done
start=$(sfdisk --json "$disk"|python3 -c 'import json,sys; print(json.load(sys.stdin)["partitiontable"]["partitions"][-2]["start"])')
mkfs.ext4 -q -F -O encrypt,quota,project -E offset=$((start*512)) -b 4096 "$disk" 1572864
metadata=$(sfdisk --json "$disk"|python3 -c 'import json,sys; print(json.load(sys.stdin)["partitiontable"]["partitions"][-1]["start"])')
mkfs.ext4 -q -F -E offset=$((metadata*512)) -b 4096 "$disk" 16384
mv "$disk" ../disk
cp SHA256SUMS ../disk.sums
