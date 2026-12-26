#!/bin/bash
# Keep the known r03 hardware description, including the SDM670 audio and radio
# nodes absent from ACK. Extract only DTS data and bindings, never kernel code.
set -euo pipefail
cd "$(dirname "$0")/.."
repo=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
archive=$repo/work/pm/linux7/linux-sdm670-v7.3.7.tar.gz
echo "497e22d620ffd4cb2eff55aec34bde1d998a55b13baf3d18faa242e2804ecf5b  $archive" | sha256sum -c -
tmp=$(mktemp -d work/dts.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
tar --wildcards -xf "$archive" --strip-components=1 -C "$tmp" '*/include/dt-bindings/*' '*/arch/arm64/boot/dts/qcom/*.dtsi' '*/include/uapi/linux/input-event-codes.h'
mkdir -p work/entry
cpp -nostdinc -I "$tmp/include" -I "$tmp/arch/arm64/boot/dts/qcom" -I "$repo" -undef -D__DTS__ -x assembler-with-cpp "$repo/postmarketos/linux7/radio-lab.dts" |
    dtc -H both -@ -I dts -O dtb -o "$tmp/board.dtb" - 2>work/entry/dtc.log
echo "311b965bf09d721429cfb90a6b0ca1832ebb6b41c7e7b5ec6a884ac2fcf9c26e  $tmp/board.dtb" | sha256sum -c -
mv "$tmp/board.dtb" work/entry/board.dtb
