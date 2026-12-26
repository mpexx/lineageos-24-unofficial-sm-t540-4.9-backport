#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
d=work/avb-lab
mkdir -p "$d"
out=$(realpath ../../../out)
lib=$out/host/linux-x86/lib64
for target in verify-slot verify-reference; do
    cc -std=c11 -D_GNU_SOURCE -Wall -Wextra -Werror -Wno-unused-parameter \
        -I../../../external/avb "tablet/avb/$target.c" \
        "$out/soong/.intermediates/external/avb/libavb/linux_glibc_x86_64_static/libavb.a" \
        -L"$lib" -Wl,-rpath,"$lib" -lcrypto-host -o "$d/$target"
done
