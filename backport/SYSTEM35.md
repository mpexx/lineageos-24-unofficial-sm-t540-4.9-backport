# system35 auf dem SM-T540 (gtactivexlwifi)

Der gemeinsame Android-17-Build erzeugt SYSTEM, PRODUCT und VENDOR mit
dem LineageOS-Profil `lineage_gtactivexlwifi_dev cp2a userdebug`.
BOOT bleibt das mit BOOT.sha256 geprüfte system33-Image mit Linux
4.9.337 und dem SM5705-Treiber. Es gibt keinen neuen Kernel in system35.

## Lokaler Build

Im Geräte-Repository mit vorbereitetem LineageOS-Quellbaum, den lokalen
CWJ1-Extraktionen und den Referenz-Builds aus dem bisherigen Backport
ausführen. Der Build benötigt unter anderem das archivierte BOOT von
system33. Vor einem erneuten Build den bisherigen Ausgabeordner als
Ganzes archivieren. Der Build überschreibt keine Stände mit flash.log.

```sh
bash backport/caf/build-caf.sh audio-camera auth
bash backport/caf/test.sh system35
bash backport/caf/check-vintf.sh system35
```

Die Images und SHA256SUMS liegen unter `work/los-system49/system35/`.
Der letzte Befehl prüft die HALs und separat die Kernelmatrix.
Der 4.9-Kernel erfüllt die aktuelle Matrix nicht. Das Ergebnis ist
getrennt vom HAL-Abgleich zu bewerten.

## Umfang

- Adreno, WebView, USB mit ADB-Autorisierung, WLAN und Bluetooth
- Akkudienst, Tastenlayout, Sensoren und automatische Drehung
- 32-Bit-Audio-HAL, ACDB, Lautsprecherschutz und Mischereinstellungen aus system28i
- Kameraanbieter mit SIGPIPE-Behandlung und Aperture mit kompatibler Vorschau
- Samsung Keymaster und Gatekeeper mit mdfpp, Goodix und QSEE mitsamt
  den Berechtigungen aus system34e einschließlich Vendor Binder

Das ist ein Entwicklungsstand für das zweite Testgerät. Die gemeinsame
Image-Erzeugung ersetzt die nachträglichen VENDOR-Änderungen und das
separate Aperture-Update. Ein Wechsel von Software-KeyMint auf Samsung
Keymaster ist kein getesteter Update-Pfad für bestehende Nutzerdaten.

## Prüfung auf dem Testgerät

Ausgangsstand war SYSTEM und PRODUCT aus system34b mit VENDOR aus
system34e und BOOT aus system33. Heimdall bestätigte den Upload für
SYSTEM, VENDOR und PRODUCT. Die Neustartbestätigung fehlte, Android
meldete sich danach selbstständig per ADB. BOOT, RECOVERY, USERDATA
und VBMETA wurden nicht geflasht.

Die drei Android-Buildzeitstempel entsprachen dem neuen Build. Die über
ADB lesbaren Dateien framework.jar, Aperture.apk, mixer_paths.xml und
precompiled_sepolicy stimmten per SHA-256 mit dem lokalen Build überein.
Das ist eine Stichprobe. Die Shell durfte unter anderem build.prop und
die Kamera-Dienstdatei nicht lesen.

Android meldete acht aktive Kerne, Adreno 615, zwei Kameras, eine
validierte WLAN-Verbindung, Samsung Gatekeeper und Keystore (mdfpp),
einen vorhandenen Fingerabdruck und SELinux Enforcing. Die Offline-Tests
der gepackten Images und die HAL-Prüfung bestanden. Der bekannte
Konflikt mit der Kernelmatrix blieb bestehen.
