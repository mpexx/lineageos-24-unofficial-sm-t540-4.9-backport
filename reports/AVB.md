# SM-T540 r03 Android Verified Boot audit

Scope: LineageOS 24.0, Android 17, SM-T540 Wi-Fi, en-US, userdebug,
reference GKI 6.18.16-android17-1-gb61cd7ae4209-ab15097451-4k.
The [host and VM tests](../tablet/avb/README.md) are development checks.
The hardware boot chain is unverified. Do not deploy these images.
See the [subsequent recovery and GUI investigation](Recovery-Vergleich.md)
for the newer archive and the cause of the earlier system_server crash.

## Compatibility requirements

The [Android 17 CDD, section 9.10](https://source.android.com/docs/compatibility/17/android-17-cdd#9_10_device_integrity)
defines the device integrity requirements. It identifies AOSP AVB as the
preferred implementation. It does not prescribe a project-specific key,
index encoding or handoff shim. The SM-T540 shipped with Verified Boot.
The exception for upgrades of a device that originally lacked the feature
does not describe this tablet.

| Android 17 check | Observed state |
| --- | --- |
| C-0-1, C-1-7 through C-1-9 and C-1-11, truthful lock reporting and protected state transitions | Not verified on this port. Neither the VM nor the host adapter can establish the physical flash lock state. No lock transition was performed. |
| C-0-2 and C-1-1, Verified Boot support and feature | CWJ1 declares android.software.verified_boot in both SYSTEM and VENDOR. Its vendor build.prop reports first API level 28. The hardware GKI product now includes the Android feature XML. No runtime CTS result. The development product is outside this claim. |
| C-1-2 through C-1-4 and C-1-6, verification at each boot from a hardware root through SYSTEM and handling failures | Host libavb authenticates VBMETA and BOOT. avbtool checks all three filesystem trees. The device previously rejected the signing key. Neither a hardware root nor a full-device integrity result is established. |
| C-1-5, algorithm strength | SHA-256, RSA-4096 and SHA-256 filesystem trees meet the stated minimum strength for these artifacts. |
| C-1-10, protected rollback state | The new top-level index covers BOOT and the three OS descriptors. The host rejects versions below a simulated minimum. Tamper-evident hardware storage and actual minimums remain unverified. |
| C-1-14, allowlisted strict-signature packages | No on-device package verification test performed. |

The [LineageOS charter](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#verity)
requires userdebug and enforcing SELinux, with no runtime SYSTEM dm-verity
on userdebug. It recommends VENDOR verity. The GKI and development fstabs
keep VENDOR and PRODUCT protected. SYSTEM retains a signed hashtree and
an offline integrity check. These facts alone do not prove Android CDD
compliance. The custom tablet handoff uses a separate ramdisk embedded in
BOOT. The host compares the embedded kernel to Google's reference binary
with its expected zero padding. A [GKI prebuilt](https://android.googlesource.com/platform/external/avb/+/master/README.md)
still requires an independent device-specific verified boot chain.
The [kernel rules](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#kernel)
distinguish GKI and non-GKI devices. This port uses a GKI on a device
originally shipped before GKI. Eligibility for official support and the
module source requirements need separate review.

## Trust boundaries

* The Android 17 checkout reads size, hash algorithm and digest in
  system/fs/fs_mgr/libfs_avb/fs_avb.cpp. The [r03 adapter](../tablet/avb-args.h)
  validates this set before entering the kernel. The local size cap and
  token filtering are device implementation choices. The parser is not
  a signature verifier.
* The [Android boot flow](https://source.android.com/docs/security/features/verifiedboot/boot-flow)
  treats the boot state as bootloader input. The [PackageManager capability](https://developer.android.com/reference/android/content/pm/PackageManager#FEATURE_VERIFIED_BOOT)
  describes support. It does not assert that a particular boot was verified.
  The current adapter has not demonstrated accurate propagation of the
  physical boot and lock states. Do not set these from the VM model.
* The [Samsung architecture](https://docs.samsungknox.com/admin/fundamentals/whitepaper/samsung-knox-mobile-security/system-security/trusted-boot/)
  uses hardware-backed roots. The [AOSP user-settable root](https://source.android.com/docs/security/features/verifiedboot/device-state)
  is optional. No supported key provisioning method has been confirmed
  for this model. The same public key that verifies the local Android
  artifacts also verifies the [rejected diagnostic test](Development.md).
  The previous rejection was for that test alone. No new device write
  or full OS boot was attempted.
* The host verifies one OS profile. It does not cover ABL, XBL, TZ, HYP,
  Samsung DTBO, independent recovery or OTA acceptance. The production
  signature chain, encrypted storage migration, hardware-backed credentials
  and a complete on-device test remain open.

## Results for the initial signed builds

Both new Android 17 userdebug products passed checkvintf. The final
top-level rollback counter was 1796083200 at location 0 before and after
adding BOOT. This is the UTC platform patch timestamp for 2026-12-01.
The vendor build still reports 2023-10-01. The old archived sets had
index 0. No device rollback value was read, written or assumed.

| Image set | SHA-256 digest of the VBMETA data consumed by libavb | Result |
| --- | --- | --- |
| [Hardware r03](SHA256SUMS-avb-r03-gki) | `c1ba6d14c2821eedb9fb76036e4f9fb67dab039a72022b8b4a92c139ff78c58f` | Host signature, BOOT and filesystem checks passed. The built VENDOR image contains the stock-matching feature declaration, expected fstab and Samsung Keymaster service. No runtime hardware test. |
| [Development r03](SHA256SUMS-avb-r03-dev) | `0396932d80e92e08a751a8cde38ee3571d7ba1ec58ac3526ae7b67d25b1293b7` | Host signature, BOOT and filesystem checks passed. Software credentials only. |
| [Signed development VM](SHA256SUMS-avb-vm) | `1debf7e82d1da73755a8e71e3818554f5893852fa7daea9f647b15f38550f137` | BOOT includes the virtio modules. SYSTEM, VENDOR and PRODUCT are byte-identical to the development r03 set. |

The file checksums include partition padding. The AVB digest uses the
actual metadata length, 3840 bytes for r03 and 3904 bytes for the VM.
The host test accepted the expected key and version. Three disposable
negative controls returned ERROR_PUBLIC_KEY_REJECTED, ERROR_ROLLBACK_INDEX
and ERROR_VERIFICATION for an unrelated AOSP test key, a higher minimum
version and a modified BOOT copy respectively.

The first run with the older development archive and a concurrent build
reached boot completion after two zygote restarts. A separate run with
the newly built development images reached the [welcome screen](avb-vm.png)
and reported boot completion at 207.41 seconds. It loaded 49 modules and
showed an XR24 frame at 23.90 seconds. The guest received the libavb
digest and size, and the active VENDOR and PRODUCT verity root hashes
matched the signed descriptors. The test recorded a zygote SIGKILL at
135.86 seconds and correctly failed its stability check. SELinux was
enforcing. Denials for RenderThread and repeated Bluetooth startup
attempts were visible. Causation has not been established.

Repeating the same signed VM image on a fresh virtual disk reproduced
the welcome screen at boot completion (250.79 seconds). The AVB handoff,
both active verity roots, mounts, file encryption setup and keystore2
startup checks passed. Zygote restarted at 137.89 and 219.92 seconds.
The combined test exited 1 as intended. No stability exception was added.
Neither this VM nor the physical tablet has passed a release test.
