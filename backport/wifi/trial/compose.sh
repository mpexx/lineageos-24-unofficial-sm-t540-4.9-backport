#!/bin/bash
# Reuse the board paths and disabled helper declarations from system14.
# Drop every trigger from early-boot onwards and replace the RMT service.
set -euo pipefail
cd "$(dirname "$0")"
sed -n '1,/^on early-boot$/{ /^on early-boot$/!p; }' ../init.wifi.rc
if [[ ${1:-} == system19 || ${1:-} == system2[01468] ]]; then
    # Start once during Android boot. Keep the crash guard for the lifetime
    # of the radio, including normal shutdown and the manual stop action.
    echo 'on boot'
    sed -n '/^    setprop vendor.t540.radio.state checking/,$ { /timeout_period 120/!p; }' start.rc
else
    cat start.rc
fi
echo
sed -n '/^service irsc_util /,/^service vendor.rmt_storage /{ /^service vendor.rmt_storage /!p; }; /^service vendor.tftp_server /,$p' ../init.wifi.rc
