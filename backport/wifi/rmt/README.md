# SM-T540 remote storage for the 4.9 port

The CWJ1 storage daemon opens the main calibration partitions read-write.
This development service instead answers the modem from anonymous per-process
snapshots. Changes survive logical close and reopen and disappear when the
service exits. Even a forced sync affects only the snapshots. This is intended
for this tablet's Wi-Fi bring-up. It provides no persistent calibration updates.

## Integration

* Include the Soong module `t540-rmtfs` in the vendor product. Run it as
  `vendor.rmt_storage` using `/vendor/bin/t540-rmtfs`. Disable the stock
  service and any duplicate service 14 publisher.
* Start as root with group system and capabilities `NET_BIND_SERVICE SETUID SETGID`.
  Use a disabled oneshot service. After binding, the service drops all
  supplementary groups, switches to UID/GID 2991, sets no-new-privileges
  and starts consuming requests.
* Permit the service domain to set `vendor.t540.rmt.ready`. The initial value
  is 0. Start the modem clients only once this value reaches 1. Clear it and
  stop dependent clients when the init service stops, including unexpected
  termination. Keep the modem restart guard active.
* Give the service permission to follow the four by-name links and to
  read and stat the corresponding block devices. Keep the prohibition on
  block writes. No mount, block ioctl, persist, EFS or data directory access
  is needed. The service checks the opened descriptors before reading.
* Allow the UIO character device to be mapped read-write and grant read
  access to the matching sysfs attributes. The 10-second discovery window
  accommodates delayed uevent processing. Failure leaves readiness unset or 0.
* Allow the existing Samsung IPC service socket operations. No module loading,
  modem power control or writes to firmware partitions are performed here.

| Android by-name link | Major/minor | Remote path |
| --- | --- | --- |
| modemst1 | 179/26 | /boot/modem_fs1 |
| modemst2 | 179/27 | /boot/modem_fs2 |
| fsc | 179/28 | /boot/modem_fsc |
| fsg | 179/8 | /boot/modem_fsg |

Each partition must be exactly 2 MiB. The UIO map must start at 0xfe301000,
span 2 MiB and belong to the same device as /dev/uio0. The SM-T540 transport
uses relative offsets as well as physical addresses. Bounds are checked
before copying any range in a request.

The protocol follows linux-msm/rmtfs service 14 version 1 and the local
sm-t540-linux postmarketos/radio transport, UIO and WLFW framing. Linux's
node 1 is excluded. The first valid remote OPEN selects the peer node for
this service lifetime. This assumes trusted remote firmware and is not
cryptographic peer authentication. Diagnostic messages contain fixed
startup and status labels only.

## Offline checks

Run `bash backport/wifi/rmt/check.sh` from the device repository with the
sibling sm-t540-linux checkout and its pinned local qrtr and rmtfs source
trees. The test uses their reference codec for all five QMI methods and
simulates the block reads and UIO checks entirely in host memory. The host
suite uses AddressSanitizer and UndefinedBehaviorSanitizer. Leak detection
is disabled for traced environments. The script also cross-links the Android
arm64 PIE using the local NDK. These checks do not exercise physical radio
hardware, Android init or SELinux policy.
