# Samsung Keymaster and Android KeyMint hardware tests

The hardware tests use the pinned ACK 6.18.39 and original CWJ1 skeymast firmware on SM-T540 r03. They run in a RAM-only diagnostic with eMMC disabled. No complete Android system is running in this diagnosis. A VINTF-compliant product HAL and a complete keystore2/FBE boot remain open.

## Actual firmware communication

The entropy profile sent one call through the original Samsung nwd_add_rng_entropy function and QSEEComAPI to the TEE. The app returned KEYMASTER_NOT_CONFIGURED (-64). This established a complete request/response path. No unserved listener was observed for that request.

BOOT SHA-256 was 7d7bcb5ca4145c9ef77982f2fe751da557bae788b85c84ae3586f63fca60be42.

The next profile initialized the original Samsung factory through its actual Android 17 HIDL interface. Bionic properties were initialized with Android's property serializer and the built partition property contexts. Values were read from the tablet build and checked against the locally verified Android VBMeta. The build used Android 17, system SPL 2026-12-01 and vendor SPL 2023-10-01. No BOOT patch level was asserted.

The outer BOOT header used the Android tablet header with OS version 17. The user explicitly approved testing this initialization after being told that persistent Samsung version binding and the effect on downgrades were unknown. The test did not explicitly request key upgrades or RPMB writes. Whether firmware internally persists version state is unverified.

The tablet returned halentropy. The Samsung factory initialized, getHardwareInfo reported TRUSTED_ENVIRONMENT and the HAL addRngEntropy operation returned OK. No unserved listener was observed for configuration and that entropy request. Other operations may require additional services.

BOOT SHA-256 was c7186d7d5ee814c533288650b9d04b5f56586cb58b0fd657e6bd24bf7146c155.

## KeyMint interoperability

km-check.cpp uses Android 17's unmodified KeyMintDevice implementation from libkm_compat with the actual Samsung HIDL instance. It is an in-process development test with no published Binder HAL. The generated key is requested as HMAC-256 with SHA-256 and no user authentication. Its reported hardware authorizations must contain HMAC, GENERATED and 256 bits under TRUSTED_ENVIRONMENT.

The test requests a MAC through KeyMint and verifies it through a second KeyMint operation. It requests deletion of only its own opaque blob and clears that blob in RAM. No blob or MAC is returned over USB or written to storage.

The first hardware run reported kmdelete. That test mistakenly overwrote the cryptographic test result with the deletion result, so the result does not establish whether signing and verification passed. Static inspection of the pinned Samsung libskeymaster4device.so shows deleteKey and deleteAllKeys returning UNIMPLEMENTED (-100) without a firmware call. The test reporting is being corrected to preserve both results. No deleteAllKeys call was made.

The first run's BOOT SHA-256 was 07acd73d48aea0afd8255ca40beb0e7e41cea586dac989c2429587740a83d820.

The corrected hardware run returned kmverifiednodelete. A temporary HMAC key was generated through Android's unmodified KeyMint compatibility implementation. The returned authorizations identified HMAC, GENERATED and 256 bits under TRUSTED_ENVIRONMENT. SIGN followed by VERIFY succeeded through the same KeyMint object and real Samsung backend. The test-specific module allowed normal invoke calls and did not implement listeners or modified-command address patching. No unserved listener was observed for this tested path.

deleteKey returned UNIMPLEMENTED. The opaque test blob was cleared in RAM and no blob or MAC was persisted or exported. This is not a hardware revocation or secure-deletion claim. No rollback-resistant key was requested. The corrected BOOT SHA-256 was f6586201bb6aba32353b86a3ba150666f6e3843544cb204a8571183d6177d0b6.

This demonstrates functional hardware-backed KeyMint compatibility in the RAM test. It does not establish a running, VINTF-compliant Binder HAL, keystore2 integration, full SELinux enforcement with the Android policy, boot-chain trust or cold-boot persistence.

## VINTF and product integration

manifest-keymaster.xml declares the real Keymaster 4.0 hwbinder interface. Its generated fragment passes assemble_vintf. The matching init service passes host_init_verifier. Both remain development inputs and are absent from PRODUCT_PACKAGES.

The reproducible manifest-check.sh stages the service in a disposable vendor copy. It compares the following configurations without changing the product manifest or framework matrices.

| Profile | Result |
|---|---|
| Current tablet without the service | COMPATIBLE |
| New service with FCM 202604 | INCOMPATIBLE because Keymaster 4.0 is deprecated |
| New service with FCM 7 and tablet kernel | INCOMPATIBLE because the custom release is inferred as kernel FCM 7 |
| New service with FCM 7 and the genuine reference Android 17 GKI/config | COMPATIBLE in the host comparison |

