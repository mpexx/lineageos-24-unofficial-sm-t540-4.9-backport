#!/bin/bash
# Compile-only experiment against the previously verified reference GKI headers.
# No kernel/config edits, no installation and no hardware binding.
set -euo pipefail
cd "$(dirname "$0")/../../.."
A=$(realpath ../../..)
L=$(realpath "${T540_LINUX:-../../../../sm-t540-linux}")
export ARCH=arm64 LLVM=1 PATH="$A/prebuilts/clang/host/linux-x86/clang-r584948b/bin:$L/work/usr/bin:$PATH"
dir=$PWD/work/vendor-kmi
ref=$PWD/work/reference-src
obj=$PWD/work/reference-obj
patch=$PWD/work/qsee/transport/linux
mkdir -p "$dir"
test "$(git -C "$ref" rev-parse HEAD)" = b61cd7ae42094609ac6e6f1b8b06842638696906
cp "$patch/drivers/firmware/qcom/"{qcom_scm.c,qcom_scm-smc.c,qcom_scm-legacy.c,qcom_scm.h,qcom_tzmem.c,qcom_qseecom.c} "$dir/"
cp "$ref/drivers/tee/"{tee_core.c,tee_heap.c,tee_shm.c,tee_shm_pool.c,tee_private.h} "$dir/"
cp "$patch/drivers/firmware/qcom/qcom_tzmem.h" "$dir/"
# Preserve the private header separately from the public header.
cp "$patch/drivers/firmware/qcom/qcom_scm.h" "$dir/qcom_scm.h"
cp "$patch/include/linux/firmware/qcom/qcom_scm.h" "$dir/scm-public.h"
cp "$patch/include/linux/firmware/qcom/qcom_tzmem.h" "$dir/tzmem-public.h"
cp "$patch/drivers/soc/qcom/mdt_loader.c" "$dir/"
cp "$patch/include/linux/soc/qcom/mdt_loader.h" "$dir/mdt-public.h"
python3 tablet/qsee/transport/tee.py
cp "$PWD/work/qsee/transport/tee/t540.c" "$dir/qsee-core.c"
cp "$obj/.config" "$dir/reference.config"
cp "$obj/include/config/kernel.release" "$dir/reference.release"
cat > "$dir/Makefile" <<MAKE
obj-m := qcom-scm.o qcom_tzmem.o qcom_qseecom.o mdt_loader.o tee.o qseecomtee.o
qcom-scm-objs := qcom_scm.o qcom_scm-smc.o qcom_scm-legacy.o
qseecomtee-objs := qsee-core.o
tee-objs := tee_core.o tee_heap.o tee_shm.o tee_shm_pool.o
ccflags-y += -DCONFIG_QCOM_SCM_MODULE=1 -DCONFIG_QCOM_TZMEM_MODULE=1 -DCONFIG_QCOM_QSEECOM=1 -DCONFIG_QCOM_TZMEM_MODE_GENERIC=1 -DCONFIG_TEE_MODULE=1 -DTEE_IMPL_ID_QSEECOM=5 -DCONFIG_QCOM_MDT_LOADER_MODULE=1

MAKE
python3 - "$dir" <<'PYCODE'
from pathlib import Path
import sys
d=Path(sys.argv[1])
for p in list(d.glob("*.c")) + list(d.glob("*.h")):
    s=p.read_text().replace("<linux/firmware/qcom/qcom_scm.h>", '"scm-public.h"').replace(
        "<linux/firmware/qcom/qcom_tzmem.h>", '"tzmem-public.h"').replace(
        "<linux/soc/qcom/mdt_loader.h>", '"mdt-public.h"')
    p.write_text(s)
PYCODE
make -C "$ref" O="$obj" M="$dir" -j8 modules
cmp "$obj/.config" "$dir/reference.config"
cmp "$obj/include/config/kernel.release" "$dir/reference.release"
python3 tablet/qsee/transport/vendor-kmi.py
