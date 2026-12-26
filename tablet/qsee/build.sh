#!/bin/bash
# Build the independent RAM-only probe using the existing ACK entry sources.
set -euo pipefail
cd "$(dirname "$0")/../.."
export T540_ONCE=0
if [[ ${1:-} == --gki-once ]]; then
    export T540_ONCE=1
    set -- --gki-ram
fi
python3 check.py
case "${1:-}" in
    "") ./entry.sh --qsee; cd work/qsee ;;
    --gki-ram) ./entry.sh --gki-ram; cd work/gki-ram ;;
    --lifecycle|--sessions|--kmprobe|--entropy|--halcheck|--kmcheck) ./entry.sh --qsee "$1"; cd "work/${1#--}" ;;
    *) exit 2 ;;
esac
if [[ ${1:-} == --halcheck || ${1:-} == --kmcheck || ${1:-} == --gki-ram ]]; then
    python3 ../../tablet/keymint/hal-boot.py
else
    cat NOT-FOR-FLASH.boot-lab >boot.img
fi
printf SEANDROIDENFORCE >>boot.img
avbtool add_hash_footer --image boot.img --partition_name boot --partition_size 67108864 --algorithm SHA256_RSA4096 --key ../avb.pem
avbtool verify_image --image boot.img --key ../avb.pem
test "$(stat -c %s boot.img)" = 67108864
sha256sum boot.img >SHA256SUMS
sha256sum -c SHA256SUMS
if [[ ${1:-} == --gki-ram ]]; then
    python3 ../../tablet/gki/check-passive.py . "$T540_ONCE"
fi
