#!/bin/bash
# Real reference GKI in a disposable VM. No storage, network or device I/O.
set -euo pipefail
cd "$(dirname "$0")/../../.."
L=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
A=$(realpath ../../..)
dir=$PWD/work/vendor-kmi
ref=$A/kernel/prebuilts/6.18/arm64
obj=$PWD/work/reference-obj
python3 tablet/qsee/transport/vendor-kmi.py
for ko in "$dir"/{qcom-scm,qcom_tzmem,qcom_qseecom,mdt_loader,tee,qseecomtee}.ko; do
    "$obj/scripts/sign-file" sha256 "$obj/certs/signing_key.pem" "$obj/certs/signing_key.x509" "$ko"
    test -n "$(modinfo -F signer "$ko")"
done
cat > "$dir/init" <<'INIT'
#!/bin/busybox sh
set -ex
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sys /sys
/bin/busybox mount -t selinuxfs selinuxfs /sys/fs/selinux
test "$(/bin/busybox cat /sys/fs/selinux/enforce)" = 1
/bin/busybox uname -r
/bin/busybox insmod /qcom_tzmem.ko
/bin/busybox insmod /qcom-scm.ko
/bin/busybox insmod /qcom_qseecom.ko
/bin/busybox insmod /mdt_loader.ko
/bin/busybox insmod /tee.ko
/bin/busybox insmod /qseecomtee.ko
for name in qcom_tzmem qcom_scm qcom_qseecom mdt_loader tee qseecomtee; do
    /bin/busybox grep "^$name " /proc/modules
done
echo 'T540 GKI VENDOR LOAD PASS'
/bin/busybox poweroff -f
INIT
cat > "$dir/manifest" <<LIST
dir /bin 0755 0 0
dir /dev 0755 0 0
dir /proc 0555 0 0
dir /sys 0555 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/null 0666 0 0 c 1 3
file /init $dir/init 0755 0 0
file /bin/busybox $L/work/minimal/busybox 0755 0 0
LIST
for ko in qcom-scm qcom_tzmem qcom_qseecom mdt_loader tee qseecomtee; do
    echo "file /$ko.ko $dir/$ko.ko 0400 0 0" >>"$dir/manifest"
done
work/reference-obj/usr/gen_init_cpio -t 0 "$dir/manifest" | gzip -n >"$dir/initrd.gz"
timeout 45 "$L/work/usr/bin/qemu-system-aarch64" -machine virt -cpu max -smp 4 -m 2048 -nodefaults -nic none -display none -serial stdio -no-reboot \
    -kernel "$ref/kernel-6.18" -initrd "$dir/initrd.gz" -append 'console=ttyAMA0 rdinit=/init enforcing=1 panic=1' >"$dir/load.log" 2>&1
grep '^T540 GKI VENDOR LOAD PASS' "$dir/load.log"
grep -q 'reboot: Power down' "$dir/load.log"
! grep -Eq 'Unknown symbol|disagrees about version|invalid module format|Kernel panic' "$dir/load.log"
