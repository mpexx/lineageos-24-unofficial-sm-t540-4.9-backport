#!/bin/bash
# Only a throwaway ARM64 machine, without disks or networking.
set -euo pipefail
cd "$(dirname "$0")/.."
lab=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
kernel=${1:-work/gki-obj/arch/arm64/boot/Image}
dir=${2:-work/kmi}
cat >"$dir/init" <<'INIT'
#!/bin/busybox sh
set -ex
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sys /sys
/bin/busybox uname -r
/bin/busybox insmod /panel-t540.ko
/bin/busybox insmod /t540-input.ko
/bin/busybox grep '^panel_t540 ' /proc/modules
/bin/busybox grep '^t540_input ' /proc/modules
echo 'T540 MODULE LOAD PASS'
/bin/busybox poweroff -f
INIT
cat >"$dir/manifest" <<LIST
dir /bin 0755 0 0
dir /dev 0755 0 0
dir /proc 0555 0 0
dir /sys 0555 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/null 0666 0 0 c 1 3
file /init $(realpath "$dir")/init 0755 0 0
file /bin/busybox $lab/work/minimal/busybox 0755 0 0
file /panel-t540.ko $(realpath "$dir")/panel-t540.ko 0644 0 0
file /t540-input.ko $(realpath "$dir")/t540-input.ko 0644 0 0
LIST
work/gki-obj/usr/gen_init_cpio -t 0 "$dir/manifest" | gzip -n >"$dir/initrd.gz"
timeout 90 "$lab/work/usr/bin/qemu-system-aarch64" -machine virt -cpu max -smp 4 -m 2048 -nodefaults -nic none -display none -serial stdio -no-reboot \
    -kernel "$kernel" -initrd "$dir/initrd.gz" -append 'console=ttyAMA0 earlycon rdinit=/init enforcing=1 panic=1' >"$dir/load.log" 2>&1
grep -m1 '^T540 MODULE LOAD PASS' "$dir/load.log"
