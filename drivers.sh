#!/bin/bash
set -euo pipefail
lab=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
test "$(git -C "$lab" rev-parse HEAD)" = 13ac52894718487da6ebfb1242d7027b25427585
echo "9104b586fac067627210186e69c3f4be92dd1c2be7153a8d278e729a7c520df0  $lab/work/hx8279-pwm.h" | sha256sum -c -
echo "0c818cbfabc5fb216f47b094dccbdcb9573d9fe6387ba3b0352c71fa47f7072c  $lab/work/hx8279-table.h" | sha256sum -c -
dir=${T540_DRIVER_DIR:-work/tablet618/drivers}
mkdir -p "$dir/gtactivexlwifi"
cp "$lab"/{panel-t540.c,brightness.inc,t540-input.c,t540-codec.h,work/hx8279-table.h,work/hx8279-pwm.h} "$dir/gtactivexlwifi/"
echo "obj-${T540_LINK:-y} := panel-t540.o t540-input.o" > "$dir/gtactivexlwifi/Makefile"
grep -qxF 'obj-y += gtactivexlwifi/' "$dir/Makefile" || echo 'obj-y += gtactivexlwifi/' >> "$dir/Makefile"
