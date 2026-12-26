#!/bin/bash
# Test ABL parameter forwarding with the installed RAM probe before wiping data.
set -euo pipefail
cd "$(dirname "$0")/../.."
T540_SAVE=1 python3 tablet/gki/check-passive.py work/gki-ram 0
mkdir -p work/dev-avb
cp work/gki-ram/boot.img work/dev-avb/
cd work/dev-avb
avbtool make_vbmeta_image --key ../avb.pem --algorithm SHA256_RSA4096 \
    --include_descriptors_from_image boot.img --padding_size 131072 --output vbmeta.img
avbtool verify_image --key ../avb.pem --image vbmeta.img
sha256sum boot.img vbmeta.img >SHA256SUMS
