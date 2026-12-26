# SM-T540 r03 — Android 17 GKI integration

The tablet reached RAM init on Google's unmodified 6.18.16-android17-1-gb61cd7ae4209-ab15097451-4k kernel. The r03 display showed all 44 vendor modules loaded without an insmod error, the MUIC route completed, SCM reported QSEECom 0x1400000 and the PON driver bound. The gadget bound to a600000.usb. These are registration observations. The USB host failed descriptor reads with -71 after reconnect. The earlier successful Android 17 KeyMint test ran on ACK 6.18.39.

The second GKI diagnostic BOOT had SHA-256 987791f6b66c949b58a7f2f7980dfee4a4f33b97a94708eed072b2b20d00fb10.
A subsequent BOOT-only test used cf75e4e47266ebc1539de2f262749bf89f8799be71bfd2ba9cb1055088ae4332. It restores the MMU-500 prefetch erratum workaround and default deny for unmatched SMMU streams in the external driver, adds board-specific TEE registration and runs the previously tested RAM client. The host observed low-speed USB and descriptor error -32. Keep the hardware boot separate from the Android candidate. The diagnostic has no eMMC access. Its ext4 loop device resides entirely in RAM to support Bionic property labels before Android policy is loaded. It checks the SELinux enforce switch only.

## Passive GKI recovery

The active diagnostic above rebooted repeatedly after the screen reported TEE endpoints present. This identifies the last visible milestone only. Do not reinstall that image. The passive BOOT 71e7e532808fd8f9f318c747137db5a66a6859bc3208a43ec0290a717af6a510 reached high-speed USB enumeration (480 Mbit/s) with both TEE endpoints visible in sysfs. The control channel did not respond. PID 1 entered its hold loop with "Diagnosis stopped at idle, rc=1". That code came from the shell after its liveness check, so the helper exit status is unknown.

The revised passive diagnostic waits until after gadget setup to start the helper, tolerates hangups and broken pipes, reports the child status and limits restarts to three. The uptime monitor continues even if the helper remains offline. All three QEMU placements must demonstrate recovery after terminating the actual helper. The host checks the embedded initramfs against a file allowlist and compares init, the control binary and the module list with the build inputs. Neither the Samsung firmware nor a TEE client is packed. eMMC stays disabled. The RAM diagnostic checks the enforcing switch only. A successful status reply does not demonstrate a working Android HAL.

BOOT 7e0b25212481ce6771e6e5065e4a450b84e47d0fc6b5a97740f35b2881bc4d5c enumerated at 480 Mbit/s and stayed on the same host device number for over 100 seconds. Two normal status probes timed out. A third with TCSANOW opened the port and sent STATUS but received no response. The operator observed increasing uptime, an offline helper and exit status 134. This is consistent with SIGABRT. No abort message or stack trace was captured.

The next passive image uses a static musl helper from the same C source and explicitly supplies all three standard descriptors. Only the diagnostic ramdisk uses this build path. The required arm64 musl sysroot is under work/net/musl in the Linux checkout, with the libc archive hash checked by ram.sh. The monitor retains the last exit status on each uptime line. All three QEMU tests now also check that the deliberately terminated helper returned status 143 before the replacement started.

Passive BOOT 4f83cc756b2e45c54b928c876026eac0e555ecd0438537d5b11e8e308fc7b3ae enumerated at 480 Mbit/s with the musl product suffix. Five independent STATUS exchanges succeeded on the same USB device through 60 seconds after enumeration. No restart command was issued. The library and standard descriptors changed together, so the exact cause of the earlier abort remains unresolved. This result is independent of the earlier reboot during the active test. Keep active tests out of automatic startup.

## Single-use hardware check

The passive musl build successfully acknowledged the bootloader request and enumerated as a Samsung download device. Only BOOT was replaced. The separate lab target is built with `bash tablet/qsee/build.sh --gki-once`. It shares the work/gki-ram output path with the passive target. Archive the known passive image separately. The lab image uses the pinned kmcheck archive and the same 44 vendor modules. This is a RAM test without an Android system policy, unsuitable for distribution.

