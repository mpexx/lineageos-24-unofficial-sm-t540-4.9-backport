#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")/.." && pwd)
root=$(cd "$D/../../../.." && pwd)
base=$root/sm-t540-linux/work/routes
S=$base/android_kernel_samsung_gtactivexl-a84d69af90ae9f955ddd3c33e9eec5c9ae886ba2
K=$D/work/s5e24
profile=${1:-probe03}
case "$profile" in
  system37) out=$D/work/los-system49/system37/kernel; set -- system33
    python3 -B "$D/backport/release/integrated-ramdisk.py" ;;
  fp01) out=$D/work/los-system49/fp01/kernel; set -- system33 ;;
  probe03) out=$D/work/t540-49 ;;
  recovery|recovery-boot) out=$D/work/losrec49/kernel ;;
  system-prep|system-boot) out=$D/work/los-system49/kernel ;;
  system10|system13|system14|system22|system23|system25|system29|system30|system33) out=$D/work/los-system49/$1/kernel ;;
  *) echo "usage: $0 [fp01|probe03|recovery|recovery-boot|system-prep|system-boot|system10|system13|system14|system22|system23|system25|system29|system30|system33]" >&2; exit 2 ;;
esac
exec 8>"$D/work/backport-build.lock"
flock -n 8
cd "$K"
test "$(git rev-parse HEAD)" = 4d88c14d44e2fce7fb1659721ef346f6344e453a
if [[ ${1:-probe03} == system1[34] || ${1:-} =~ ^system(2[2359]|30|33)$ ]]; then
 umask 077
 gpu_config=$(python3 -B "$D/backport/caf/gpu_firmware.py")
fi
if [[ ${1:-probe03} == system1[034] || ${1:-} =~ ^system(2[2359]|30|33)$ ]]; then
 patches=("$D/backport/patches/dsi-first-frame.patch")
 if [[ $1 == system14 || $1 =~ ^system(2[2359]|30|33)$ ]]; then
  git diff --quiet HEAD -- drivers/base/firmware_class.c drivers/soc/qcom/icnss.c drivers/staging/qcacld-3.0/core/hdd/src/wlan_hdd_main.c
  patches+=("$D/backport/wifi/kernel.patch")
 fi
 git diff --quiet HEAD -- drivers/gpu/drm/msm/dsi-staging/{dsi_drm,dsi_display}.c
 if [[ $1 =~ ^system(2[359]|30|33)$ ]]; then
  git diff --quiet HEAD -- drivers/soc/qcom/subsys-pil-tz.c drivers/fingerprint/gf_common.c
  patches+=("$D/backport/peripherals/expander.patch")
 fi
 if [[ $1 =~ ^system(2[59]|30|33)$ ]]; then
  git diff --quiet HEAD -- techpack/audio/Makefile
  for f in techpack/audio/config/sdm710{auto_gtactivexl.conf,autoconf_gtactivexl.h}; do
   cp "$S/$f" "$f"
  done
  patches+=("$D/backport/peripherals/stereo.patch")
 fi
 if [[ $1 == system29 || $1 == system30 || $1 == system33 ]]; then
  git diff --quiet HEAD -- sound/soc/codecs/cs35l41.c
  if [[ $1 == system29 ]]; then patches+=("$D/backport/audio/snapshot.patch"); fi
 fi
 if [[ $1 == system30 || $1 == system33 ]]; then patches+=("$D/backport/audio/power.patch"); fi
 if [[ $1 == system33 ]]; then
  mkdir -p "$out"
  flash=drivers/leds/leds-sm5705.c
  test ! -e "$flash"
  printf '%s  %s\n' 7d409a61904e273466c1990d6717546531956ea5a8fc994662ee1a061b267a55 "$S/$flash" |sha256sum -c -
  diff -Bw "$S/include/linux/leds-sm5705.h" include/linux/leds-sm5705.h
  git diff --quiet HEAD -- drivers/leds/{Makefile,Kconfig}
  {
   diff -u --label /dev/null --label b/$flash /dev/null "$S/$flash" || test $? = 1
   for f in drivers/leds/Kconfig drivers/leds/Makefile; do
    { cat "$f"; if [[ $f == */Kconfig ]]; then
      printf '\nconfig LEDS_SM5705\n\tbool "SM5705 flash LED"\n\tdepends on LEDS_CLASS && MFD_SM5705\n'
     else
      echo 'obj-$(CONFIG_LEDS_SM5705) += leds-sm5705.o'
     fi; } |diff -u --label a/$f --label b/$f "$f" - || test $? = 1
   done
  } >"$out/flash.patch"
  patches+=("$out/flash.patch")
 fi
 git apply "${patches[@]}"
 trap 'git apply -R "${patches[@]}" || exit 1' EXIT
