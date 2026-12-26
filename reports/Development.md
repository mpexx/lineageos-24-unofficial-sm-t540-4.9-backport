# SM-T540 development target

This is an isolated userdebug experiment for the r03 Wi-Fi tablet. Do not
distribute the images or use them for personal accounts. The software KeyMint
and Gatekeeper implementations do not provide hardware isolation. Hardware
security remains an open issue for the regular GKI product. The Samsung
exception in the [LineageOS requirements](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md)
does not establish that this device qualifies.

The [later investigation](Recovery-Vergleich.md) uses a separate signed
archive, identifies a SwiftShader crash in system_server and checks the
dedicated recovery layout against the official Wi-Fi Tab S5e OTA.

## Build and offline validation

Run from the device repository with the reference sources, vendor modules,
local signing key and Android checkout described in [GKI-Boot](GKI-Boot.md).
Only one Android build can use the shared product output at a time.

```sh
bash tablet/dev/android.sh
bash test-disk.sh dev
```

The build selects cp2a userdebug, en-US and the Google Android 17 arm64 6.18
kernel. The development module uses the same fixed 1200 by 1920 scanout and
4800-byte stride as the RAM diagnostic. The build checks its imports against
the prebuilt kernel's KMI. Minigbm uses dumb buffers with a temporary backend
registration and releases DRM master to the composer. The wrapper restores
the minigbm sources on exit. This path requires the panel to remain powered
after bootloader handoff. It does not implement native DSI power management,
brightness, suspend or Adreno acceleration.

The VM adds four virtio storage modules to a disposable initramfs. Its device
tree reserves the same scanout range in emulated RAM. The VM uses a locally
calculated digest of the signed image set. This checks Android's AVB path
independently of the Samsung bootloader. The serial log is in
`work/gki-dev/disk.log`. QEMU saves XRGB8888 frames in `display.raw`.

Vendor and product use SHA-256 dm-verity. System is read-only without runtime
verity for userdebug. Userdata uses ext4 FBE v2. Without a writable metadata
mount, aconfigd failed and zygote restarted. The lab maps CACHE to /metadata
without automatic formatting. TWRP treats it as /cache. A recovery cache
wipe could destroy Android metadata. Use the [storage check](../tablet/recovery/README.md#cache-ownership-regression-test) before deployment.
The test only initializes a disposable virtual disk.

## Physical device

The Linux port left the top-level VBMETA unchanged. Before the experiment,
the tablet had an unsigned VBMETA with flags 2 and no descriptors, matching
the configuration documented by the TWRP project. The GKI RAM probe did
not see a usable set of vbmeta size, algorithm and digest arguments.

The temporary recovery-copy image was built using
`T540_SAVE=1 bash tablet/qsee/build.sh --gki-ram`. It presented only VBMETA,
SYSTEM, VENDOR and PRODUCT as read-only USB mass-storage LUNs after checking
the names and sector counts. It exposes these four images to the connected
computer. Keep it off unattended devices. The desktop receiver used UDisks
OpenForBackup. All four saved copies passed local length and SHA-256 checks.
The passive BOOT was already available locally. No USERDATA copy was made.

A separate signed VBMETA covering only the installed diagnostic BOOT passed
avbtool locally. Samsung reported "Public key used to sign data rejected (5)"
and returned to Download Mode. Do not flash the development set. The previous
VBMETA and passive BOOT were restored. The passive ACM endpoint returned at
480 Mbit/s and acknowledged STATUS. No Android filesystem image was written
to the tablet. Recovery, PIT, firmware and USERDATA were left intact.

A supported trust path for the development signing key has not been
established. Android describes [user-settable trust roots](https://source.android.com/docs/security/features/verifiedboot/device-state)
as optional. The physical boot test did not establish that this model supports
one. The normal Android handoff still rejects missing AVB parameters.

## Validation result

The [development images](SHA256SUMS-development) passed the local AVB and
VINTF checks with GKI 6.18.16-android17-1-gb61cd7ae4209-ab15097451-4k.
The VM loaded 45 tablet modules and four virtual storage modules. The first
XR24 update arrived at 22.94 seconds. Android reported completed boot at
186.11 seconds. The [captured display](development-vm.png) shows the
English LineageOS welcome screen. The final test used a virtual USB keyboard
and pointer and waited for the first drawn frame after boot completion.

The final run retained SELinux enforcing. The previously observed denials
for minigbm reserved-region memfds did not recur. Other denials remain,
including suspend statistics and service startup. The log shows six crash
dump helper exits and repeated Bluetooth startup attempts without a Bluetooth
HAL. The boot test checks for restarts of keystore2, zygote, SurfaceFlinger
and the allocator. It does not certify every service or real panel and input
operation. No physical LineageOS boot has been demonstrated.

## Samsung signing comparison

The [Tab S5e Wi-Fi profile](https://github.com/LineageOS/lineage_wiki/blob/main/_data/devices/gts4lvwifi.yml)
lists SDM670, SM-T720 and SM-T720N, and a 4.9 kernel. The
[Tab S7 Wi-Fi profile](https://github.com/LineageOS/lineage_wiki/blob/main/_data/devices/gts7lwifi.yml)
uses SM8250. Both specify the Samsung Qualcomm pre-recovery procedure.
Neither profile covers SM-T540. The
[S5e common board](https://github.com/LineageOS/android_device_samsung_gts4lv-common/blob/lineage-22.2/BoardConfigCommon.mk)
and [Samsung SM8250 common board](https://github.com/LineageOS/android_device_samsung_sm8250-common/blob/lineage-24.0/BoardConfigCommon.mk)
enable AVB and specify SHA256_RSA4096 for recovery. A recovery signing
setting gives no evidence that the SM-T540 bootloader accepts the same
public key for top-level VBMETA.

Both the rejected BOOT-only test and the full development set verify against
the same local key. The full set adds SYSTEM, VENDOR and PRODUCT descriptors,
but leaves the rejected signer unchanged. The CWJ1 stock VBMETA has a
different public key. The recorded r03 PIT has no avb_custom_key entry.
Absence of that entry alone does not establish that enrollment is impossible.
No supported enrollment procedure for this model has been confirmed.

To reproduce the offline checks from the device repository with the original
local artifacts, run

```sh
(cd work/dev-avb && sha256sum -c SHA256SUMS && avbtool verify_image --key ../avb.pem --image vbmeta.img)
(cd work/gki-dev && sha256sum -c ../../reports/SHA256SUMS-development && avbtool verify_image --key ../avb.pem --image vbmeta.img)
```

The [LineageOS verity requirements](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#verity)
distinguish userdebug SYSTEM from VENDOR. Runtime dm-verity policy does
not determine which signer Samsung will accept before the kernel starts.
