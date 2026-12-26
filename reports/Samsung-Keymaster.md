# Samsung Keymaster on ACK 6.18

The later firmware and Android 17 initialization tests are recorded in [KeyMint-Hardware.md](KeyMint-Hardware.md).

Work in progress for SM-T540 r03, LineageOS 24.0 and Android 17.

## Observed hardware result

The CWJ1 Samsung factory in libskeymaster4device.so loaded skeymast, reached the first QSEECom send, and closed its TEE session after the diagnostic rejected the command. The device reported factoryblocked over USB. This is a startup and error-path test. No command was forwarded and no hardware key operation was performed.

The preceding hardware attempt loaded the app and then crashed with SIGSEGV at address zero. The same crash was reproduced in QEMU inside ASN1_STRING_set in Android 17 libcrypto. Successfully resolving ELF symbols did not establish ABI compatibility. The old sk_delete symbol rename was insufficient.

The staged Samsung helper and Gatekeeper library now depend on LineageOS libcrypto-v33. The Samsung helper is loaded in a separate RTLD_LOCAL dependency group before the Samsung factory. Without that load order, the current libcrypto can still resolve ASN.1 references from the old helper. The QEMU serialization test and the subsequent hardware startup test passed after this correction. Gatekeeper initialization and its cryptographic operations remain untested.

The compatibility library comes from hardware/lineage/compat at f94b92825fe40b51ad03cc000abea3405ed148f4. Its ARM64 SHA-256 is 1e61f1c75fdd40b3054eb18d45500eb204f46ec684598c97df659d06f9c0d4d6. Samsung inputs remain pinned by tablet/keymint/stock.sha256. Proprietary binaries are local inputs and are not stored in Git.

The installed diagnostic with USB control has BOOT SHA-256 5626f2ceb21fc86a57cec01a70e07895d572c3c03f3930ff554e111d3d975318. The earlier factoryblocked image without USB control had SHA-256 8458aa45c5f1b078d299b068305c6f4fd0840c666d5f0f79c7bd9a3440c624c5.

## Command transport

The probe-api.c implementation deliberately rejects send operations. This is a diagnostic choice and is not a requirement for the actual port. qsee-api.c is a separate implementation candidate that copies the CWJ1 buffers into TEE shared memory and issues TEE_IOC_INVOKE with the two memrefs expected by the pinned driver. It propagates ioctl and firmware errors. It has not been installed or tested against secure firmware.

The Samsung helper supplies its own aligned request and response buffers. They are not pointers into QSEECom_handle. Each aligned transfer is 102528 bytes. The transport handles those separate buffers and maintains the public QSEECom handle layout. No bandwidth vote is implemented by this driver, so set_bandwidth returns EOPNOTSUPP.

The host fixture tests buffer copying, rejected overlapping or incorrectly sized transfers, error propagation and handle closure with AddressSanitizer and UndefinedBehaviorSanitizer. These are unit tests without a secure world. The Bionic implementation is separately compiled with the Android NDK.

## Android HAL

service.cpp uses the original Samsung TRUSTED_ENVIRONMENT factory and publishes its actual HIDL Keymaster 4.0 interface only when declared as hwbinder. It loads the helper first to preserve the compatible ASN.1 dependency group. The Android 17 vendor build completed successfully. In QEMU, Android’s ARM64 linker resolved its dependencies and the service exited with status 2 when no compatible manifest was available, before loading the Samsung factory. It is a development build target, absent from PRODUCT_PACKAGES. It does not declare itself to be an AIDL KeyMint 5 implementation.

Android 17 retains the upstream android.security.compat path for a genuine Keymaster 4.x backend. Its documented limitations and device discovery are in system/security/keystore2/aidl/android/security/compat/IKeystoreCompatService.aidl and src/km_compat. The current tablet FCM 202604 rejects the old stock HIDL declarations. The prior comparison with an FCM 7 manifest and the reference GKI is recorded in KeyMint.md. No matrix bypass or artificial kernel version has been applied.

A complete, accepted Android 17 HAL configuration and the hardware-backed operations remain open. The command transport also needs the actual Samsung firmware's listener requirements, genuine version binding and the product kernel integration. The RAM diagnostic has no Android property service and cannot represent a verified Android 17 boot. Its startup result is not sufficient to enable hardware-backed FBE.

## USB reboot control

usb-control.c adds three fixed commands to the existing ACM gadget. It provides protocol status and restart2 requests for bootloader and recovery. No shell is exposed. reboot.py identifies a unique T540 diagnostic endpoint and requires the status handshake before sending a reboot. The board DT declares bootloader mode 2 and recovery mode 1. The status handshake and reboot request were tested on the tablet. After acknowledging restart2 bootloader, the device enumerated as Samsung 04e8:685d, SDM710 in Download Mode. The same signed diagnosis was then installed again to resume the control endpoint. Recovery has not been requested or tested.

## Reproduction

Run from the device repository with the existing pinned local inputs and Android outputs.

```sh
tablet/qsee/build.sh --kmprobe
bash tablet/keymint/abi-test.sh
bash tablet/keymint/api-test.sh
python3 tablet/keymint/load-test.py
python3 tablet/qsee/transport/check.py
bash tablet/keymint/service-build.sh
python3 tablet/keymint/service-test.py
python3 tablet/qsee/status.py
python3 tablet/qsee/reboot.py status
```

All hardware tests in this report replace BOOT only. The diagnostic keeps eMMC disabled. Other partitions, RPMB, secure boot settings and SELinux enforcement were not modified. The test module is not a GKI product module. LineageOS device approval and usable hardware KeyMint have not been established.