The lab USB port accepts one additional fixed request from a connected host. Only send `python3 tablet/qsee/reboot.py keymint-once` after confirming the correct device and readiness. No authentication is provided by ACM. The child uses a private mount namespace for the RAM-backed Android /dev. An atomic directory creation consumes the request before starting the child. Restarting the helper cannot reset this guard. A reboot clears it but does not schedule another test. QEMU checks offline loading and denial of a second invocation at all three placements. It cannot validate the TEE.

BOOT cded46ab39fd7dffd0c3aed5d84836136915720111215d1fa564032df552a49c accepted one explicit request. USB disconnected before the result and re-enumerated with the same one-shot product and a new device number. STATUS was responsive again. The test did not automatically restart. Neither successful key creation nor a specific crash cause was established.

The passive recovery profile checks dmesg-ramoops slots 0 and 1 on a read-only pstore mount. The USB suffix reports only fixed labels for kernel release, error class and a matching subsystem. These are clues, not a decoded backtrace. An empty store cannot rule out a firmware reset or a kernel panic. No record is removed by the diagnostic.

The installed passive BOOT be1c36ae027a05abe9a6a2d318f6a7abdc4336994b4ea71b6789f6a608b59379 reported ps-none after returning through Download Mode. Both slots lacked readable dmesg records. USB enumerated at 480 Mbit/s and STATUS succeeded. The one-shot build is no longer installed. For the next experiment, follow the Linux v50c/v50d approach and report entry and return milestones to the host before attempting another combined operation. Compare the same steps on the working ACK diagnostic and GKI.

## Locating the first GKI reset

The RAM-only trace build instruments a separate copy of the vendor drivers. The USB supervisor polls a read-only numeric module parameter. Even numbers mark entry and odd numbers mark return, regardless of the operation's result. The host can miss transitions. A pause of 100 ms at each milestone changes timing, so this is not a performance test. Neither requests nor responses, key material or addresses are printed. The product driver and Google kernel are unchanged.

* d3d606117e0a50aa3986015135a9ea79563a00f9ee49f8e727643f09cf9bed32 reached step 30 on the first command, following firmware load, registration and client lookup. There was no step 31 before USB disconnected.
* ad830876eee139194eba8aee34161108d687e238369a557c8db10b35ac53b9e8 added the five-argument SCM path, range and contiguity checks and a DMA write barrier. Step 40 was received before the first __scm_smc_do call for the application command. There was no step 41 or range rejection. The device re-enumerated without repeating the test. This does not identify a faulting instruction or establish a firmware fault.

* b80ef3a13149392e83a6ad1e8b8bfbde448f09ee77abf87a5ee840b082401333 requested the same 256 MiB global CMA budget as ACK 6.18.39. It reached the same step 40 and disconnected. The parameter was removed. Its presence in the packed hardware command line was checked, the actual reserved amount was not measured.

The r03 Samsung tree declares QSEECom interconnect vectors from MSM_BUS_MASTER_CRYPTO_CORE_0 (125) to MSM_BUS_SLAVE_EBI_CH0 (512). The matching SDM670 RPMh path is aggre2_noc MASTER_CRYPTO_CORE_0 (4) to mem_noc SLAVE_EBI_CH0 (14). The diagnostic uses the first nonzero vote of 200000/400000 kB/s around the application send. The original node also specifies qcom,no-clock-support. No manual clock writes were made.

* 9ec549c2dafb671098e62869422d66c2728e338d6cd08222e8f7d56834c5746c reached step 45 (successful bandwidth vote) and then step 40 before disconnection. The vote alone did not resolve the issue.
* 464284fe1d70dae6a1074432eb52c87825357d8457cf116c5035dd9b71c683a0 additionally describes a 16 MiB reusable pool below 4 GiB using the alignment and size of the Samsung qseecom_ta_region. The diagnostic attaches the pool to SCM so that even single-page extended argument allocations can use device CMA. This association is an experiment. The separate 20 MiB no-map region stays untouched. The DTB was checked on the host. A DTB declaration is not proof of actual allocation.

