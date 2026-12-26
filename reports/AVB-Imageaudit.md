# SM-T540 – Prüfung der signierten Entwicklungsimages

Geprüft wurden die vorhandenen lokalen Artefakte zum Gerätebaum 43601a9.
Kein Android-Neubau, kein Flash und kein Auslesen der Gerätepartitionen.

Der Android-Ausgabeordner enthält eine signierte VBMETA mit 65.536 Byte
für SYSTEM, PRODUCT und VENDOR. BoardConfig.mk behandelt die Recovery als
eigenes Produkt. Der Port paketiert den Kernel separat. Der zusätzliche
Build mit verketteter Recovery erzeugt eine VBMETA mit 131.072 Byte für
die Zielpartition. Die drei Dateisysteme stimmen mit dem Android-Build
überein und bleiben auch nach dem Entpacken der Transportkopien bytegleich.

Die SHA256_RSA4096-Signaturen wurden gegen den festgelegten öffentlichen
Entwicklungsschlüssel geprüft. BOOT, RECOVERY und VBMETA sind vor und nach
der Transportaufbereitung identisch. Android 17 libavb und avbtool ermitteln
denselben Digest. BOOT und RECOVERY ergeben jeweils 7.104 Byte für die
gesamte Metadatenkette. Der Test verwendet die Rollback-Speicherplätze 0
und 6 mit dem simulierten Mindestwert 1796083200. Gerätezähler sind unbekannt.

Die beiden Kernel stimmen mit der festgelegten Google-Referenz 6.18 überein.
Die Ramdisks, der Samsung-Basisgerätebaum und das Recovery-Overlay stimmen
mit ihren Referenzen überein. Negativtests mit fremdem Schlüssel, höherem
Mindeststand und veränderten Nutzdaten schlugen erwartungsgemäß fehl.
Die Recovery vertraut dem OTA-Entwicklungszertifikat beider Systemprofile.

## Wiederholung vom Geräteverzeichnis aus

```sh
bash tablet/avb/build-host.sh
python3 -B tablet/avb/audit-images.py
python3 -B tablet/avb/test-host.py
python3 -B tablet/recovery/test-layout.py
python3 -B tablet/recovery/check-storage.py
bash tablet/recovery/check-ota.sh avb-r03-dev
bash tablet/recovery/check-ota.sh avb-r03-gki
```

## Grenzen

Die v1-Header von BOOT und RECOVERY haben keinen Patchmonat. Der
System-Build meldet 2026-12-01. Die Abdeckung dieses Stands durch Kernel
und Firmware ist offen. Die [LineageOS-Charta](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md)
verlangt für vorgebaute Google-Kernel die Einstufung als GKI-Gerät und
den Quellbau aller dafür geeigneten Module. Diese Nachweise sowie die
Installation von System und Add-ons über Lineage Recovery auf Hardware
stehen aus. Der [Hardwaretest](Chained-Recovery.md) endete mit Fehler 5.
