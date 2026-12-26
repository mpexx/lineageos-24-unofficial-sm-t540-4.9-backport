# SM-T540 normal boot verification

This is an offline development workflow. Do not flash any generated set.
Samsung rejected the lab public key on the tablet. The verifier models
a root of trust on a host. It cannot change Samsung's trust decision or
read or write a hardware rollback counter.

## Inputs and scope

The device repository lives under device/samsung/gtactivexlwifi in the
LineageOS 24.0 checkout. Use the Android 17 build tools, host libavb and
BoringSSL from that checkout, the original private lab key under work,
the pinned Google 6.18 kernel, and the sources and prerequisites listed in
[the GKI report](../../reports/GKI-Boot.md). No signing secret is in Git.
The SHA-256 pin in verify.py covers the AVB-encoded public key. An image
cannot choose its own trust anchor. The host, source checkout, tools,
working directories and pin must be trusted.

The normal boot profile uses non-A/B BOOT, a single top-level VBMETA,
and SYSTEM, PRODUCT and VENDOR hashtrees. It covers the Android OS.
It does not authenticate Samsung's firmware, validate a separate recovery
or test a production OTA. The separate [Recovery test](../recovery/README.md)
uses its own offline container. There is no physical flashing step here.

The host adapter also supports a separate dedicated recovery verification
test with a pinned public key and rollback slot 6. The normal boot tests
keep their existing slot and required descriptors. See the [recovery
layout tests](../recovery/README.md#dedicated-recovery-layout).

## Test the archived Android images

Run from the root of this device repository. The public key export is
needed once on the signing machine. Verification needs only the public key.

```sh
bash tablet/avb/build-host.sh
openssl pkey -in work/avb.pem -pubout -out work/avb-lab/public.pem
python3 tablet/avb/verify.py gki-android
python3 tablet/avb/verify.py gki-dev
```

The host adapter calls Android 17's avb_slot_verify in strict mode with
a pinned public key. It has read access only to the regular BOOT and VBMETA
files. The simulated lock state and placeholder GUID are internal to the
host model. The adapter exposes only the rollback index, byte count and
SHA-256 digest. The Python check verifies the signed descriptor inventory,
recomputes the three filesystem trees with avbtool, checks the BOOT footer
and compares the payload with the exact GKI and ramdisk. An archived
zero-index image can pass the consistency check. There is no claim of
rollback protection for that archive.

## Rebuild the tablet layout in separate staging directories

```sh
T540_AVB_STAGE=1 bash tablet/dev/android.sh
python3 tablet/avb/verify.py avb-r03-dev
T540_AVB_STAGE=1 bash tablet/gki/android.sh
python3 tablet/avb/verify.py avb-r03-gki
```

Run the products sequentially. The staging switch keeps the archived
tablet sets intact. Android product output is shared and may be cleaned
when switching products. The final signing step verifies Android's input
VBMETA and the independent BOOT. It preserves the top-level index at
location zero and checks that it matches the signed platform security
patch date in UTC. The patch timestamp is a build counter convention,
not a new vendor patch claim. Images for a given patch month have the
same counter. Hardware persistence and cross-version updates remain untested.

## Signed QEMU fixture

```sh
bash tablet/avb/build-vm.sh
python3 -B tablet/avb/test-host.py
bash test-disk.sh signed-dev
```

This fixture pins the [archived development images](../../reports/SHA256SUMS-development)
and four Google virtio modules. It uses software credentials. For an isolated rebuild of the same patch month use
`bash tablet/avb/build-vm.sh avb-r03-dev` instead. Both paths verify the
source with the pinned key and compare all three filesystem images. The new
VM-only BOOT contains the reference kernel and the extended VM ramdisk.
The signed VBMETA covers that BOOT and the original three filesystem images.
The lab minimum index is fixed for this fixture. The negative tests exercise
a different RSA public key, a higher minimum index and a corrupt BOOT copy.

QEMU starts the kernel and initrd extracted from verified BOOT. QEMU
constructs its own hardware description. It does not execute the r03
trampoline, Samsung's boot stages or an immutable hardware verifier.
The three AVB handoff parameters are derived from the verified result.
No lock or verified boot state is synthesized for Android. The runtime
check compares the digest and size in the kernel log and the two active
verity roots against the signed metadata. Logs and captures are local
under work/avb-vm. See [the requirements audit](../../reports/AVB.md).

## Development diagnostics

For a signed development build with a filtered crash log on the isolated
VM UART, use the following sequence. The diagnostic product does not
package a tablet image. No interactive service is started by the logger.

```sh
T540_VM_LOGCAT=1 bash tablet/dev/android.sh
bash tablet/avb/build-vm.sh trace
bash test-disk.sh signed-trace
```

The trace uses a separate directory under work/avb-vm-trace. Rebuild the
normal development target with T540_VM_LOGCAT unset. The packaging script
rejects an installed VM trace file. Test that build and its interactive
welcome screen on a fresh disposable disk as follows.

```sh
T540_AVB_STAGE=1 bash tablet/dev/android.sh
bash tablet/avb/build-vm.sh avb-r03-dev
T540_VM_UI=1 bash test-disk.sh signed-dev
```

The extra UI check rejects crash helpers, system_server rendering denials
and a trace service. In the 1200x1920 dark en-US setup wizard it uses the USB
keyboard, checks focus on Start before pressing Enter, then samples the
language picker and counts changed pixels outside the status and navigation
bars. Review both captures to identify the actual destination. The USB tablet
pointer did not advance setup. Physical touch input remains untested.

## Samsung CWJ1 recovery chain comparison

CWJ1 includes a recovery chain descriptor at rollback location 6. The
[AOSP standalone recovery model](https://android.googlesource.com/platform/external/avb/+/master/README.md#booting-into-recovery)
is also tested. The chained fixture uses the local pinned lab key, unchanged
GKI 6.18 and the same signed recovery. It reproduces only the recovery
relationship, not the Samsung firmware partitions or Samsung trust anchor.

```sh
bash tablet/avb/build-host.sh
python3 -B tablet/avb/test-host.py
python3 -B tablet/recovery/test-layout.py
python3 -B tablet/avb/test-chain.py
bash tablet/recovery/test.sh chain
T540_VM_UI=1 bash test-disk.sh signed-chain
```

The two QEMU tests require existing signed VM and recovery-layout fixtures.
The Android 17 host library checks each chain for both requested partitions
and compares the actual command line to the r03 parser. A temporary copy
with a changed recovery byte must fail verification. With the VM marker
present, the VM runner exports the verified result into the virtual handoff.
The VM runs the development profile with software KeyMint. It has no USB
passthrough or access to the tablet.

The initial normal VM boot failed to resolve /dev/block/by-name/recovery.
The first-stage mount code reads /firmware/android/vbmeta/parts to request
early device nodes. The chained profile now declares vbmeta,recovery in
both VM and physical board trees. This declaration identifies partitions.
It does not supply an AVB size, algorithm or digest to the bootloader.

With the matching development output present, use
`bash tablet/avb/build-chain.sh` for the separate work/chain-r03-dev fixture
and `bash tablet/avb/prepare-transport.sh` for the transport copy. The latter
replaces sparse gaps with explicit fill data and checks the expanded bytes
and signed descriptors. Neither command accesses hardware. An offline
signature check cannot establish Samsung bootloader acceptance.
