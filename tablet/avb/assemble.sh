#!/bin/bash
# Add the independently built r03 BOOT without losing the Android rollback index.
# Called by images.sh after copying the filesystem images into the staging dir.
set -euo pipefail
input=$(realpath "$1")
dest=$(realpath "$2")
key=$(realpath work/avb.pem)
avbtool verify_image --key "$key" --image "$input"
avbtool verify_image --key "$key" --image "$dest/boot.img"
info=$(avbtool info_image --image "$input")
grep -Eq '^Flags: +0$' <<<"$info"
grep -Eq '^Rollback Index Location: +0$' <<<"$info"
grep -Eq '^Algorithm: +SHA256_RSA4096$' <<<"$info"
index=$(awk '/^Rollback Index:/ {print $NF}' <<<"$info")
spl=$(awk -F"'" '/Prop: com\.android\.build\.system\.security_patch ->/ {print $2}' <<<"$info")
[[ $spl =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ && $index =~ ^[1-9][0-9]*$ ]]
[[ $index == "$(date -u -d "$spl" +%s)" ]] || { echo "Unexpected Android rollback index" >&2; exit 1; }
cd "$dest"
tmp=$(mktemp -d .avb.XXXXXXXX)
trap 'rm -f -- "$tmp"/{boot,system,vendor,product,vbmeta}.img; rmdir "$tmp"' EXIT
for part in boot system vendor product; do ln -s "../$part.img" "$tmp/$part.img"; done
avbtool make_vbmeta_image --algorithm SHA256_RSA4096 --key "$key" \
    --rollback_index "$index" --include_descriptors_from_image "$input" \
    --include_descriptors_from_image boot.img --padding_size 131072 --output "$tmp/vbmeta.img"
avbtool verify_image --key "$key" --image "$tmp/vbmeta.img"
avbtool info_image --image "$tmp/vbmeta.img" | grep -E "^Rollback Index: +$index$"
mv "$tmp/vbmeta.img" vbmeta.img
