#!/bin/bash
# Compile the same sources as modules with Android's upstream GKI configuration.
set -euo pipefail
cd "$(dirname "$0")/.."
lab=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export ARCH=arm64 LLVM=1 PATH="$lab/work/usr/bin:$PATH"
src=$PWD/work/gki-src
if [[ ! -e $src ]]; then git clone -q --no-local --depth=1 "file://$PWD/work/tablet618" "$src"; fi
test "$(git -C "$src" rev-parse HEAD)" = 2f3e382098ef130bec6414b2defdd53252d32848
out=$PWD/work/gki-obj
mods=$PWD/work/kmi
mkdir -p "$mods"
cp work/tablet618/drivers/gtactivexlwifi/*.{c,h,inc} "$mods/"
echo 'obj-m := panel-t540.o t540-input.o' >"$mods/Makefile"
make -C "$src" O="$out" gki_defconfig
make -C "$src" O="$out" -j"${JOBS:-12}" Image modules
make -C "$src" O="$out" M="$mods" -j4 modules
python3 ack/check-kmi.py
for ko in "$mods/panel-t540.ko" "$mods/t540-input.ko"; do
    if [[ -z $(modinfo -F signer "$ko") ]]; then
        "$out/scripts/sign-file" sha256 "$out/certs/signing_key.pem" "$out/certs/signing_key.x509" "$ko"
    fi
done
./ack/test-modules.sh
