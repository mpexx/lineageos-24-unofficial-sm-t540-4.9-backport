#!/bin/bash
set -euo pipefail
ver=${1:-35}
[[ $ver == 35 || $ver == 36 || $ver == 37 ]]
cd "$(dirname "$0")/../.."
base=$PWD/work/los-system49/system$ver
out=$PWD/work/los-system49/ota$ver
mkdir -p "$out"
(cd "$base";sha256sum -c SHA256SUMS;grep -Fxq "PASS system$ver offline image checks" test.log)
cd "$out"
pack() {
    if [[ $1 == boot ]]; then cp "$base/boot.img" "$1.raw"; else simg2img "$base/$1.img" "$1.raw"; fi
    test "$(stat -c %s "$1.raw")" = "$2"
    sha256sum "$1.raw" >"$1.sha256"
    gzip -n -3 -c "$1.raw" >"$1.img.gz"
}
pack system $((9633792*512)) & a=$!
pack vendor $((1835008*512)) & b=$!
if [[ $ver != 37 ]]; then pack product $((1228800*512)) & c=$!; fi
pack boot 67108864
wait "$a";wait "$b";if [[ $ver != 37 ]]; then wait "$c"; fi
