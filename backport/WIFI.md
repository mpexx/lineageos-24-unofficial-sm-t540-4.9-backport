# WLAN auf dem SM-T540 mit LineageOS 24 und Kernel 4.9

**Erstes Ziel ist ein stabiles `wlan0`.** In der VM von system12 startet
`wificond`. Im geprüften VENDOR fehlen die WLAN-HALs, die Qualcomm-Dienste,
die Firmware und die WLAN-Freigabe. Der folgende Ablauf ist ein Integrationsplan.
Der strenge Vergleich für system13 bestätigt dieselben Lücken bei
vorhandenen Kerneltreibern und vier geprüften Samsung-Firmwaredateien
im lokalen Original. Die folgenden Referenzangaben beziehen sich auf
system12 und system13. Der Stand von system14 folgt unten.

## 1. Firmware und Funkprozessor

- Die Referenz liegt in `work/los-system49/device_samsung_gts4lv-common` (S5e).
  Nach `init/fstab.qcom:45–46` die T540-Partitionen `apnhlos` und `modem` als
  VFAT **nur lesend** unter `/vendor/firmware_mnt` bzw. `/vendor/firmware-modem`
  einbinden. Die Blockpfade des T540 aus [fstab.qcom](fstab.qcom) verwenden.
  Für die MPSS-Verweise in `hardware/qcom-caf/common/Android.bp` setzt
  S5e `gts4lv.mk:21` den Wert `rfs.mpss_firmware_symlink_target=firmware_modem`.
- Aus dem lokal geprüften T540-CWJ1-VENDOR die Datei `/vendor/firmware/wlanmdsp.mbn`
  und unter `/vendor/firmware/wlan/qca_cld/` die Dateien `bdwlan.bin` (19 152 Byte),
  `regdb.bin` und `WCNSS_qcom_cfg.ini` bereitstellen. Die Prüfsummen stehen in
  [wifi-preflight.py](wifi-preflight.py). Keine MAC-Adressen, EFS- oder
  Persist-Daten übernehmen. Firmware getrennt vom Quellcode halten.
- Im Kernelbaum `work/s5e24` die Suchliste in `drivers/base/firmware_class.c:295`
  mit den drei tatsächlich gemounteten Pfaden abgleichen. Für direkte Anfragen
  fehlen `/vendor/firmware`, `/vendor/firmware_mnt/image` und
  `/vendor/firmware-modem/image`. Der Userspace-Fallback ist ausgeschaltet.
  Ein Eintrag in `ueventd.rc` allein genügt daher nicht.
- S5e `init/init.qcom.rc:505–514,590`, `init/init.target.rc:163–181` und
  `proprietary-files.txt` als Vorlage für QRTR, `irsc_util` mit `sec_config`,
  `pd-mapper`, `pm-service` und `pm-proxy` nutzen. Für `rmt_storage` und
  `tftp_server` zuerst die Zugriffe auf Kalibrierung und RFS prüfen.
  Vor dem Start von `cnss-daemon -n -l` die ARM64-Abhängigkeiten prüfen,
  insbesondere QMI, `libperipheral_client`, `libmdmdetect` und `libcld80211`.

Die sieben CWJ1-Programme liegen als ELF64 vor. Der rekursive Abgleich
der `DT_NEEDED`-Namen mit `system/lib64` und `vendor/lib64` von system13
ergab zwölf zusätzlich benötigte Bibliotheken. Alle zwölf sind im
Samsung-Original vorhanden. Vor der Übernahme die Verfügbarkeit aus dem
Quellbaum, die Symbole und den Android-Linker-Namensraum prüfen.

```
libcld80211.so   libidl.so         libjson.so           libmdmdetect.so
libperipheral_client.so            libqmi_cci.so        libqmi_common_so.so
libqmi_csi.so    libqmi_encdec.so  libqmiservices.so    libqrtr.so
libqsocket.so
```

## 2. Treiber und Android-Dienste

Im system10-Kernel von system12 sind ICNSS und qcacld bereits eingebaut.
`drivers/staging/qcacld-3.0/core/hdd/src/wlan_hdd_main.c:16701,16829` erwartet
nach der Firmwarevorbereitung einmalig `write /sys/kernel/boot_wlan/boot_wlan 1`
in [init.qcom.rc](init.qcom.rc). Kein zusätzliches Samsung-WLAN-Modul laden.
`drivers/soc/qcom/icnss.c:2584` wartet auf die WLFW-Meldung `FW_READY`.
Diese Meldung, den Treiberstart und `/sys/class/net/wlan0` einzeln prüfen.
SELinux-Zugriffe anhand konkreter Ablehnungen auf die benötigten Knoten begrenzen.

