#!/bin/bash
# Called with the device and source tree roots set by build-caf.sh.
set -eo pipefail
src="$w/upstream-caf-display"
test "$(git -C "$src" rev-parse HEAD)" = 601faec098fd0eb5ad98bc323d62e5479417f623
test "$(git -C "$device/work/s5e24" rev-parse HEAD)" = 4d88c14d44e2fce7fb1659721ef346f6344e453a
mkdir -p "$stage/display" "$stage/uapi" "$w/caf-headers"
if [[ ! -s "$w/caf-headers/usr/include/drm/sde_drm.h" ]]; then
    (flock 8; make -C "$device/work/s5e24" -j12 ARCH=arm64 O="$w/caf-headers" HOSTCFLAGS=-std=gnu11 headers_install >"$w/caf-headers/install.log" 2>&1) 8>"$device/work/backport-build.lock"
fi
git -C "$src" archive HEAD | tar -xf - -C "$stage/display"
# Make the LCD stack use its own msm/sde header set, not the GKI 6.18 headers.
# Select only Qualcomm-specific UAPI. Generic signal types belong to Bionic.
hdr="$w/caf-headers/usr/include"
mkdir -p "$stage/uapi"/{linux,media}
cp -a "$hdr/drm" "$hdr/video" "$stage/uapi/"
cp "$hdr"/linux/{mdss_rotator,msm_ion,msm_mdp,msm_mdp_ext,ion,videodev2}.h "$stage/uapi/linux/"
cp "$hdr"/media/{msm_media_info,msm_sde_rotator}.h "$stage/uapi/media/"
test -f "$stage/uapi/drm/msm_drm.h"
test -f "$stage/uapi/linux/msm_ion.h"
cp hardware/qcom-caf/common/os_pickup_qssi.bp "$stage/Android.bp"
cat >>"$stage/Android.bp" <<'BP'

cc_library_headers {
    name: "t540_caf_headers",
    vendor: true,
    export_include_dirs: ["uapi"],
}
BP
find "$stage/display" -name Android.bp -exec sed -i 's/"qti_kernel_headers"/"t540_caf_headers"/g' {} +
python3 -B "$caf/extract.py" "$PWD/../sm-t540-linux/work/stock/raw/vendor.img" "$stage"
