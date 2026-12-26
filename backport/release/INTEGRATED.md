# SM-T540 · System 37 · integriertes PRODUCT

Die ROM bleibt Google-frei. Android und der Updater finden unter
`/product` einen Link auf `/system/product`. Die frühere PRODUCT-Partition
bleibt ungenutzt. Die ZIP enthält und schreibt ausschließlich SYSTEM,
VENDOR und BOOT. Die PIT bleibt unverändert.

## Lokaler Build

Vorausgesetzt sind der geprüfte system36-Arbeitsbaum, dessen RAM-Disk,
die Samsung-Dateien und derselbe geschützte Schlüsselsatz in T540_KEYS.
Alle Befehle im Gerätebaum ausführen. Die temporären Geräte-Patches
und die Kernel-Patches laufen in getrennten Quellbäumen.

```sh
bash backport/build.sh system37
python3 -B backport/pack-recovery.py --system37
bash backport/caf/build-caf.sh audio-camera auth integrated
python3 -B backport/release/audit.py "$T540_KEYS" ../../../out/target/product/gtactivexlwifi
bash backport/caf/test.sh system37 >work/los-system49/system37/test.log
bash backport/caf/check-vintf.sh system37
```

Die HAL-Prüfung muss erfolgreich sein. Die vollständige VINTF-Prüfung
meldet weiterhin den dokumentierten Konflikt mit Kernel 4.9.337.
Bei zusätzlichen Fehlern die ZIP nicht verwenden.

```sh
bash backport/ota/payload.sh 37
bash backport/ota/compile.sh 37
bash backport/ota/sign.sh 37
T540_RELEASE=37 python3 -B backport/ota/verify.py
```

## Optionale Google-Dienste

Lineage Recovery benötigt den ursprünglichen Soong-Baugraphen des Recovery
und das öffentliche release.x509.pem aus dem
[MindTheGapps-Release für Android 17 ARM64](https://github.com/MindTheGapps/17.0.0-arm64/releases).
Der Generator prüft die SHA-256-Summe des Zertifikats.

```sh
python3 -B backport/ota/manual-sideload.py
python3 -B backport/ota/factory.py --file-installer --manual-adb --mtg-cert "$MTG_CERT"
WIPE_TEST=1 bash backport/test-recovery.sh system-release
bash backport/test-recovery.sh system-release
```

Beide öffentlichen Schlüssel gelten für den gesamten Recovery-Installer.
Bei einer fehlgeschlagenen Signaturprüfung kann nur ein am Gerät manuell
gestarteter ADB-Sideload nach ausdrücklicher Bestätigung fortgesetzt werden.
Für die geprüfte ROM und das passende MindTheGapps-Paket wird keine
Ausnahme erwartet. Bei einer Warnung abbrechen und die Datei prüfen.

Die Installation erfolgt getrennt nach der ROM vor dem ersten Android-Start.
Der ROM-Installer ersetzt SYSTEM vollständig und führt keine addon.d-Sicherung
aus. Bei einer Neuinstallation der ROM müssen auch die optionalen Google-Dienste
wieder installiert werden. Keine Google-Pakete in die Veröffentlichung aufnehmen.

## Prüfung der Installation

Recovery 35g meldete beim Test mit MindTheGapps 17.0.0 ARM64 vom
27. November 2026 Status 0. Trotzdem fehlten alle 36 erwarteten Dateien.
Im VM-Test verweigerte SELinux das Anlegen der temporären Toybox-Links
und den Kopiervorgang nach SYSTEM. Das Installationsskript prüft den
Rückgabewert von `cp` nicht.

Der Generator kompiliert aus den geprüften Recovery-CIL-Dateien eine eigene
Richtlinie. Sie erlaubt der Recovery-Domäne unter anderem das Schreiben
von Dateien mit den Typen `system_file` und `system_lib_file`. Die Ausnahme
gilt im Recovery auch für andere dort gestartete Installer. Sie ist nicht
an den Namen oder die Signatur eines einzelnen Pakets gebunden. Deshalb
bei unbekannter Signatur mit „No“ abbrechen. Die Richtlinie des laufenden
Android bleibt unverändert. SELinux bleibt in beiden Systemen Enforcing.

Nach dem ersten Start das aktive Google-APEX, die Paketpfade von
`com.google.android.gms` und `com.android.vending` sowie die Prüfsummen
der Dateien in `/system/product` und `/system/system_ext` kontrollieren.
Die Variante VelvetTitan ist laut Installationsskript ausschließlich für
`tangorpro` bestimmt. Auf diesem Tablet wird Velvet installiert.

## Ergebnis auf dem SM-T540 vor der Bereinigung der BOOT-Buildangaben

Mit Lineage Recovery, Factory Reset, der ROM und anschließendem separaten Sideload von
`MindTheGapps-17.0.0-arm64-20261127_104311.zip` vor dem ersten Start
stimmten alle 36 SHA-256-Prüfsummen überein, darunter 20 APK/APEX-Dateien.
Android 17 meldete den Start als abgeschlossen, SELinux Enforcing und
1,7 GiB frei auf SYSTEM. Das APEX war unter `/apex/com.google.android.gmssystem`
aktiv, Google Play-Dienste liefen und der Play Store öffnete die Ansicht
für nicht angemeldete Benutzer. Kontoanmeldung und App-Download wurden
nicht geprüft. Im VM-Test blieb beim Kopieren von libjni_latinimegoogle.so
die spezifische Kennzeichnung system_lib_file erhalten. Die Umkennzeichnung
zu system_file wurde verweigert. Der Dateiinhalt stimmte überein.