The separate pool experiment again ended at step 40. The bandwidth and memory experiments were removed from the working build. None of the runs reached a confirmed HMAC operation. Do not retry the same test to establish the cause. The next comparison needs to distinguish an interrupted or waiting call from a missing return from the low-level ARM SMCCC wrapper. Use the same fixed, non-sensitive markers on the previously working ACK path for a control. Do not disable the SMMU, SELinux, AVB or CFI.

The passive BOOT was restored after the final test and answered STATUS at 480 Mbit/s. Its pstore suffix was ps-none. The [XDA porting discussion](https://xdaforums.com/t/porting-kang-keymaster-firmware.3473350/) concerns failures loading a different device's app. The original CWJ1 image reached application registration here. The [SCM listener RFC](https://lore-kernel.gnuweeb.org/lkml/tencent_E2B164FCF1BB7BD1B37CF08EAF0F0F0F9D07@qq.com/T/) describes callbacks after a response. The last confirmed marker precedes that part of the driver, so there is no evidence for a missing listener yet.

## Product

The separate lineage_gtactivexlwifi_gki profile uses real Samsung Keymaster 4.0 over hwbinder, the framework compatibility path, device FCM 7 and an independently determined Android 17 kernel level. The manifest is installed through Soong. No framework compatibility matrix is modified. No API 5 KeyMint service is claimed. Only the two locally extracted and ABI-adjusted Samsung libraries enter this profile. The transport is built from source. The HAL still requires hardware validation under Android SELinux policy, including the APNHLOS firmware path. No Gatekeeper substitute is included.

The userdebug fstab keeps SYSTEM read-only without runtime dm-verity per the [LineageOS charter](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#verity). VENDOR names vbmeta explicitly and PRODUCT also requests AVB. Signed image descriptors remain available for host verification. CACHE as metadata still conflicts with the earlier TWRP layout. Do not deploy the full set until storage, recovery, bootloader AVB handoff and hardware services are validated.

## Reproduction

Use the prepared reference tree, device modules and CWJ1 inputs from the earlier reports. Build the passive diagnostic with bash tablet/qsee/build.sh --gki-ram. It does not require the kmcheck archive. The product and legacy builds share the Android output directory.

```sh
python3 tablet/keymint/stage.py
bash tablet/qsee/transport/vendor-kmi.sh
bash tablet/gki/build.sh
python3 tablet/gki/stage.py
bash tablet/gki/android.sh
bash test-disk.sh gki
```

The VM adds only four matching Google VirtIO drivers to a disposable ramdisk and uses a temporary disk. It has no Qualcomm TrustZone firmware execution. The disk test deliberately fails if Keystore or FBE cannot start.

## Android integration test

The full GKI userdebug build passed checkvintf using the generated directories, mounted APEX metadata and IKCONFIG extracted from the same Google binary packed into BOOT. The product test compared each signed module against its staged counterpart. All five image checksums and the local AVB chain passed. The Android image set has not been installed on the tablet.

The initial userdebug fstab lost its only explicit vbmeta partition when SYSTEM verity was removed. Moving avb=vbmeta to VENDOR fixed first-stage device discovery. QEMU then loaded the 44 tablet modules and four PCI storage modules, reached second-stage Android init, loaded SELinux policy, built SHA-256 verity tables for VENDOR and PRODUCT, and mounted metadata, APNHLOS and userdata. This proves neither FBE unlock nor boot completion.

The original HIDL service manager lookup exited with status 2. Using the hardware service manager via defaultServiceManager() reached status 8 in the subsequent VM boot. This status occurs only after the real hwbinder transport check, both dlopen calls and Samsung factory symbol resolution, when one or both TEE nodes cannot be accessed. Hardware is required to exercise the factory and registration. The VM does not provide these devices. Init retries the service and the full test fails at enablefilecrypto. No software fallback was introduced.