fi
mkdir -p "$out"
for sub in drivers/gpu/drm/msm/samsung/HX8279_TV101WUM drivers/input/touchscreen/stm/fts1ba90; do
 cp -a "$S/$sub" "$(dirname "$sub")/"
done
git show HEAD:arch/arm64/Kconfig.sec >arch/arm64/Kconfig.sec
cat "$S/arch/arm64/Kconfig.sec" >>arch/arm64/Kconfig.sec
# The S5e fork retains Samsung's eSE pin guards but drops their Kconfig.
# Restore only their T540 settings. No NFC or secure-element driver is added.
cat >>arch/arm64/Kconfig.sec <<'KCONFIG'

if SEC_GTACTIVEXLWIFI_EUR_PROJECT
config ESE_SECURE
    def_bool y
config ESE_SPI_GPIO_START
    int
    default 0
config ESE_SPI_GPIO_END
    int
    default 3
config ESE_SPI_NUMBER
    int
    default 1
endif
KCONFIG
for f in drivers/input/touchscreen/{Kconfig,Makefile} drivers/gpu/drm/msm/samsung/{Kconfig,Makefile}; do
 git show HEAD:"$f" >"$f"
 echo >>"$f"
 case "$f" in
 *touchscreen*) grep 'fts1ba90/' "$S/$f" >>"$f";;
 *Makefile) grep HX8279 "$S/$f" >>"$f";;
 *) printf 'config PANEL_HX8279_TV101WUM_WUXGA\n\tbool "HX8279"\nconfig PANEL_POWER_ISL98608\n\tbool "ISL98608"\n' >>"$f";;
 esac
done
sed -i "s/snprintf(tmp_buf, 25,/snprintf(tmp_buf, sizeof(tmp_buf),/" techpack/audio/asoc/codecs/wsa881x.c
sed -i "2135s/return A_ERROR;/return QDF_STATUS_E_FAILURE;/" drivers/staging/qca-wifi-host-cmn/hif/src/ce/ce_main.c
source "$D/backport/fixes.sh"
conf=arch/arm64/configs/gtactivexlwifi_defconfig
sed -e 's/SEC_GTS4LV/SEC_GTACTIVEXL/g' -e 's/FTS1BA90A/FTS1BA90/g' -e 's/PANEL_ANA38401_AMSA05RB01_WQXGA/PANEL_HX8279_TV101WUM_WUXGA/' arch/arm64/configs/gts4lvwifi_defconfig >"$conf"
if [[ ${1:-} =~ ^system(2[2359]|30|33)$ ]]; then
 # T540 r03 has Goodix on a9c000.spi. Retain the TrustZone path.
 sed -i -e 's/^CONFIG_SENSORS_ET5XX=y$/# CONFIG_SENSORS_ET5XX is not set/' -e 's/^# CONFIG_SENSORS_GW32X is not set$/CONFIG_SENSORS_GW32X=y/' "$conf"
 grep -qx CONFIG_SENSORS_GW32X=y "$conf" || echo CONFIG_SENSORS_GW32X=y >>"$conf"
 if [[ $1 =~ ^system(2[359]|30|33)$ ]]; then
  echo CONFIG_GPIO_PCAL6524=y >>"$conf"
  if [[ $1 =~ ^system(2[59]|30|33)$ ]]; then
   sed -i -E "s/^CONFIG_SND_SOC_SAMSUNG_(AUDIO|MBHC_SUPPORT)=y$/# CONFIG_SND_SOC_SAMSUNG_\1 is not set/" "$conf"
  fi
 fi
 export SEC_BUILD_CONF_USE_FINGERPRINT_TZ=true
