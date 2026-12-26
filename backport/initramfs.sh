#!/bin/bash
set -euo pipefail
out=$1
src=$(dirname "$0")/probe.c
if [[ ${2:-} == fp01 ]]; then src=$(dirname "$0")/peripherals/fingerprint/probe.c; fi
/opt/android-ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang -Wall -Werror -Os -static -s "$src" -o "$out/probe-init"
cat >"$out/probe.list" <<LIST
dir /dev 0755 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/null 0666 0 0 c 1 3
dir /sys 0755 0 0
dir /config 0755 0 0
file /init $out/probe-init 0755 0 0
LIST
