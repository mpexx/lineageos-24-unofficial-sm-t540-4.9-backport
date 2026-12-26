#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Expand all sparse holes as explicit fill chunks, verify logical bytes and AVB.
set -euo pipefail
cd "$(dirname "$0")/../../work/chain-r03-dev"
exec 9>.lock
flock -n 9
sha256sum -c SHA256SUMS
mkdir -p transport
for p in system vendor product; do
    simg2img "$p.img" "transport/$p.raw"
    img2simg "transport/$p.raw" "transport/$p.img"
    simg2img "transport/$p.img" "transport/$p.check"
    cmp "transport/$p.raw" "transport/$p.check"
done
cp boot.img recovery.img vbmeta.img root.pub transport/
cd transport
python3 - <<'PY'
import os
import struct
for name, blocks in (("system",9633792), ("vendor",1835008), ("product",1228800)):
    with open(name+".img", "rb") as f:
        h = struct.unpack("<I4H4I", f.read(28))
        if h[:6] != (0xed26ff3a,1,0,28,12,4096) or h[6]*4096 != blocks*512:
            raise SystemExit("Unexpected sparse layout for " + name)
        total = 0
        for _ in range(h[7]):
            kind, _, count, size = struct.unpack("<HHII", f.read(12))
            expected = {0xcac1: count*4096, 0xcac2: 4}.get(kind)
            if expected != size-12 or not count:
                raise SystemExit("Unexpected sparse chunk in " + name)
            total += count
            f.seek(expected, 1)
        if total != h[6] or f.tell() != os.fstat(f.fileno()).st_size:
            raise SystemExit("Incomplete sparse image for " + name)
PY
avbtool verify_image --key ../../avb-lab/public.pem --image vbmeta.img \
    --expected_chain_partition recovery:6:root.pub --follow_chain_partitions
sha256sum boot.img vbmeta.img recovery.img system.img vendor.img product.img >SHA256SUMS
