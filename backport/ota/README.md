> Historische Build-Notizen. Für die aktuelle Version siehe [Installation](../../INSTALL.md) und [Build mit integriertem PRODUCT](../release/INTEGRATED.md).

# Lineage Recovery und Sideload für system35

Lokales Entwicklungsupdate für das bereits entsperrte SM-T540 r03 mit
LineageOS system35, Samsung-Keystore und passender bestehender AVB-Konfiguration.
Kein allgemeines Umstiegspaket von Android-Stock oder Software-KeyMint.
Keine automatische Formatierung. Vor einem Hardwaretest Daten sichern.
Das System bleibt ein userdebug-Build mit Testschlüsseln. Die separate
OTA-Signatur macht daraus kein Release-Image.

## Erzeugung im Geräte-Repository

Voraussetzungen sind die geprüften Images und das Testprotokoll aus
[system35](../SYSTEM35.md), die beiden Recovery-Ramdisks und recovery.img
aus [recovery01](../README.md), Android NDK, LineageOS-Hosttools, protoc
und OpenSSL. Der Zeitstempel in sign.sh gehört ausschließlich zu diesem
Build. Bei einer neuen Version die Firmware-Metadaten aktualisieren.

```sh
bash backport/ota/payload.sh
bash backport/ota/compile.sh
bash backport/ota/sign.sh
python3 -B backport/ota/menu-keys.py
python3 -B backport/ota/recovery.py --swap-keys
bash backport/test-recovery.sh system35c
python3 -B backport/ota/verify.py
cd work/los-system49/ota35/dist
sha256sum recovery-35c.img lineage-*.zip > SHA256SUMS-35c
sha256sum -c SHA256SUMS-35c
```

Der lokale private OTA-Schlüssel liegt getrennt unter
`work/los-system49/private-ota35/`. Diesen Ordner vertraulich sichern und
niemals weitergeben. Nur das öffentliche Zertifikat kommt in die Recovery
und das ZIP. Die Recovery verwendet weiterhin den bisherigen Testschlüssel
für den AVB-Footer. Der Build ändert keine VBMETA-Partition.

## Installation per ADB-Sideload

1. Ausschließlich das passende recovery-35c.img auf RECOVERY installieren.
   Es ersetzt die bisherige TWRP-Diagnose. Das geprüfte TWRP-Abbild für
   eine Rückkehr per Download-Modus auf dem Rechner bereithalten.
2. Direkt in Lineage Recovery starten. Apply update und Apply from ADB
   wählen. Kein Factory Reset. Bei einer Signaturwarnung abbrechen.
3. Im geprüften dist-Verzeichnis an genau einem Testgerät ausführen.

```sh
adb sideload lineage-24.0-system35-gtactivexlwifi.zip
```

4. Auf die erfolgreiche Abschlussmeldung der Recovery warten, dann
   Reboot system now wählen. Während der Übertragung USB angeschlossen
   lassen. Ein abgebrochener Schreibvorgang kann den Start verhindern.
   Bei Fehlern die Meldung in der Recovery prüfen. Es gibt keinen
   zweiten Slot und kein automatisches Rollback.

Das statische ARM64-Programm für Recovery-API 3 prüft Gerätenamen,
Recovery-Markierung, vier feste eMMC-Pfade und exakte Größen. Es öffnet
alle vier Ziele exklusiv, prüft alle Nutzlasten vorab und vergleicht
jedes geschriebene Image nach fsync per SHA-256. Reihenfolge ist SYSTEM,
VENDOR, PRODUCT, BOOT. Weder USERDATA noch CACHE, MISC, RECOVERY oder
VBMETA sind Schreibziele des ZIPs. Recovery 35b nutzt unabhängig vom ZIP den Bootloader Control Block
in MISC. Ein automatisches Fortsetzen nach Stromausfall ist nicht vorgesehen.

Die lokale Prüfung verifiziert die Signatur über das gesamte Archiv
gegen das eigene Zertifikat. Sie verwendet denselben Transfercode auf
regulären Testdateien und prüft falsche Größe und beschädigten Datenstrom.
Die VM prüft Menü und USB-Sideload mit virtuellem USB-Controller und
VM-Kernel. Sie prüft keine echten Schreibzugriffe des 4.9-Kernels.

## Hardwaretest der ursprünglichen Recovery 35 auf dem zweiten SM-T540

Heimdall bestätigte den Upload von RECOVERY. Die Neustartbestätigung
blieb aus. Das Gerät startete per Tastenkombination ins Lineage Recovery
und wurde nach Auswahl von Apply from ADB als gtactivexlwifi im
Sideload-Modus erkannt. ADB meldete zum Abschluss Total xfer 2.36x
und Exitcode 0. Die Fortschrittsanzeige überschritt 100 Prozent, da
mehrere Lesevorgänge erforderlich sind. Der Nutzer beobachtete die
Schreib- und Prüfphase von SYSTEM und bestätigte die Rückkehr zum Menü.
Beim Start und beim Abschluss erschien die erwartete BCB-Warnung zu
/misc. Diese Recovery kann dort keinen ausstehenden Startauftrag löschen.

Nach „Reboot system now“ startete system35 regulär, vom Benutzer und
über sys.boot_completed=1 bestätigt. Die Prüfsummen von framework.jar,
Aperture.apk, mixer_paths.xml und precompiled_sepolicy stimmten mit dem
lokalen Build überein. SELinux blieb Enforcing. Android meldete Adreno 615,
acht aktive CPU-Kerne, zwei Kameras, eine validierte WLAN-Verbindung und
einen erhaltenen Fingerabdruck. Getestet wurde die erneute Installation
derselben Version, keine Neuinstallation oder Migration.

## Recovery 35b

Die Oberfläche nutzt ro.minui.default_rotation=ROTATION_DOWN, damit
der USB-Anschluss beim Lesen unten liegt. Die Recovery-fstab enthält
/dev/block/platform/soc/7c4000.sdhci/by-name/misc als emmc für /misc.
Auf diesem SM-T540 zeigt der Link auf mmcblk0p34. Die Recovery verarbeitet
den BCB selbst. Es wird kein leeres MISC-Image geflasht. Die Signatur
des system35-ZIPs bleibt mit dem eingebetteten Zertifikat kompatibel.

Die ARM64-VM verwendet ausschließlich eine synthetische VirtIO-Disk für
MISC. Der Test prüft den geleerten 2048-Byte-BCB im Menü, den Auftrag
beim Aufruf von Apply from ADB und das unveränderte Nachbarfeld sowie
den Auswahlwechsel auf der um 180 Grad gedrehten Anzeige.

Hardwaretest 35b bestanden. USB unten, Menü lesbar, keine BCB-Warnung
beim Start oder Abbruch des Sideloads, normaler Android-Start. Die beiden
Lautstärketasten bewegten die Auswahl dabei entgegen der erwarteten Richtung.

## Recovery 35c

menu-keys.py verwendet den lokalen Soong-Buildgraph und die vorhandenen
Objekte des Recovery-User-Builds. Zuerst wird die Ausgangsbibliothek zum
Vergleich byteidentisch verlinkt. Nur für diese Recovery wird die Behandlung
von KEY_VOLUMEUP und KEY_VOLUMEDOWN in Device::HandleMenuKey getauscht.
Die Android-Tastenbelegung und die Power-Tastenkombinationen bleiben
unverändert. Der Vergleich der beiden Ramdisks ergab als einzige Änderung
system/lib64/librecovery_ui.so. Die VM testet mit Pfeiltasten.
