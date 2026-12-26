#!/bin/bash
# Keep the bootloader's framebuffer and leave storage and native DSI offline.
set -euo pipefail
repo=$1
src=$repo/work/pm/linux7/linux-sdm670-v7.3.7.tar.gz
echo "497e22d620ffd4cb2eff55aec34bde1d998a55b13baf3d18faa242e2804ecf5b  $src" | sha256sum -c -
tmp=$(mktemp -d ./dts.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
tar --wildcards -xf "$src" --strip-components=1 -C "$tmp" '*/include/dt-bindings/*' '*/arch/arm64/boot/dts/qcom/*.dtsi' '*/include/uapi/linux/input-event-codes.h'
git -C "$repo" show c8687f8cb7994d7fcc6cb05af14241902f7d929f:postmarketos/linux7/sdm670-samsung-gtactivexlwifi.dts >"$tmp/diag.dts"
cpp -nostdinc -I "$tmp/include" -I "$tmp/arch/arm64/boot/dts/qcom" -I "$repo" -undef -D__DTS__ -x assembler-with-cpp "$tmp/diag.dts" |
    dtc -H both -@ -I dts -O dtb -o board.dtb - 2>dtc.log
test "$(fdtget board.dtb /chosen/framebuffer@9c000000 stride)" = 4800
test "$(fdtget board.dtb /soc@0/mmc@7c4000 status)" = disabled
test "$(fdtget board.dtb /soc@0/pinctrl@3400000 gpio-reserved-ranges)" = '0 4 81 4'
sed -i 's/maxcpus=8/maxcpus=1/;s/loglevel=4 consoleblank=0/loglevel=7 consoleblank=0/' prepare.c
echo "8ad0a4bcdde3b807c9f585f3fe0bacc55a4f455a44e14745b2645ac9e87d2a2c  board.dtb" | sha256sum -c -
