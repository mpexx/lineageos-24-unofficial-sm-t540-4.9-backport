# Starttest vom 22. Dezember 2026

LineageOS 24.0 UNOFFICIAL, Android 17, en-US. QEMU ARM64 mit 4 GiB RAM, 8 virtuellen CPUs, VirtIO-GPU und leerem USERDATA. [Anleitung](../../vm/README.md) und [Prüfsummen](../SHA256SUMS-vm-en-US).

| Prüfung | Beobachtung |
|---|---|
| Kernel im Gast | 6.18.39-gtactivexlwifi+ |
| SELinux | getenforce meldet Enforcing vor und nach dem Start |
| Init | ro.cold_boot_done bereits gesetzt nach 4,38 s |
| VINTF | COMPATIBLE einschließlich APEX, Kernelversion und Kernelkonfiguration |
| Treble | ro.treble.enabled=true |
| Bootanimation | Exit 0 nach rund 277 s seit Kernelstart |
| System | sys.boot_completed=1 und init.svc.bootanim=stopped |
| Oberfläche | WelcomeActivity und nach einem simulierten Tipp auf Start die LocaleActivity |

![Startseite](Welcome.png)

![Sprachauswahl](Language.png)

QMP-Aufnahmen des laufenden Gasts. Für die Darstellung bei 800 × 480 Pixeln wurde nach dem Start in der Gastkonsole einmalig `wm density 120` ausgeführt. Die im Image hinterlegte Dichte beträgt 240 dpi. Ein `input tap 687 425` öffnete die Sprachauswahl. Die Einrichtung wurde dort beendet, ohne ein Konto anzulegen. Die VM wurde anschließend gestoppt.

## Grenzen

Die VM hat keinen Bluetooth-Controller. Der Bluetooth-Dienst stürzt bei der Suche nach einem HCI-Dienst wiederholt ab. SELinux blockiert weiterhin einzelne Zugriffe, darunter auf die Seriennummer und auf sysfs-Statistiken. Es wurden keine pauschalen Freigaben dafür erteilt. Die erste Einrichtung, Alltagsstabilität, Audio, Funk und der physische Touchscreen wurden nicht vollständig getestet. Die VINTF-Prüfung gilt für dieses System-Vendor-Paar. Sie belegt weder einen Versionssprung noch die Erfüllung sämtlicher LineageOS-Anforderungen.