Für Android 17 die **AIDL-HAL v4** aus `hardware/interfaces/wifi/aidl/default`
mit `IWifi/default` bauen. S5e `BoardConfigCommon.mk:180–192` und
`gts4lv.mk:285–302` liefern die Einstellungen für `BOARD_WLAN_DEVICE=qcwcn`,
NL80211, `lib_driver_cmd_qcwcn`, `libwifi-hal-qcom`, `android.hardware.wifi-service`,
`wpa_supplicant` und `hostapd` samt Konfiguration. Die CAF-Namespaces
`hardware/qcom-caf/wlan` und `hardware/qcom-caf/wlan/qcwcn` exportieren.
Die VINTF-Fragmente und init-Dienste prüfen und `android.hardware.wifi.xml`
aus `frameworks/native/data/etc` nach `/vendor/etc/permissions` übernehmen.

## 3. Abnahme

Aus dem Geräteverzeichnis `python3 -B backport/wifi-preflight.py system12`
als Ausgangsmessung ausführen. Für den neuen Stand den Stufennamen ersetzen,
`--kernel` auf das zugehörige Kernel-Ausgabeverzeichnis setzen und `--strict`
ergänzen. Der Test vergleicht die Referenzstruktur und benötigt eine
`SHA256SUMS` neben `vendor.img`. Zusätzlich `checkvintf` ausführen.
Auf dem Tablet anschließend Scan, Anmeldung, DHCP, DNS und HTTPS sowie
die Wiederverbindung nach einem Neustart testen. Keine Netznamen oder
Zugangsdaten protokollieren.

## 4. system14 auf dem zweiten Tablet

Der Hardwareversuch baut auf dem [Grafikstand system13](caf/README.md)
auf. Das geprüfte Rückfallverzeichnis `work/los-system49/confirmed-setup-system13`
enthält BOOT, SYSTEM, VENDOR und den auf dem Gerät verbliebenen PRODUCT-Stand.
Der separate GKI-6.18-Bau bleibt erhalten.

### Bau und Kontrolle

Die Eingaben stehen im Grafikbericht. Im Stamm des Gerätebaums ausführen.
Keiner dieser Befehle schreibt auf das Tablet.

```sh
bash backport/build.sh system14
python3 -B backport/pack-recovery.py --system14
bash backport/caf/build-caf.sh wifi
bash backport/caf/test.sh system14
bash backport/caf/check-vintf.sh system14
```

Die letzte Prüfung trennt HAL-Kompatibilität von der vollständigen
Kernelprüfung. Die 4.9-Kernelversion bleibt bei FCM 7 ein offener Punkt.

### Abweichungen zur S5e-Vorlage

- Der Samsung-Treiber ist fest eingebaut. Ein einzelner Startbefehl
  an `boot_wlan` ersetzt das Laden eines Kernelmoduls. Der Kernel
  sucht die Dateien direkt in den drei oben genannten Verzeichnissen.
  Die erste Ramdisk bleibt identisch. Erst die fstab in VENDOR bindet
  die Funkfirmware ein. Beide VFAT-Einträge haben `ro` und `nofail`.
- Die AIDL-HAL nutzt die CAF-Implementierung für QCWCN. Der gemeinsame
  Schnittstellenmodus vermeidet den alten Wechsel per `wlan.fwpath`.
  Die Freigabe als Android-Gerätefunktion betrifft zunächst den
  WLAN-Client. Hotspot und Wi-Fi Direct sind damit nicht getestet.
- [extract.py](wifi/extract.py) prüft das lokale CWJ1-Image und lädt nur
  die 22 Dateien aus [stock.sha256](wifi/stock.sha256) in einen
  temporären Namensraum. Das sind sieben Programme, zehn Bibliotheken,
  vier Firmware- und Konfigurationsdateien sowie `sec_config`.
  `libcld80211` kommt aus CAF, `libjson` aus dem Android-Quellbaum.
  Die ELF-Prüfung bleibt eingeschaltet.
- Drei für den Funkprozessor bestimmte RFS-Verweise zeigen auf eigene
  Verzeichnisse in `/data/vendor`. Diese können den Neustart überdauern.
  Die Originalpartitionen für die Kalibrierung sind nicht als
  Schreibziele freigegeben. Falls `rmt_storage` zwingend einen
  Schreibdeskriptor verlangt, muss die Anfrage lokal isoliert werden.
