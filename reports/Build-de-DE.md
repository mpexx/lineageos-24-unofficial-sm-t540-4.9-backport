# SM-T540 r03 · LineageOS 24.0 · Android 17

**Entwicklungsstand für Offline-Tests. Nicht flashen.** Kein OTA-ZIP, kein TWRP-Installer und keine Freigabe zur Installation. BOOT und VENDOR werden vom bestehenden Nura-System benötigt. Eine Installation kann die bestehende Umgebung und Nutzerdaten gefährden. Es fand kein Schreibzugriff auf das Tablet statt.

## Gebaut und geprüft

- 24.0-20261222-UNOFFICIAL-gtactivexlwifi, ARM64 userdebug, Android 17 API 37. SYSTEM und PRODUCT enthalten ro.product.locale=de-DE. Die Konfiguration enthält zusätzlich die Android-Standardsprachen.
- Aus den Nura-Quellen gebauter Linux-Kernel 7.3.7-gtactivexlwifi mit integriertem Touch- und Paneltreiber. Der Samsung-Kernel 4.9 ist ausgeschlossen.
- Die ARM64-VM bestätigte auf drei Ladeoffsets BinderFS, Binder-Geräte, den Enforcing-Schalter, BPF und Device Mapper. Die Plattform wurde mit dem LineageOS-Manifest und dessen Toolchain gebaut. D8 warnte, dass diese Compilerversion höchstens API 36 unterstützt. Die Erstellung der Images war erfolgreich.
- BOOT, SYSTEM, PRODUCT und VENDOR sind über das lokal signierte VBMeta erfasst. avbtool prüfte die vier Deskriptoren und die Signatur. Für die drei entpackten ext4-Abbilder meldete e2fsck -fn jeweils Status 0. Die fünf SHA-256-Werte stehen in SHA256SUMS-de-DE. Die Entwicklungs- und Android-Testschlüssel sind keine Release-Signatur.
- Die VM verwendete eine temporäre virtuelle GPT-Platte, eine eigene virtuelle Hardwarebeschreibung, die Ramdisk des Builds und die zur Testplatte passenden AVB-Parameter. Android meldete AVB-Erfolg, mountete SYSTEM mit dm-verity, lud die SELinux-Policy und erreichte die zweite init-Phase. Die Korrekturen für cpuset v1 und den optionalen schedtune-Controller ermöglichten das Aktivieren von vier Bootstrap-APEX-Paketen.

## Reproduzierbarer Startstopp

ueventd meldet den Abschluss der Geräteerkennung. Die SELinux-Prüfung beim Setzen von ro.cold_boot_done schlägt fehl. init bleibt bei wait_for_coldboot_done. Auch einige Statusmeldungen von init sind betroffen. Die erzeugte plat_sepolicy.cil enthält die Freigabe von ueventd für cold_boot_done_prop und von init für property_type. Die genaue Ursache ist noch ungeklärt. Vor weiteren Änderungen die tatsächlich geladene Policy, Kontextzuordnung und das Zusammenspiel von libselinux und Linux 7 untersuchen. SELinux blieb im Enforcing-Modus.

Kein Nachweis für eine gestartete Android-Oberfläche oder einen Boot auf dem SM-T540. Die VM bildet weder den Samsung-Bootloader noch die Tablet-Peripherie nach. Firmwarebereitstellung, Hardwarebeschleunigung, Audio, Funk, Kamera, Sensoren, Stift, Verschlüsselung, Wiederherstellung, VINTF und die übrigen LineageOS-Geräteanforderungen bleiben offen. Die Grafik ist für einen ersten Versuch mit ANGLE und SwiftShader konfiguriert.
