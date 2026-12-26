# SM-T540 r03 – Hardware nach system20

Die Tests auf dem zweiten SM-T540 verwenden SYSTEM aus system20. TWRP,
VBMETA und die Partitionen für Werkskalibrierungen bleiben unverändert.
Nur für den Entwicklungszweig mit Samsung 4.9.337. Die Android-
Kernelanforderungen der FCM werden weiterhin nicht erfüllt.

## Vergleich mit dem S5e

Referenz ist [LineageOS 24 für das Tab S5e](https://github.com/anton-scholten/lineageos-galaxy-tab-s5e/tree/57e82cf)
mit gts4lv-common e675b4e und Kernel 4d88c14d4. Der Gerätebaum des T540
und das Samsung-CWJ1-VENDOR bestimmen die Hardwareauswahl. Keine
proprietären Bibliotheken oder Gerätekalibrierungen einchecken.

- **system21 VENDOR:** gpio_keys.kl mit Samsung-Codes 115/158/172/254
  und 252 für Einstellungen. Power und Leiser bleiben beim qpnp_pon.
  Android hat die Datei geladen. Der Nutzer bestätigte die Tasten.
  Die ADSP-Anforderung ist einmalig und nur nach abgeschlossenem Boot
  mit `adb shell setprop debug.t540.adsp.request once` möglich.
- **system22 BOOT:** Goodix statt Egis. Die Anforderung der Stromversorgung
  schlug fehl. Der ADSP scheiterte beim zweiten Probe am belegten IRQ.
- **system23 BOOT:** PCAL6524 wie im T540-Kernel aktivieren. Vor der
  IRQ-Anforderung und dem Goodix-Setup auf den GPIO-Anbieter warten.
  Der ADSP meldete einen bereiten Takt und QMI. Goodix meldete
  `gfspi_probe probe finished`, `/dev/goodix_fp` und TrustZone aktiv.
- **system25 BOOT:** T540-Audioprofil im Qualcomm-Techpack statt des
  generischen SDM710-Profils. Zwei CS35L41 statt vier. Nach dem ADSP-Start
  auf system21 erschienen card0, card1, controlC0, controlC1 und pcmC0D0p.
  Einige DAPM-Routen für MultiMedia30–33 und Loopback sind nicht verbunden.
- **system24 VENDOR:** für system25 gebaut. Startet ADSP wie das S5e
  bei early-boot. Das Samsung-MultiHAL nutzt sensors.ssc.so und die
  T540-Konfiguration ICM4x6xx. Kein Zugriff auf die PERSIST-Partition.
  Stock-Dateien nur aus dem geprüften lokalen CWJ1-Image extrahieren.

## Lokaler Build

Zusätzlich zu den Voraussetzungen im CAF-Verzeichnis im Gerätebaum:

```sh
git clone --branch lineage-24.0 https://github.com/LineageOS/android_hardware_samsung.git work/los-system49/hardware_samsung
python3 -B backport/peripherals/check-stock.py
bash backport/build.sh system25
python3 -B backport/pack-recovery.py --system25
bash backport/caf/build-caf.sh sensors
bash backport/caf/test.sh system24
bash backport/caf/check-vintf.sh system24
```

Der Sensor-Build liest nur Dateien des Commits
2a94607df4a57460302c54d4310843389430d4b2. Die letzte Prüfung trennt
VINTF/HAL und Kernel (bekannte FCM-Abweichung). Das VENDOR-Image enthält
Samsung-Bibliotheken und ist kein öffentliches Release.

## Grenzen

Die Samsung-Audio-Bibliothek audio.primary.sdm710.so ist ELF32. Das S5e
verwendet audio@6.0 in 32 Bit. Unser 64-Bit-Entwicklungsprodukt benutzt
noch die virtuelle Audiokonfiguration. Vor einem Hörtest müssen die
T540-Routen, Schutzfirmware und Kalibrierung geprüft sein.

Die 13 von der Samsung-AIDL-Brücke benötigten Symbole sind in der
T540-libbauthserver.so vorhanden. Das belegt keine biometrische Anmeldung.
Für diese sind Samsung Gatekeeper, Keymaster und QSEE getrennt zu testen.
Das Entwicklungsprodukt verwendet derzeit Software-Gatekeeper und
Software-KeyMint. Ein ungeprüfter Wechsel kann die Anmeldung aussperren.

## Messungen mit system25 und system24

Bei automatischem ADSP-Start sind 112 Einträge unter /dev/snd sichtbar.
Android meldet nur arm64-v8a und hat ausschließlich den 64-Bit-Linker.
Der S5e-Gerätebaum verwendet android.hardware.audio@6.0-impl.gts4lv:32,
libcirrusspkrprot und den Samsung-Blob als audio.primary.qcom.so.
Für den Nachbau zuerst ein getrenntes Multilib-Produkt mit ARM als
zweiter Architektur prüfen. Vor einem Wechsel der Audio-Policy alle
Abhängigkeiten des Samsung-HAL auflösen, insbesondere libsecaudioinfo,
libaudio_soundtrigger, libsamsungVoipResampler, librecordalive,
libaudio_log_utils und vendor.qti.hardware.audiohalext@1.0.

check-stock.py prüft zusätzlich die drei CS35L41-Schutzdateien und die
CWJ1-Mixerpfade. Der geschützte Deep-Buffer-Pfad schaltet MultiMedia1
auf SEC_TDM_RX_0. Links und rechts nutzen den DSP mit ASPRX1 auf RX2.
Der Test setzt keine Pegel und lädt keine gerätespezifischen Werte.
Eine Tonwiedergabe ist noch nicht nachgewiesen.

Der Sensor-HAL meldete devInitCheck 0, aber keine Sensoren. Die SSC-Registry
war auch nach 22 Sekunden nicht erreichbar. Für system26 mit dem auf
sensorspd beschränkten FastRPC-Dienst und dem bisherigen system25-BOOT:

```sh
bash backport/caf/build-caf.sh sensors-rpc
bash backport/caf/test.sh system26
bash backport/caf/check-vintf.sh system26
```

Der Hardwaretest mit system26 auf VENDOR und system25 auf BOOT erreichte
sys.boot_completed=1. Heimdall bestätigte den Upload, die Bestätigung
des Neustarts fehlte. ADB kam mit dem neuen FastRPC-Dienst zurück.
Die Registrierung dauerte 0,54 s. Android zählte 21 Hardware-Sensoren
einschließlich ICM4x6xx. Automatische Drehung war im bestehenden
Nutzerprofil ausgeschaltet und wurde für den Test eingeschaltet.
Die HAL-Prüfung bestand, der vollständige FCM-Test mit 4.9 weiterhin nicht.

Android wechselte bei USB rechts von ROTATION_0 auf ROTATION_90.
Der Nutzer bestätigte die Ausrichtung und die Touchposition in den Einstellungen.

## Samsung-Kamera und Goodix im Bluetooth-Entwicklungsstand

`python3 -B backport/peripherals/check-samsung.py` prüft lokal das komplette
CWJ1-Image, die 32-Bit-Kameradateien und die 64-Bit-ABI von libbauthserver.
Das T540 hat S5K3L6 und S5K4HA. Die S5e-Konfiguration S5K3M5 passt hinten
nicht. Die Samsung-Kamera benötigt needs_sec_reserved_field. Für
libsensorndkbridge wird die Framework-Variante verwendet.
`bash backport/caf/build-caf.sh audio-providers` ist ein isolierter
Modulbuild. Er registriert keinen Fingerabdruckdienst auf dem Tablet.

Auf dem Tablet sind /dev/media0, /dev/media1, /dev/v4l-subdev0 sowie
/dev/goodix_fp und /dev/qseecom bislang nur für Root zugänglich.
Für den Kamera-Gerätetest sind die HAL-Zuordnung, die Kameragruppe und
die Prüfung der von Android erkannten IDs erforderlich. Keine privaten
Aufnahmen oder Kalibrierungsdaten in das Repository übernehmen.

Für Fingerabdruck sind alle 13 vom Samsung-Adapter aufgerufenen Symbole
vorhanden. Die Entwicklungsvariante nutzt softwarebasiertes Gatekeeper
und KeyMint. Vor Freigabe der Registrierung sind die sichere Anbindung
an QSEE, das Zusammenspiel der Authentifizierungstoken und die bestehende
Gerätesperre zu prüfen. Sensorerkennung allein reicht dafür nicht.

Der lokale Fingerabdruckdienst wurde als AArch64-Binärdatei gelinkt.
Beim Kamera-Build fehlten ALooper_forCamera, ALooper_pollOnce_camera
und ALooper_release_forCamera. Das S5e-Modul shims/libsensorndkbridge
wird für libsensorlistener und libvdis_core verwendet.
libmmcamera_faceproc benötigt drei LIBC_PRIVATE-Symbole, die der
öffentliche Linkerstub nicht enthält. Der Imagetest prüft diese direkt
gegen die gepackte ARM32-libc.

### Kameratest auf dem zweiten SM-T540

```sh
bash backport/caf/build-caf.sh audio-camera
bash backport/caf/test.sh system32c
bash backport/caf/check-vintf.sh system32c
```

system32 erkannte ICameraProvider/internal/0 mit den IDs 0 und 1.
Aperture öffnete die Kamera, der Anbieter brach jedoch beim Zuweisen
der Vorschaupuffer mit „gralloc-mapper is missing“ ab. Der 32-Bit-Mapper
war im Dateisystem vorhanden. Das Manifest nannte nur 64 Bit und die
32-Bit-Bibliotheken hatten das allgemeine vendor_file-Label.

system32b verwendet für den Grafikmapper wie gts4lv-common 32+64.
Die Kamera-spezifischen Dateikontexte ergänzen die 32-Bit-Varianten.
Für den schnellen VENDOR-Test aus dem system32-Build dient
`bash backport/peripherals/camera/repack.sh`. Auf SYSTEM bleibt system31c,
auf BOOT system30. Nach dem Start waren die beiden Kamera-IDs sichtbar
und der Bluetooth-Manager meldete ON ohne Abstürze.

system32b allein reichte noch nicht aus. Der hwservicemanager verweigerte
hal_camera_default die Suche nach IMapper. system32c ergänzt die Standardrolle
`hal_client_domain(hal_camera_default, hal_graphics_allocator)`. Der
Schnelltest reproduziert die Basisrichtlinie binär und kompiliert sie mit
den zusätzlichen Attributen und memfd-Regeln des Plattformmakros neu.

Damit zeigte Kamera 1 erstmals ein bewegtes Bild. Bei Kamera 0 schlug
cam_flash_prepare mit EINVAL fehl, selbst bei deaktiviertem Blitz.

### system33

BOOT verwendet zusätzlich CONFIG_LEDS_SM5705 und den geprüften Treiber
aus dem Samsung-T540-Kernel. SYSTEM bleibt auf system31c, VENDOR auf
system32c. Beide Vorschauen lieferten auf dem Tablet bewegte Bilder.
Kamera 0 lieferte 219 Vorschaupuffer bei 1280 × 960. Die Anzeige war
auf beiden Seiten um 90 Grad gedreht. Beim Schließen meldete
Camera3-OutputStream den Fehler -19 beim Einreihen weiterer Bilder
in die geschlossene SurfaceView. Aufnahme und Blitz wurden nicht getestet.

Mit `bash backport/caf/build-caf.sh audio-camera aperture` lässt sich
Aperture einzeln mit der CameraX-Option compatible bauen. Die Änderung
betrifft die Vorschau. Die Sensorausrichtung im Kernel bleibt unverändert.

### Fingerabdruck

Wie beim S5e sind zusätzlich der MDFPP-Gatekeeper, der Samsung-Keymaster
4.0 und QSEECom zu prüfen. Die T540-Bibliotheken gatekeeper.mdfpp.so
und libbauthtzcommon.so verwenden beide libQSEEComAPI.so.
Das Ersetzen der Software-Dienste könnte bestehende Schlüssel und
Anmeldedaten unbrauchbar machen. Den Wechsel getrennt vom Kamera-Build
und mit einem Wiederherstellungsplan testen.

Die lokale Prüfung `python3 -B backport/peripherals/check-samsung.py --auth-stack`
vergleicht die vendor-Dateien für ARM64 aus den S5e-Abschnitten mit
der T540-Firmware CWJ1. Sie prüft ELF-Klasse und externe Abhängigkeiten
ohne Dienste zu installieren oder den Anmeldepfad zu ändern.

### Aperture und VENDOR system32d

Das signierte APK-Update mit CameraX im Modus compatible korrigierte
Drehung und Seitenverhältnis beider Kameras auch beim Wechsel zwischen
Hoch- und Querformat. Der separat beobachtete Sitzungsfehler blieb.
Beim Wechsel von Kamera 1 zurück zu 0 beendete SIGPIPE den Anbieter
während einer laufenden Anfrage. init startete den Dienst erneut.
Das unterscheidet sich von einzelnen -19-Meldungen an eine bereits
abgebaute SurfaceView.

Der Test mit provider.patch setzt nur im Samsung-Kameradienst SIGPIPE
auf SIG_IGN, damit ein abgebrochener Schreibvorgang EPIPE zurückgeben
kann. Vor dem Test den bisherigen system32-Build mit unveränderten
Image-Dateien in out bereithalten. system33 muss separat gebaut sein.

```sh
bash backport/caf/build-caf.sh audio-camera aperture
bash backport/peripherals/camera/repack.sh
bash backport/caf/test.sh system32d
bash backport/caf/check-vintf.sh system32d
```

Der Schnelltest ersetzt ausschließlich VENDOR auf dem Gerät. Die
Aperture-Änderung ist separat als App-Update erforderlich. Die für den
Offline-Vergleich verwendeten SYSTEM- und PRODUCT-Images sind keine
neue vollständige ROM-Version.

Hardwaretest mit system33 (BOOT), system32d (VENDOR) und der aktualisierten
Aperture-App bestanden. Rückkamera, Frontkamera, Rückkamera, Schließen
und erneutes Öffnen liefen ohne sichtbaren Fehler. Die Prozess-ID des
Anbieters blieb gleich. Kein SIGPIPE und kein ERROR_CAMERA_DEVICE.
Zwei CamX-Zeitüberschreitungen beim Wechsel bleiben zu beobachten.
Die HAL-Prüfung bestand, die vollständige Android-17-Kernelmatrix
akzeptiert Linux 4.9.337 weiterhin nicht.
