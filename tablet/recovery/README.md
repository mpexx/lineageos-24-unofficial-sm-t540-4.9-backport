# SM-T540 recovery integration

The original direct VM container has no Samsung r03 handoff. The layout
test builds distinct r03 and QEMU images and executes only the QEMU variant.
Both use a local signing key. The r03 build is experimental. It is not a
release recovery. On the first physical test the early white band appeared
without the green kernel handoff band.

The second r03 build uses five white segments below the first band.
They mark entry into board copying, chosen-node setup, AVB argument
validation, bootargs and external ramdisk setup, and the final size check.
The green band replaces the segments on success. No boot arguments or
identifiers are displayed. These markers are absent in the VM.

## Device layout

The [Tab S5e profile](https://github.com/LineageOS/lineage_wiki/blob/main/_data/devices/gts4lvwifi.yml)
uses a dedicated recovery and a Samsung download transport. Its model list
does not include SM-T540. Only the separation of recovery and normal boot
and the update roles are shared here. The board-specific data comes from
the r03 PIT and CWJ1 firmware. No S5e binaries or partition table are used.

* RECOVERY has 142080 sectors of 512 bytes. The original CWJ1 recovery
  descriptor uses rollback index location 6.
* The ramdisk uses the LineageOS 24.0 recovery executable, the tablet GKI
  modules, and the development DRM driver. The recovery fstab keeps CACHE
  assigned to /metadata like the software development product. The device
  has no dedicated METADATA partition. The original TWRP cache convention
  is incompatible with this assignment. Do not wipe CACHE.
* The separate non-A/B system uses the LineageOS Updater. Trust of the
  development OTA certificate does not establish a working OTA or authorize
  the recovery signing key in Samsung firmware.

## Reproduce

Run from the root of the device repository with the local toolchain and
[archived development images](../../reports/Development.md). Switching
Android products cleans the generated product output. Keep the archived
images under work/gki-dev.

```sh
bash tablet/recovery/build.sh
bash tablet/recovery/test.sh
```

For the layout regression use the verified recovery archive, the pinned
Google reference sources and the lab public key from the [host setup](../avb/README.md).

```sh
bash tablet/recovery/test.sh layout
python3 -B tablet/recovery/test-layout.py
cc -Wall -Wextra -Werror tablet/recovery/test-ramdisk.c -lfdt -o work/recovery-entry/test-ramdisk
work/recovery-entry/test-ramdisk
bash tablet/recovery/check-ota.sh avb-r03-dev
bash tablet/recovery/check-ota.sh avb-r03-gki
```

The optional `python3 -B tablet/recovery/compare.py` expects the archived
[official S5e ZIP, VBMETA and RECOVERY](../../reports/SHA256SUMS-s5e-reference)
and the public AVB verification key `android-ref-public.pem` under
`work/s5e-audit`. It only reads these files. See the [comparison and charter
review](../../reports/Recovery-Vergleich.md) for the exact build and scope.

The test uses a newly allocated virtual GPT, four additional virtual
storage modules, an emulated display at the tablet resolution, and a
virtual keyboard and pointer. No tablet partitions are attached. Build
artifacts and logs are under work/lineage-recovery.

## VM results

The recovery product uses the user variant. The compiled recovery policy
has no permissive domains. The VM loaded 45 tablet modules and four virtio
modules on the reference GKI 6.18. The first XR24 frame appeared after
about four seconds. The [en-US menu](../../reports/lineage-recovery-vm.png)
responded to Down by highlighting Apply update. No selection was executed.
The test checks the change using two actual framebuffer captures.

The recovery ramdisk contains the same development OTA certificate as the
archived Android system. Updater.apk is present in that system. The test
certificate is public and unsuitable for production. The VM boots the
kernel and extended initrd directly. It does not exercise Samsung ABL.

The original direct VM has a USB host controller for input and no USB device controller.
FunctionFS mounts failed in that configuration. Only the dedicated layout below
tests entry into ADB sideload. The direct VM log also contains
enforced denials for ueventd scheduling, charger wake alarms and pstore
access. No blanket permissions were added. See the [development report](../../reports/Development.md)
for the separate Android VM and the physical bootloader rejection.

## Dedicated recovery layout

The v1 image includes a separate recovery ramdisk, an r03 entry payload
and the 857901-byte CWJ1 recovery overlay. The entry validates the initrd
range before handing it to the unchanged GKI. The first unreserved gap
is a conservative laboratory limit. Actual Samsung RAM placement is
unknown. The dedicated image derives its rollback index from the platform
patch in the recovery ramdisk. The recovery BoardConfig uses that same UTC
date convention. The older direct VM container is only an input fixture.
No device rollback state is accessed. As in the r03 BOOT test, the header
does not claim a device patch level before the vendor and kernel audit.

The separate QEMU build adds the four virtio drivers and the Linux
dummy_hcd loopback driver compiled from the matching GKI source. All five
are absent from the r03 layout. QEMU starts the unpacked and verified
entry and ramdisk with a synthetic virtual board. The test waits for
recovery to finish its initial battery check before sending keyboard
input. Recovery sees the virtual USB controller, selects ConfigFS,
mounts FunctionFS and reaches [ADB Sideload](../../reports/lineage-recovery-sideload-vm.png).
The virtual host enumerates the SM-T540 recovery gadget. The BCB write
stays inside a disposable virtual MISC partition. No ADB connection to
the physical device occurs and no update is sent. The VM has no device
serial number. The corresponding USB string write fails. The kernel
also reports a compatibility warning for a FunctionFS descriptor.

## Remaining acceptance tests

A complete install requires a supported SM-T540 boot trust path, a
hardware-tested recovery, and a matching signed package. Recovery install,
add-on install, OTA from a previous build, metadata persistence and the
first physical Android boot are unverified. Keep this target separate from
release builds. See the [LineageOS recovery requirements](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#lineageos-recovery).

## CACHE ownership regression test

Run `python3 -B tablet/recovery/check-storage.py [maintenance-recovery.img]`
from the device tree. The test checks the embedded first-stage fstab in
both archived Android profiles and the recovery fstab in the r03 image.
Only /metadata owns CACHE. It must not be automatically formatted.
The optional maintenance recovery defaults to the sibling TWRP project's
local lineage-v37 build (commit 7f0e0bc). The original v37 is a negative
control because it exposes /cache. Never wipe CACHE in that recovery.
The test checks the packaged configuration. It cannot establish that the
hardware mounted /metadata or retained it across reboots.

The second hardware test displayed exactly three segments. The r03
entry reached append_avb but did not reach external ramdisk setup.
No recovery menu or /metadata mount has been observed on the tablet.

## Recovery handoff failure display

On AVB argument rejection the corrected r03 diagnostic replaces the upper
band with narrow white fields. The lower line stays at three wide fields.
One upper field means no command line, two mean invalid framing and three
mean a repeated field. For four through eleven, subtract four for the
presence mask (1 size, 2 hash algorithm, 4 digest). Eleven therefore means
all names were present but the full argument set was rejected. Presence
alone does not imply a valid value. No values are displayed. The error
path still stops before kernel entry. The isolated field decoder is tested
by compiling and running test-fields.c on the host.

The third hardware image retained a solid top band. Its diagnostic
field-name table contained three absolute link-time addresses. This
result cannot be used to infer missing arguments. The fourth image uses
inline character arrays and checks the physical prepare.o for absolute
relocations before the VM compilation overwrites the object.

The fourth r03 recovery (SHA-256
`3bb89fbb406a2349c1a0aa1413d7361b2f445c0458b876b551aa49479f6ad099`)
displayed four upper fields. The incoming /chosen/bootargs string was
well framed but contained none of the three expected androidboot.vbmeta
fields (size, hash_alg, digest). The handoff stopped before external
ramdisk setup and before any Android mount. This observation is specific
to recovery on the present device configuration. It does not show that
a normal boot with a complete signed Android set has the same behavior.
The PIT was byte-identical across all four reads. Only RECOVERY was
written. BOOT returned to the passive diagnostic between tests.

The host verify-slot test now passes the actual dedicated recovery
libavb command line through the r03 parser. Both signed recovery images
produce the expected size, SHA-256 algorithm and digest in this test.
The on-disk recovery ramdisk ends at the gzip trailer, without a packaged
bootconfig suffix. Neither result establishes what Samsung passes in
memory outside /chosen/bootargs. The host does not supply data to the
physical boot path.

## Fifth recovery transport diagnostic

The upper band retains the error count. The lower band replaces the three
progress markers on failure. The left group is 1 if /firmware/android/vbmeta
is absent, otherwise 2 plus the presence mask for size, hash_alg and digest.
The right group describes the external initrd supplied in /chosen.

| Count | Meaning |
| --- | --- |
| 1 | Missing or malformed initrd addresses |
| 2 | Reversed interval or shorter than the signed ramdisk |
| 3 | Longer than the signed ramdisk, suffix type unknown |
| 4 | Exact length but rejected by the existing RAM range checks |
| 5 | Exact length and accepted range |

The diagnostic reads only DT properties and never dereferences the initrd.
It does not change validation or supply missing data. Test the decoder with
`cc -Wall -Wextra -Werror tablet/recovery/test-transport.c -lfdt -o work/test-transport && work/test-transport`.

The fifth hardware image (6e4b0692) gave 4 / 2 / 4. None of the three
fields was present in the command line or the checked DT node. The
reported initrd length matched the signed gzip exactly. The physical
range check failed independently of the missing arguments.

## Sixth recovery transport diagnostic

The lower right group refines the fifth image's generic range failure.
The other groups and length codes are unchanged. A valid range still
gives 5. On rejection the first applicable category is shown.

* 4 indicates a start that is not page aligned.
* 6 indicates a start before the end of the decompressed entry image.
* 7 indicates an end beyond the first allowed memory window.
* 8 indicates a remaining failure such as overlap with the incoming DT.

These categories are diagnostic only. The original range check remains
authoritative. No ramdisk bytes are read by this diagnostic.

Hardware image 8a57871d displayed 4 / 2 / 7. The end of the exact-size
ramdisk exceeds 0x85700000. No absolute address or content was recorded.

## Physical initrd in a later RAM window

For a page-aligned initrd entirely above the early window, validate the
first bank geometry and exclude the entry image, incoming DT, reservation
tables and fixed reserved-memory regions in both the incoming and target
trees. The output tree is inside the entry image. No external initrd bytes
are read by the test. The exact length requirement is unchanged and the VM
keeps its own placement rules. Code 5 on the lower right means the location
passes, even if the earlier AVB handoff still fails.

Run the fixture tests from the device directory after building the entry.

```sh
for t in ramdisk transport reservations; do
    cc -Wall -Wextra -Werror "tablet/recovery/test-$t.c" -lfdt -o "work/test-$t" || exit 1
    "work/test-$t" || exit 1
done
```

Hardware image 1d207acc displayed **4 / 2 / 5** on the SM-T540. Compared
with 4 / 2 / 7, the later initrd now passes both reservation maps. This
is a geometry check only. No ramdisk content or kernel start is confirmed.
The three expected AVB fields remain absent in /chosen/bootargs and in
the checked /firmware/android/vbmeta properties. The reported length
matches the exact signed gzip with no space for an appended bootconfig.
The entry stopped before the GKI. No new Android system partitions or
VBMETA were written in these three tests. The recovery remains a diagnostic
build. Do not treat this result as validation of the normal boot path.
