#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../../../.."
prod=out/target/product/gtactivexlwifi
meta=$prod/obj/PACKAGING/vendor_intermediates
base=$here/../../work/los-system49
stage=${1:-system28d}
[[ $stage == system28[defghi] ]]
next=$base/$stage
export PATH="$PWD/out/host/linux-x86/bin:$PATH"
mkdir -p "$next"
test ! -e "$next/flash.log"
(cd "$base/system28c";sha256sum --status -c SHA256SUMS)
(cd "$prod";sha256sum --status -c "$base/system28c/built.sha256")
cp --reflink=auto "$base/system28c/"{system.img,product.img,boot.img,BOOT.sha256} "$next/"
tmp=$(mktemp -d "$next/temp.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cp -a --reflink=auto "$prod/vendor" "$tmp/vendor"
python3 -B "$here/gain1.py" "$tmp/vendor/etc/mixer_paths.xml" "$stage"
sha256sum "$tmp/vendor/etc/mixer_paths.xml" |cut -d" " -f1 >"$next/mixer.sha256"
build_image --input-directory-filter-file "$meta/file_list.txt" "$tmp/vendor" "$meta/vendor_image_info.txt" "$next/vendor.img" "$prod/system"
(cd "$next";sha256sum system.img product.img vendor.img >built.sha256)
