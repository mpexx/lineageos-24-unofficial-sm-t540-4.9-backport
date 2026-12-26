> Historische Build-Notizen. Für die aktuelle Version siehe [Installation](../../INSTALL.md) und [Build mit integriertem PRODUCT](../release/INTEGRATED.md).

# LineageOS 24.0 für SM-T540

Interne Stufe 36, Produkt lineage_gtactivexlwifi, Variante user.
Die Paketnamen enthalten das Datum und UNOFFICIAL. Der Kernel bleibt
4.9.337 aus system33. Die Android-HAL-Prüfung ist separat vom nicht
erfüllten Android-17-Kernellevel zu bewerten. Dieser Build ist kein
offizielles LineageOS-Release. Den Bootloader nicht wieder sperren.

Der erste Schlüsselsatz wurde mit generate.sh aus dem bestehenden
APEX-Inventar von system35 und dem vorhandenen privaten OTA-Schlüssel
für Recovery 35b erzeugt. Für Folgeversionen immer dasselbe geschützte
Verzeichnis verwenden und offline verschlüsselt sichern. Das Skript
akzeptiert nur einen neuen Zielordner. Die privaten Dateien sind
unverschlüsselt und dürfen weder ins Repository noch in Logs gelangen.

Aus dem Gerätebaum mit T540_KEYS als absolutem Pfad ausführen.

```sh
export T540_KEYS
bash backport/caf/build-caf.sh audio-camera auth release
python3 backport/release/audit.py "$T540_KEYS" ../../../out/target/product/gtactivexlwifi
bash backport/caf/test.sh system36 >work/los-system49/system36/test.log
bash backport/caf/check-vintf.sh system36
```

Die letzte Prüfung liefert für den bekannten Kernel-Konflikt einen Fehler.
Beide VINTF-Protokolle prüfen. Bei weiteren Fehlern abbrechen.

```sh
bash backport/ota/payload.sh 36
bash backport/ota/compile.sh 36
bash backport/ota/sign.sh 36
T540_RELEASE=36 python3 -B backport/ota/verify.py
```

Das ZIP unter work/los-system49/ota36/dist ist für die angepasste
Lineage Recovery 35b/35c des SM-T540 bestimmt. Es enthält SYSTEM,
VENDOR, PRODUCT und das bytegleiche BOOT von system35. Es ersetzt weder
VBMETA noch RECOVERY und löscht keine Nutzerdaten. Beim Umstieg von
Testsignaturen auf diesen Schlüsselsatz USERDATA separat nach Sicherung
neu initialisieren. Recovery 35b hat keinen /data-Eintrag.

## Installationstest 26.12.2026

- lineage-24.0-20261226-UNOFFICIAL-gtactivexlwifi.zip
- SHA-256 `f42f11aaff95d166a64bbbf8f4331dd0a3f2f5793e603387beef54efa5045b84`
- 116 APKs, 37 APEX-Paare und die Zuordnung zum OTA-Zertifikat geprüft.
  Das unveränderte CTS-Shim ist von der APEX-Neusignierung ausgenommen.
- Keine permissiven SELinux-Domänen. VINTF für die HALs kompatibel,
  mit dem tatsächlichen Kernel inkompatibel.
- Hosttest mit Signaturprüfung und Bytevergleich aller vier Partitionen.
  Falsche Zielgröße und beschädigten Datenstrom vor dem Schreiben abgewiesen.
- Zweites SM-T540, USERDATA mit leerem ext4 initialisiert. Heimdall hat
  die Übertragung bestätigt. Die Bestätigung für den Neustart blieb aus.
  Direkt in Recovery 35b gestartet und die ZIP per ADB-Sideload installiert.
  Das Recovery meldete Status 0. Die Lautstärketasten in 35b sind vertauscht.
- Ersteinrichtung erfolgreich. Gerätename SM-T540 und Wegfall der
  Trust-Warnung zu öffentlichen Schlüsseln am Tablet bestätigt.
