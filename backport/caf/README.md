# system13 auf dem SM-T540 r03

Dieser private Entwicklungsstand ersetzt den Software-Renderer von system12
durch den Qualcomm-Stack für die Adreno 615. Er verwendet den Samsung-Kernel
4.9.337 mit den Backports aus dem S5e-Projekt. Der separate GKI-6.18-Bau
bleibt unverändert. Die VM emuliert weder KGSL noch dieses Panel.

## Lokaler Bau

Vom Stamm des Gerätebaums aus arbeiten. Die Eingaben von system10 und
system12 müssen vorliegen. Zusätzlich werden benötigt

- `work/los-system49/upstream-caf-display` aus
  [LineageOS android_hardware_qcom_display](https://github.com/LineageOS/android_hardware_qcom_display/tree/601faec098fd0eb5ad98bc323d62e5479417f623)
  mit HEAD `601faec098fd0eb5ad98bc323d62e5479417f623`.
- Kernelbasis `work/s5e24` mit HEAD `4d88c14d44e2fce7fb1659721ef346f6344e453a`.
- Private T540-Originale unter `sm-t540-linux/work/stock/raw/vendor.img`
  und `sm-t540-linux/work/pm/linux7/nhlos.bin` neben dem Android-Baum.
  Keine Blobs, Images oder Protokolle veröffentlichen.

```sh
bash backport/build.sh system13
python3 -B backport/pack-recovery.py --system13
bash backport/caf/build-caf.sh images
bash backport/caf/test.sh
bash backport/caf/check-vintf.sh
```

Der letzte Befehl prüft die Schnittstellen separat und gibt bei einer
Inkompatibilität einen Fehler zurück. Für diesen Stand meldet er
`COMPATIBLE` für Framework und HALs sowie `INCOMPATIBLE` für die
Prüfung mit der tatsächlichen Kernelversion und Konfiguration.
Die Kompatibilitätsmatrix für FCM 7 enthält keinen Eintrag für Linux 4.9.
Es wurde keine andere Kernelversion zur Bestätigung vorgegeben.

## Umsetzung und Tests

- Sechs GPU-Firmwaredateien sind im Kernel eingebettet. Der Packtest
  vergleicht ihren Inhalt im fertigen BOOT mit den lokalen Samsung-Dateien.
  Die Start-Ramdisk und der Gerätebaum entsprechen system10.
- Der Android-Bau erzeugt unter `hardware/qcom-caf/sdm845` einen temporären
  Namensraum mit den gezielt ausgewählten UAPI-Headern, CAF-Quellen und
  15 geprüften ARM64-Bibliotheken des T540. Nach dem Bau liegen die
  Zwischendateien im ignorierten Arbeitsverzeichnis. Die temporären
  Änderungen an Android-Quellen und Produktkonfiguration werden rückgängig
  gemacht. Ein bereits existierender Namensraum wird nicht überschrieben.
- HIDL Composer 2.3 registriert `display.qservice` über Vendor Binder und
  ruft ihn unmittelbar wieder ab. Der Test wertet dafür die kompilierte
  SELinux-Richtlinie aus. Er prüft außerdem KGSL, ION, die Health-HAL,
  Dateikontexte, die tatsächlichen ELF-Dateien im Image, Prüfsummen,
  Partitionsgrößen und alle drei ext4-Dateisysteme.
- Der private SurfaceFlinger meldet nach erfolgreichem Erstellen des
  GL-Kontexts eine feste Kategorie. `T540GFX stage=egl_adreno615` steht
  für einen Adreno-615-Renderer ohne ANGLE. `egl_other` markiert eine
  andere Rendererkennung. Ein fehlender Marker erlaubt keine Aussage,
  insbesondere wenn der Ringpuffer des Kernels bereits überschrieben ist.
  Ein statischer Test oder eine sichtbare Animation allein bestätigt
  keine Hardwarebeschleunigung.
- Der WLAN-Test prüft den eingebauten Kernel-Treiber und die Lücken
  im Android-Image. Für die WLAN-Integration siehe [WIFI.md](../WIFI.md).
  Eine Audioausgabe wurde mit diesem Build noch nicht geprüft.

```sh
python3 -B backport/wifi-preflight.py system13 --kernel work/los-system49/system13/kernel --strict
(cd work/los-system49/confirmed-touch-system12 && sha256sum -c SHA256SUMS)
```

## Umfang des Hardwaretests

SYSTEM enthält unter anderem die auf ION und das ältere Gralloc
abgestimmten Bibliotheken. VENDOR enthält die neuen HALs und BOOT die
GPU-Firmware. Beim Vergleich der 448 Dateien und Verweise in PRODUCT
unterschieden sich nur Zeitstempel und Build-Nummer in `etc/build.prop`.
Deshalb bleibt PRODUCT auf dem Stand von system12. Für einen Rückweg
liegen SYSTEM, VENDOR und BOOT des bestätigten system12 lokal vor.
VBMETA, RECOVERY und USERDATA gehören nicht zu diesem Grafiktest.

## WebView auf dem 4.9-Port (system20)

S5e-Vergleich für LineageOS 24.0, abgeglichen mit den Remote-Branches:

- [WORKLOG](https://github.com/anton-scholten/lineageos-galaxy-tab-s5e/blob/57e82cf/WORKLOG.md#L1331-L1334)
  beschreibt einen separaten Bromite-Fehler. Dort funktionierte System-WebView.
- [gts4lvwifi_defconfig](https://github.com/anton-scholten/android_kernel_samsung_sdm670/blob/4d88c14d4/arch/arm64/configs/gts4lvwifi_defconfig#L613)
  aktiviert Ashmem. Im gemeinsamen Gerätebaum e675b4e fehlt ein Zwang
  zu `sys.use_memfd=true`.

Mit SYSTEM aus system13 und VENDOR aus system19 lud curl die Testseite.
In Jelly blieb sie leer. Im isolierten Renderer scheiterte
`readlink(/proc/self/fd/...)` mit EPERM. In
`system/core/libcutils/ashmem-dev.cpp` liefert dann `is_memfd_fd` false.
Die folgende Ashmem-Operation (ioctl 0x7705) auf dem memfd wurde abgelehnt.
Der temporäre Build-Patch entfernt nur die Mainline-Vorgabe für diesen
Gerätebuild. Die Android-Standardauswahl prüft die Unterstützung der
SELinux-Klasse memfd_file. Die Sandbox und die SELinux-Regeln bleiben gleich.

```sh
bash backport/caf/build-caf.sh wifi-ashmem
bash backport/caf/test.sh system20
bash backport/caf/check-vintf.sh system20
```

Der Versuch setzt den geprüften VENDOR-Stand system19 voraus. Für die
Rückkehr liegt das zuvor gestartete SYSTEM unter
`work/los-system49/confirmed-setup-system13` im lokalen Arbeitsbereich.

**Hardwareergebnis:** SYSTEM aus system20 mit VENDOR aus system19 und
BOOT aus system14. Im Dateivergleich gegen das gesicherte SYSTEM aus
system13 änderten sich ausschließlich die drei build.prop-Dateien.
Heimdall bestätigte den SYSTEM-Upload, die Neustartbestätigung fehlte.
Android meldete sich erneut per autorisiertem ADB mit SELinux Enforcing.
`sys.use_memfd` war wie erwartet nicht gesetzt. Nach dem Entsperren und
Neuladen bestätigte der Nutzer sichtbaren Text auf example.org. Der
automatische UI-Test fand WebView, konnte den Seitentext selbst aber
nicht bestätigen. Im erfassten Protokoll blieben einzelne readlink-Fehler,
ohne die früheren 0x7705-Ablehnungen des isolierten Renderers. Dies ist
ein Test der Beispielseite, keine allgemeine WebView-Kompatibilitätsprüfung.

Offline-Imageprüfungen und HAL-Abgleich bestanden. Die Kernel-FCM-Prüfung
bleibt für Linux 4.9.337 inkompatibel. Keine Änderung an VBMETA.
SYSTEM-SHA-256:
`33c1b84d13d6ddf0d5c47dcd43d82ac3771646e28a2e9cbcd49d67bed5ee3afd`.
