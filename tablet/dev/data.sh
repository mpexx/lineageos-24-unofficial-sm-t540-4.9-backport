#!/bin/bash
# Prepare an empty local filesystem for the r03 USERDATA extent. No device I/O.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
mkdir work/dev-data
cd work/dev-data
blocks=$((107327455 / 8))
truncate -s "$((blocks * 4096))" userdata.raw
mkfs.ext4 -q -F -b 4096 -L userdata -O encrypt,quota,project \
    -E lazy_itable_init=0,lazy_journal_init=0 userdata.raw
e2fsck -fn userdata.raw
img2simg userdata.raw userdata.img 4096
simg2img userdata.img roundtrip.raw
e2fsck -fn roundtrip.raw
cmp userdata.raw roundtrip.raw
sha256sum userdata.img >SHA256SUMS
