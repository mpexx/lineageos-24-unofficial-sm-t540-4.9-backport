# Tablet-Port SM-T540 r03 mit ACK 6.18.39

Historischer Prüfstand vor der [Überarbeitung von Speicher und Keystore](Storage.md).

Laborstand vom 22. Dezember 2026 für LineageOS 24.0, Android 17, userdebug, en-US. **Nicht flashen.** Der Test lief ausschließlich in QEMU. Die aktive Nura-Installation benötigt USERDATA und VENDOR.

## Ergebnisse

| Prüfschritt | Ergebnis |
|---|---|
| Kernel und Gerätetreiber | Aus Quellen gebaut, 6.18.39-gtactivexlwifi+, Panel und Eingabe einschließlich Akkutreiber fest eingebaut |
| Samsung-Layout | Partitionsgrößen gegen PIT geprüft, BOOT 64 MiB, äußeres Bootformat v1 |
| Gerätebaum | r03-DTB bytegleich zum bisherigen Port, einschließlich der vorhandenen dtc-Warnungen |
| ARM64-Übergabe | BusyBox-Test bei 0x80000, 0x11c000 und 0x10c000 bestanden, Binder, SELinux-Schalter, BPF und Device Mapper geprüft |
| Android-Images | Fünf SHA-256-Prüfsummen und lokale AVB-Prüfung bestanden |
| VINTF | COMPATIBLE einschließlich APEX und Kernelkonfiguration nach Umstellung vom veralteten HIDL-CAS-Dienst auf AIDL |
| Android-Start | Erste und zweite Init-Phase erreicht. ro.cold_boot_done nach 4,24 Sekunden bereits gesetzt. SELinux Enforcing bleibt aktiv. |
| Vollständiger Tablet-Start | Offen. Auf der Testplatte fehlt /metadata, /data ist nicht beschreibbar. Nach vier Abbrüchen von keystore2 fordert init nach etwa 26 Sekunden einen Neustart an. |

test-disk.sh prüft ausdrücklich nur den Eintritt in die zweite Init-Phase. Die virtuelle Testplatte hat leeres, unformatiertes USERDATA. Der Tablet-Build enthält keine Software-KeyMint- oder Gatekeeper-Ersatzdienste der VM. Die Meldungen sind kein Hardwaretest. Für den Tablet-Port stehen ein passendes Speicherkonzept und die hardwaregebundenen Sicherheitsdienste aus.

## KMI

Beide externen Treiber wurden aus denselben angepassten Quellen wie die eingebauten Treiber übersetzt. Die Importprüfung zählt mit Modulversionssymbolen 38 Symbole für das Panel und 37 für den Eingabetreiber. Alle sind sowohl in den jeweiligen ACK-Listen als auch in der 6.18-Liste der Plattform vorhanden. Keiner der drei früher fehlenden Importe bleibt übrig.

| Kernel in QEMU | Getesteter Modulsatz | Ergebnis |
|---|---|---|
| 6.18.39 mit gki_defconfig aus dem ACK | Passend gebaut und lokal signiert | Beide Module geladen |
| Google 6.18.16 Android 17 GKI, Build 15097451, 4 KiB | Modulsatz des 6.18.39-Baums | Modulformat wegen abweichender Größe von struct module abgelehnt |
| Derselbe unveränderte Google-Kernel | Für b61cd7ae4209 mit Android Clang r584948b neu gebaut | Beide Module geladen |

Der neuere ACK reserviert zusätzliche Felder in struct module und in der ARM64-KVM-Modulstruktur. Für jeden Zielkernel ist das passende Buildprofil zu verwenden. Die geprüften Module registrieren ihre Treiber in QEMU. Das tatsächliche Binden an die Hardware, der vollständige GKI-Geräteport und ein Versionswechsel bleiben offen.

## LineageOS-Freigabe

Die [Geräteanforderungen](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md) sind die Prüfgrundlage. Der Non-GKI-Tablet-Kernel wird aus Quellen gebaut. SELinux steht auf Enforcing. Der Prüfstand behält die Integritätsprüfung für SYSTEM und VENDOR bei. Dies weicht von der Vorgabe für SYSTEM in userdebug-Veröffentlichungen ab. Es gibt keine Freigabe zur Verteilung als offizieller Build. Hardwarefunktionen, Wiederherstellung, Verschlüsselung, Updates und die Vertrauenskette im Samsung-Bootloader sind weiterhin zu prüfen.
