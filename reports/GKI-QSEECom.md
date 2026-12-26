# QSEECom vendor modules for the reference GKI

The six-module stack builds against the exact source and prepared headers used for the unmodified Android 17 reference GKI. All six modules loaded together in QEMU using Google's actual kernel binary.

This corrects the earlier assumption that the QSEECom kernel interfaces necessarily have to become new GKI exports. The Qualcomm SCM implementation can be built as a vendor module together with its own dependent modules. Their private inter-module exports are accounted for separately. Only the remaining imports cross the GKI boundary.

The test does not establish that the GKI boots the SM-T540, that these modules bind on the tablet or that the other SoC drivers are ready as modules. The tablet hardware tests still run the ACK 6.18.39 diagnostic kernel.

The reference source revision is b61cd7ae42094609ac6e6f1b8b06842638696906 and the reference binary reports 6.18.16-android17-1-gb61cd7ae4209-ab15097451-4k. The compiler is the checkout's Android Clang r584948b. The reference source configuration and generated release were compared before and after the vendor module build and did not change. The kernel binary was not rebuilt or renamed.

The SCM, TZ memory and MDT sources come from the pinned 6.18.39 diagnostic source with its selected QSEECom backport. The TEE core comes from the exact reference source. The QSEECom TEE front-end comes from the pinned upstream candidate used by the earlier transport tests. The external build enables those vendor components for their own compilation and redirects their public includes to the matching vendor headers. It does not enable them in the GKI configuration.

| Module | Imports crossing the GKI boundary, including modversions | Imports outside the reference KMI |
|---|---|---|
| mdt_loader.ko | 14 | 0 |
| qcom-scm.ko | 70 | 0 |
| qcom_qseecom.ko | 13 | 0 |
| qcom_tzmem.ko | 26 | 0 |
| qseecomtee.ko | 38 | 0 |
| tee.ko | 75 | 0 |

The audit uses abi_symbollist from the independent platform prebuilt, accounts for symbols exported by this vendor module set, and checks both undefined ELF imports and modversion imports. The QEMU test signs the modules with the existing local reference-build key, retains the kernel's module-loading settings and verifies the SELinux enforce switch. It uses no disks or networking.

The VM output contains T540 GKI VENDOR LOAD PASS and a clean poweroff. No unknown symbol, symbol-version disagreement, invalid module format or kernel panic was observed.

The GKI has no devtmpfs in this profile. The VM test uses fixed initramfs device nodes and does not assume devtmpfs is present. The first test failed on that mount before attempting any module load. The corrected test removes that mount.

Reproduction from the device repository requires the existing prepared reference build from ack/reference.sh, the prepared diagnostic transport source and the pinned TEE front-end.

```sh
bash tablet/qsee/transport/vendor-kmi.sh
python3 tablet/qsee/transport/vendor-kmi.py
bash tablet/qsee/transport/vendor-load.sh
```

This is a KMI import and module-load test. GKI certification, a complete vendor module package, device-tree integration, hardware binding, trusted boot and a full Android VINTF/Keystore boot remain to be verified. No product image includes these modules yet.