- Die mit `T540WIFI` markierten Kernelmeldungen trennen den Treiberstart
  von der WLFW-Anmeldung und der Firmwarebereitschaft. Die Auswertung
  in [read-lastboot.py](read-lastboot.py) zeigt feste Ereignisse,
  Dienstzähler und SELinux-Typen. Die ursprüngliche Protokolldatei
  bleibt privat. Ein fehlender Eintrag in einem späten Ausschnitt
  beweist keinen Fehler.

### Lokaler Prüfbefund

Der vollständige Android-Bau einschließlich ELF- und SELinux-Prüfung
bestand. Im entpackten Image stimmen alle 22 CWJ1-Dateien mit den
erwarteten SHA-256-Werten überein. Alle drei ext4-Prüfungen waren
erfolgreich. Die bisherige Grafik- und Akkuprüfung sowie die Tests für
die Zugriffsrechte der Funkdienste waren ebenfalls erfolgreich. Der
strenge WLAN-Test erkennt die Dienstprogramme, die drei AIDL-Einträge,
die Verweise, die Firmware, den Startbefehl und die beiden Nur-Lese-Mounts.
Die VINTF-Prüfung meldet mit dem Framework und den HALs `COMPATIBLE`,
mit dem echten Kernel `INCOMPATIBLE` wegen des fehlenden Eintrags für
4.9 in FCM 7.

Der Vergleich mit `confirmed-setup-system13` umfasste 6 007 Dateien und
Verweise in SYSTEM und 448 in PRODUCT. Nur `build.prop`-Dateien mit
Build-Datum und Versionszähler weichen ab. Für das zweite Gerät sind
daher nur folgende neue Images nötig.

```
3d5e272a8006980c32cee5dac06df0c305ec95bccae64306408cff14c063f0fb  boot.img
a0c2121f996d1fd9136eb2cd6fda951e33115e7fcdce08b6bb19b501b8cb60b4  vendor.img
```

### Test auf dem SM-T540

Heimdall bestätigte den Upload von VENDOR und BOOT. Die Bestätigung
für den Neustart blieb aus. Der Nutzer bestätigte anschließend den
Start von LineageOS. WLAN ließ sich antippen, zeigte keine Netze und
schaltete sich selbst wieder ab. Die Prüfung der gepackten Dateien
allein sagt damit noch nichts über die Laufzeit des Funkprozessors aus.

Der aus TWRP gesicherte Protokollausschnitt umfasst Sekunde 14,4
bis 342,1. Android meldete nach 19,5 Sekunden den abgeschlossenen Start.
Im selben Ausschnitt gab es acht Modemabstürze im Abstand von etwa
41 Sekunden, jeweils gefolgt von `PD_SERVICE_DOWN` und dem Neustart
des Modems. Der Fehlergrund aus dem gemeinsam genutzten Speicher war
nicht verfügbar. Die frühen Dienststarts fehlen im Ausschnitt.
**system14 und system15 nicht für den Dauerbetrieb verwenden.**

## 5. USB-Diagnose für den WLAN-Test

Beim Einschalten des USB-Debuggings unter system13 startete `adbd`.
Am Host erschien kein Gerät. Im verfügbaren Protokollfenster gab es
keine Aktion mit `sys.usb.ffs.ready=1`. Die Android-Startdatei
`init.usb.configfs.rc` setzt ein bereits eingerichtetes Gerät `g1`
voraus. In der bisherigen VENDOR-Konfiguration fehlten die Erzeugung
dieses Geräts und der FunctionFS-Mount. Die Prüfung in
`packages/modules/adb/daemon/main.cpp` sucht beim Start des Dienstes
nach `/dev/usb-ffs/adb/ep0`.

system15 ergänzt [die USB-Einrichtung](wifi/init.usb.rc) in VENDOR.
Die Auswahl der USB-Funktion, das Binden des Controllers und die
Bestätigung des Rechnerschlüssels bleiben bei Android. Das Image
enthält keinen vorab zugelassenen Schlüssel. Als BOOT dient die
bytegleiche Datei aus system14. Für den lokalen Vergleich ausführen

```sh
bash backport/caf/build-caf.sh wifi-usb
bash backport/caf/test.sh system15
bash backport/caf/check-vintf.sh system15
```

Die Offline-Prüfung bestätigte den FunctionFS-Mount, die unveränderte
BOOT-Datei, `ro.adb.secure=1` und das Fehlen einer ADB-Schlüsseldatei
in PRODUCT. system15 wurde wegen der unveränderten automatischen
Modemstarts nicht auf das Tablet geschrieben.

## 6. Begrenzter Funkversuch mit system16

