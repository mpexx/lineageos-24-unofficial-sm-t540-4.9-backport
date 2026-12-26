#!/bin/bash
# Non-playback test. Only use an explicitly selected development tablet.
set -euo pipefail
[[ ${1:-} =~ ^[0-9]+$ ]] || { echo "Usage: $0 ADB_TRANSPORT_ID" >&2; exit 2; }
a=(adb -t "$1")
[[ $("${a[@]}" shell getprop ro.product.device) == gtactivexlwifi ]]
[[ $("${a[@]}" shell getprop ro.product.model) == 'SM-T540 Development' ]]
[[ $("${a[@]}" shell uname -r) == 4.9.337-t540-los24-system25* ]]
[[ $("${a[@]}" shell getprop sys.boot_completed) == 1 ]]
here=$(cd "$(dirname "$0")" && pwd)
target=$(bash "$here/check.sh" | tail -1)
cd "$target/libtest"
sha256sum --status -c ../SHA256SUMS
remote=$("${a[@]}" shell mktemp -d /data/local/tmp/t540-audio.XXXXXX)
[[ $remote =~ ^/data/local/tmp/t540-audio\.[A-Za-z0-9]{6}$ ]]
cleanup() {
    "${a[@]}" shell "rm -f $remote/*.so $remote/android.hardware.audio.service $remote/linker $remote/t540-audio-probe && rmdir $remote"
}
trap cleanup EXIT
"${a[@]}" push . "$remote/"
"${a[@]}" shell "cd $remote && chmod 700 linker t540-audio-probe &&
    export LD_LIBRARY_PATH=$remote &&
    ./linker --list $remote/android.hardware.audio.service >/dev/null &&
    echo PASS-service-dependencies &&
    ./linker $remote/t540-audio-probe"
