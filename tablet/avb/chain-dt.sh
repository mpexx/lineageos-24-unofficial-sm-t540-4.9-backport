#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Declare both metadata providers for init's early block-device discovery.
set -euo pipefail
dt=${1:?expected a device tree}
node=/firmware/android/vbmeta
fdtput -p -t s "$dt" /firmware/android compatible android,firmware
fdtput -p -t s "$dt" "$node" compatible android,vbmeta
fdtput -t s "$dt" "$node" parts vbmeta,recovery
test "$(fdtget "$dt" "$node" parts)" = vbmeta,recovery