Verglichen mit dem [S5e-Gerätebaum](https://github.com/anton-scholten/android_device_samsung_gts4lv-common/blob/e675b4e83eb351e55f3061e2d154bb196ecd4314/init/init.target.rc#L137-L183)
werden die Dienste für den Speicher, die Firmware, die Prozessverwaltung
und die WLAN-Treiber getrennt gestartet. Die S5e-Konfiguration lädt
`qca_cld3_wlan.ko`. Auf diesem T540 ist qcacld bereits eingebaut.
Der [S5e-Aufruf von cnss-daemon](https://github.com/anton-scholten/android_device_samsung_gts4lv-common/blob/e675b4e83eb351e55f3061e2d154bb196ecd4314/init/init.qcom.rc#L590-L594)
mit `-n -l` bleibt erhalten.

Das CWJ1-Programm `rmt_storage` erwartet für mehrere Kalibrierungsbereiche
einen schreibbaren Dateideskriptor. Der beobachtete Absturzrhythmus
beweist noch nicht, dass die Speicheranfragen die Ursache sind.
Der Versuch ersetzt das Programm durch [t540-rmtfs](wifi/rmt/).
Das zweite Gerät hat vier Bereiche von je 2 MiB. Typ, Gerätekennung
und Größe werden vor dem Lesen geprüft. Änderungen bleiben im RAM.
Weder der Inhalt dieser Bereiche noch WLAN-Zugangsdaten gehören ins Image.

Beim Start bleibt das Modem zunächst aus. Erst ein expliziter Auftrag
der autorisierten ADB-Shell startet den Wächter. Vor dem Start des
Peripheral Managers müssen der Wächter und RMTFS Bereitschaft melden,
PD-Mapper und TFTP müssen laufen. Die Zustandsabfrage von init bestätigt
allein noch keine erfolgreiche Registrierung beim IPC-Router.
Der Wächter kontrolliert den Absturzzähler alle 250 ms. Bei einem Fehler
oder spätestens nach 120 Sekunden beendet init die Dienste. Ein bereits
durch den Kernel ausgelöster Modemneustart kann trotzdem noch stattfinden.
Ein zweiter Auftrag ist bis zum nächsten Android-Start gesperrt.

```sh
bash backport/wifi/rmt/check.sh
bash backport/caf/build-caf.sh wifi-trial
bash backport/caf/test.sh system16
bash backport/caf/check-vintf.sh system16
```

Die Android-Prüfung verbietet der Shell das Setzen von Vendor-Properties.
Der Test benutzt daher die bestehende, nicht persistente Debug-Property
`debug.t540.radio.request`. Die Shell darf weder die RMT-Bereitschaft
noch den Wächterstatus oder die Startsperre ändern. Der Dienst liest die
Gerätedaten lokal und gibt nur feste Statusmeldungen aus.

Die lokalen Tests prüften die fünf QMI-Methoden, beide Adressarten für
den gemeinsamen Speicher und 26 Fehlerfälle mit künstlichen Eingaben.
Auch die Prüfung der gepackten Startdateien, des Abschaltpfads im
Ereignismodell und der tatsächlichen SELinux-Rechte war erfolgreich.
Das frühere Samsung-Programm `rmt_storage` ist in VENDOR nicht enthalten.
Wie bei system14 meldet VINTF kompatible HALs, aber keine volle
Kompatibilität des Kernels mit FCM 7.

Heimdall bestätigte den Upload ausschließlich von VENDOR mit SHA-256
`c81032d4daf0a4d84f45183972bb1f467d155398e90985cf4abd4451d726b9ef`.
Die Quittung für den Neustart blieb aus. Das ist keine Rückleseprüfung.

## 7. system17 und Androids USB-Systemdienst

Auf system16 fehlte die USB-Auswahl auch nach dem Umschalten des
Debuggings. Im späten Protokoll startete `adbd` dreimal, ohne dass init
eine Aktion für `sys.usb.ffs.ready=1` meldete. Die frühe Aufzeichnung
zeigte die Verarbeitung von `t540-usb.rc`, den aktiven Gerätemodus des
Controllers und `sys.usb.config=none`. Der fehlgeschlagene Versuch, einen
noch ungebundenen Controller zu lösen, fand in der Aktion für `none` statt.

Im lokalen Android-17-Quellbaum startet
`frameworks/base/services/java/com/android/server/SystemServer.java`
den USB-Dienst auf dem Tablet nur bei deklariertem USB-Host- oder
Accessory-Feature. Erst `UsbDeviceManager` registriert den USB-Transport
beim ADB-Dienst. Das erklärt, warum der Start von `adbd` allein nicht
genügt. Beide Deklarationen fehlten in system16. system17 übernimmt die
beiden Android-XML-Dateien wie im
[S5e-Gerätebaum](https://github.com/anton-scholten/android_device_samsung_gts4lv-common/blob/e675b4e83eb351e55f3061e2d154bb196ecd4314/gts4lv.mk#L240-L241).
Der separate Qualcomm-Portdienst und die Gadget-HAL werden in diesem
Versuch nicht ergänzt. Die bisherigen Sicherheits- und Funkregeln bleiben
erhalten. OTG, Zubehör und Datenübertragung sind getrennt zu testen.

```sh
bash backport/caf/build-caf.sh wifi-framework
bash backport/caf/test.sh system17
bash backport/caf/check-vintf.sh system17
```

**Gerätetest system17.** Nur VENDOR wurde aktualisiert. Der PC erkannte
das Tablet mit 04e8:6860. Android meldete beide USB-Features, den
registrierten USB-Systemdienst, `sys.usb.state=adb`, `ro.adb.secure=1`
und SELinux Enforcing. Der Nutzer bestätigte die Funktion, die autorisierte
Shell lieferte die Statuswerte. Ein Dateitransfer wurde nicht getestet.
VENDOR-SHA-256 ist
`2ef2afc454ee09e910118b3364358f66f2c6585f70d0fc46fa295da4ebdfe0ac`.

## 8. Absturzwächter unter Android

Auf system17 beendete sich der Wächter mit Status 1, bevor der
Speicherdienst starten konnte. Auf demselben Gerät lag das Modem
unter TWRP bei `subsys5`, unter Android bei `subsys4`. Die Nummer des
Zeichengeräts ist kein verlässlicher Hinweis auf die sysfs-Nummer.
system18 sucht innerhalb von `4080000.qcom,mss` nach genau einem
nummerierten Eintrag mit dem Namen `modem` und hält sein Verzeichnis
für die gesamte Messung offen. Fehlende, mehrdeutige oder unlesbare
Einträge führen zum Abbruch. Die Hosttests decken beide Nummern ab.

```sh
bash backport/caf/build-caf.sh wifi-watch
bash backport/caf/test.sh system18
bash backport/caf/check-vintf.sh system18
```

Auf dem SM-T540 lieferte system18 nach manuellem Start des Wächters
`FW_READY`, Scanergebnisse, eine IPv4-Adresse und eine Standardroute über
`wlan0`. Android markierte die WLAN-Verbindung als `VALIDATED`. Der Nutzer
bestätigte die Verbindung, sah aber keinen Seiteninhalt im Browser.
Nach 120 Sekunden beendete der Test den Funkbetrieb wie vorgesehen.
VENDOR-SHA-256 ist
`534b30289e252ab03fe494f82eb6ee27699cbe9662e6d81a6308f85530cc0a01`.

## 9. Automatischer Start

system19 startet den Wächter einmal beim Booten ohne Zeitlimit. Scheitert
eine Voraussetzung oder beendet sich der Wächter, stoppt die Dienstkette
bis zum nächsten Start. Der interne Status `testing` beschreibt die
Startphase der Funkdienste. Für einen Verbindungsnachweis zusätzlich
Route und Netzwerkvalidierung prüfen. Kalibrierungszugriffe bleiben
schreibgeschützt, Änderungen des Speicherdienstes liegen nur im RAM.

```sh
bash backport/caf/build-caf.sh wifi-auto
bash backport/caf/test.sh system19
bash backport/caf/check-vintf.sh system19
```

Mit autorisiertem ADB funktioniert `adb reboot download`. Der Wechsel
über `adb reboot recovery` scheiterte am fehlenden Eintrag für `/misc`.

Hardwaretest system19 auf dem zweiten SM-T540, nur VENDOR geschrieben.
Nach dem Start waren ADB mit Hostauthentifizierung und SELinux Enforcing
aktiv. Nach 30 und 124 Sekunden hatte das Gerät eine IPv4-Adresse, eine
WLAN-Standardroute und ein validiertes Netzwerk. HTTPS auf example.org
lieferte jeweils Status 200 bei erfolgreicher Zertifikatsprüfung. Der
Browser Jelly zeigte trotzdem eine leere Seite. Einzelne Ablehnungen
für CNSS, TFTP und den Speicherdienst bleiben zu prüfen. Die HAL-Prüfung
besteht, die Kernelanforderungen der FCM erfüllt 4.9.337 weiterhin nicht.
VENDOR-SHA-256 ist
`3f1d1bb6c68ccd2bd841f28e51d27da1fadc727dba6c35c98b4d966f8081d5d5`.