The last comparison does not establish that the Google GKI boots this device or supports this QSEECom port. The diagnostic module uses experimental SCM interfaces outside the verified GKI symbol contract. It has not been installed as a product module. No source matrix exception, false HAL declaration or artificial kernel release was used.

Android's existing compatibility path is documented in its [keystore2 implementation](https://android.googlesource.com/platform/system/security/+/refs/heads/main/keystore2/src/globals.rs). It does not remove the need for a valid device manifest, supported kernel integration, complete hardware tests and the [LineageOS encryption requirements](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#encryption). [Version binding](https://source.android.com/docs/security/features/keystore/version-binding) also requires a trusted boot path, which this RAM experiment does not validate.

## Reference GKI module work

[The six-module vendor stack](GKI-QSEECom.md) now passes the platform KMI import check and loads in the actual unmodified reference GKI in QEMU. This establishes a viable module boundary for SCM, QSEECom, TZ memory, MDT and TEE without adding GKI exports. It supersedes the earlier assumption that the diagnostic SCM interfaces must be exported by GKI itself. It does not validate GKI boot or module binding on SM-T540 hardware.

A further hardware run returned kmverifiednodelete-shared0-clock-1000. HMAC signing and verification still passed. SharedSecret parameters were obtained, while SecureClock did not pass the test. The status combined backend errors and token validation errors, so it did not yet identify which of those occurred. The same result was observed after also binding the original libskeymaster4device.so to libcrypto-v33. A follow-up test now performs the normal single-TEE computeSharedSecret negotiation before SecureClock and distinguishes token-validation failure from a backend UNKNOWN_ERROR.

The final hardware test performed the normal singleton-TEE computeSharedSecret negotiation before generating the secure timestamp. It used a fresh positive 63-bit challenge. The tablet reported kmverifiednodelete-shared0-clock0. HMAC generation, sign/verify, SharedSecret parameter retrieval, SharedSecret computation and SecureClock all passed through Android's unmodified compatibility objects and the original Samsung backend. The timestamp challenge and 32-byte MAC were checked. No unserved listener was observed for these operations.

The test includes both the helper and original Samsung device library bound to LineageOS libcrypto-v33. Because shared-secret negotiation and challenge selection were changed together in the final test, that run does not isolate which change resolved the timestamp error. No product implementation or firmware response was replaced to obtain success.

The final installed diagnostic BOOT has SHA-256 5b52202c7f4d2763acd5956cdf67fa20c8ab914dc6f307e8e3aeae4eb72a1b33. It keeps the tested USB status/reboot control available. Hardware key deletion remains unimplemented in the original Samsung HAL, while the temporary blob is cleared and discarded in the test. No rollback-resistant key, key upgrade, deleteAllKeys or attestation-ID destruction was requested.

The current complete product is still not ready for deployment. Its FCM 202604 profile rejects the legacy provider. The reference-GKI/FCM-7 comparison is compatible and the vendor stack loads in that GKI, but the complete GKI device-tree, SoC module bundle and hardware boot have not been integrated. The existing diagnostic therefore remains the installed BOOT. This preserves the distinction between demonstrated hardware cryptographic functionality and a fully integrated LineageOS image.

## Reproduction

The Android outputs and pinned local Samsung inputs described in Samsung-Keymaster.md are required. The commands do not initiate a flash.

```sh
bash tablet/keymint/service-build.sh
tablet/qsee/build.sh --entropy
tablet/qsee/build.sh --halcheck
tablet/qsee/build.sh --kmcheck
python3 tablet/qsee/transport/check.py
bash tablet/keymint/api-test.sh
bash tablet/keymint/manifest-check.sh
bash tablet/qsee/transport/vendor-kmi.sh
bash tablet/qsee/transport/vendor-load.sh
python3 tablet/qsee/status.py
python3 tablet/qsee/reboot.py status
```

## Test boundaries

All flashes replaced BOOT only after local SHA-256 and AVB verification. There was no partition readback. The USB reboot control is working on the tested builds and is used to enter Download Mode. Recovery has not been tested.

The diagnostics verify the SELinux enforce switch. They do not run the complete Android SELinux policy. The shipped product policy, verified storage, key persistence after cold boot, Gatekeeper, secure clock, shared secrets, rollback-resistant storage, keystore2 and FBE require separate integration tests.

The isolated driver bounds the number and geometry of requests for each experiment. It does not provide a USB command interface to the TEE. Only locally built Samsung library calls are executed. Listener registration and address patching are absent from these test modules. The product driver must be integrated and tested separately.