fi
if [[ ${1:-} == system33 ]]; then echo CONFIG_LEDS_SM5705=y >>"$conf"; fi
echo CONFIG_PANEL_POWER_ISL98608=y >>"$conf"
if [[ ${1:-probe03} != probe03 ]]; then
 # Android ramdisk. There is no userspace firmware
 # helper before init, so avoid waiting 60s per missing optional file.
 sed -i 's/^CONFIG_FW_LOADER_USER_HELPER_FALLBACK=y$/# CONFIG_FW_LOADER_USER_HELPER_FALLBACK is not set/' "$conf"
 if [[ $1 == system-boot || $1 == system1[034] || ${1:-} =~ ^system(2[2359]|30|33)$ ]]; then
  if [[ $profile == fp01 ]]; then
   bash "$D/backport/initramfs.sh" "$out" fp01
   echo 'CONFIG_INITRAMFS_SOURCE="probe.list"' >>"$conf"
  else
  ram="$D/work/los-system49/ramdisk.gz"
  if [[ $profile == system37 ]]; then ram="$D/work/los-system49/system37/ramdisk.gz"; fi
  gzip -t "$ram"
  cp "$ram" "$out/system.cpio.gz"
  echo 'CONFIG_INITRAMFS_SOURCE="system.cpio.gz"' >>"$conf"
  fi
 elif [[ $1 == recovery-boot ]]; then
  cp "$D/work/losrec49/ramdisk.gz" "$out/recovery.cpio.gz"
  echo 'CONFIG_INITRAMFS_SOURCE="recovery.cpio.gz"' >>"$conf"
 else
  echo 'CONFIG_INITRAMFS_SOURCE=""' >>"$conf"
 fi
 if [[ $1 == system1[34] || ${1:-} =~ ^system(2[2359]|30|33)$ ]]; then
  printf 'CONFIG_LOCALVERSION="-t540-los24-%s"\n' "$profile" >>"$conf"
  printf '%s\n' "$gpu_config" >>"$conf"
 elif [[ $1 == system10 ]]; then
  echo 'CONFIG_LOCALVERSION="-t540-los24-system10"' >>"$conf"
 elif [[ $1 == system-* ]]; then
  echo 'CONFIG_LOCALVERSION="-t540-los24-system01"' >>"$conf"
 else
  echo 'CONFIG_LOCALVERSION="-t540-los24-recovery01"' >>"$conf"
 fi
else
 bash "$D/backport/initramfs.sh" "$out"
 echo 'CONFIG_INITRAMFS_SOURCE="probe.list"' >>"$conf"
 echo 'CONFIG_LOCALVERSION="-t540-los24-probe03"' >>"$conf"
fi
export PATH="$D/../../../prebuilts/clang/host/linux-x86/clang-r584948b/bin:$base/cross/usr/bin:$base/../usr/bin:$PATH"
export LD_LIBRARY_PATH="$base/cross/usr/lib/x86_64-linux-gnu"
export CROSS_COMPILE_ARM32=arm-linux-gnueabi- ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- CLANG_TRIPLE=aarch64-linux-gnu-
export KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=t540
args=(HOSTLOADLIBES_sign-file=-l:libcrypto.so.3 HOSTLOADLIBES_extract-cert=-l:libcrypto.so.3 O="$out" LLVM=1 LLVM_IAS=1 CC=clang HOSTCFLAGS=-fcommon)
make "${args[@]}" gtactivexlwifi_defconfig
for opt in ESE_SECURE=y ESE_SPI_GPIO_START=0 ESE_SPI_GPIO_END=3 ESE_SPI_NUMBER=1; do
 grep -Fxq "CONFIG_$opt" "$out/.config" || exit 1
done
make "${args[@]}" -j20 Image.gz
