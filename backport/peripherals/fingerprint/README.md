# SM-T540 r03 – Goodix unter LineageOS 24

## Abgrenzung

Das Modulprofil prüft Bibliotheken, die Android-Schnittstellen und die Zugriffsregeln
getrennt vom installierten System. Er erzeugt kein flashbares Image.
Die Gerätedateien stammen aus CWJ1. Weder Firmware noch biometrische Daten
gehören ins Repository. Die VM-Tests rufen keine Sensorfunktion auf.

Das Tablet meldet /dev/goodix_fp und /dev/qseecom. Beide haben im
Kamerabuild den generischen Gerätetyp und Modus 0600. Android verwendet
dateibasierte Verschlüsselung und die Softwarevarianten von KeyMint und
Gatekeeper. Die Variante mit der Samsung-Anmeldung erfordert einen
separaten Test der Datenentschlüsselung und des Neustarts.

## Referenzen

- [S5e-Protokoll zur PIN nach Neustart](https://github.com/anton-scholten/lineageos-galaxy-tab-s5e/blob/57e82cf/WORKLOG.md#L1714-L1728)
- [S5e-Abhängigkeiten](https://github.com/anton-scholten/android_device_samsung_gts4lv-common/blob/e675b4e/extract-files.py#L63-L64)
- [S5e-Zugriff auf Gatekeeper-Daten](https://github.com/anton-scholten/android_device_samsung_gts4lv-common/blob/e675b4e/sepolicy/vendor/tee.te#L45-L48)

Am T540 sitzt der Sensor in der Home-Taste. Der Samsung-Adapter unterstützt
dafür den Wert home. Die seitliche Sensorgeometrie und die esfp-Gerätedatei
des S5e sind hier ungeeignet. libbauthserver referenziert /dev/goodix_fp
und benötigt auch die anderen vier als Sensortests bezeichneten Bibliotheken.
Gatekeeper und libkeymaster_helper benötigen sk_delete. Drei Bibliotheken
verwenden wie beim S5e die Lineage-Kompatibilitätsbibliothek libcrypto-v33.
Nur die temporären Kopien werden angepasst.

## Lokale Prüfungen

Vorausgesetzt werden der vorhandene CAF-Build, die lokalen ARM64-Ausgaben
von tablet/keymint, der VM-Kernel unter work/tablet-obj, das T540-Labor
mit QEMU und BusyBox sowie die geprüfte CWJ1-VENDOR-Datei.

```sh
python3 -B backport/peripherals/check-samsung.py --auth-stack
bash backport/caf/build-caf.sh audio-providers auth
bash backport/caf/check-vintf.sh system32d auth
```

Der Modulbau nutzt eine eigene Ausgabeposition t540-audit, damit die
Bibliotheken aus dem älteren GKI-Versuch die Samsung-Originale nicht
überschreiben. Für ein reguläres Image sind die konkurrierenden Module
getrennt auszuwählen und die Bibliotheken im normalen Suchpfad zu installieren.
Die VM baut einen eigenen Suchpfad mit Bionic und den benötigten
Vendor-Bibliotheken auf. Sie hat kein Laufwerk und keine Netzwerkkarte.
Sie prüft die Auflösung von 13 Samsung-Funktionen, HMI und der Keymaster-
Fabrik. Das sagt noch nichts über den Austausch von Hardware-Auth-Tokens aus.

Der Manifesttest ändert nur eine entpackte Arbeitskopie von VENDOR und
eine Kopie der Framework-Matrix. Er ersetzt dort die Softwaredeklarationen
durch die Samsung-Dienste. HAL- und Kernelresultat getrennt auswerten.
Linux 4.9.337 erfüllt die Versionsmatrix weiterhin nicht.

## Vor dem Hardwaretest

- Das Modulprofil aktiviert keine Fingerabdruckregistrierung.
- Den Betrieb der qseecomd-Listener auf der Hardware separat prüfen.
  Die direkte ELF-Abhängigkeitsliste erfasst dlopen nicht vollständig.
- EFS und SEC_EFS sind auf dem zweiten Gerät unterschiedliche Partitionen.
  Im aktuellen Android sind beide nicht gemountet. Vor Änderungen die
  benötigten Pfade und Rechte ermitteln. Kein Schreiben von Testwerten.
- Der Samsung-Adapter kann auch nach fehlgeschlagenem openHal einen
  Dienst registrieren. Die Anzeige in den Einstellungen allein reicht
  daher nicht als Nachweis.
- Erst einen isolierten Start mit getrenntem Datenbestand prüfen. Eine
  Umstellung der Schlüsselverwaltung kann die jetzigen Daten unlesbar
  machen. Das Zurückflashen eines einzelnen Images garantiert keine
  Wiederherstellung.

## Ergebnis der Modulprüfung

Die 15 ARM64-Ziele und die Samsung-Dienste wurden separat gebaut.
Der Test mit --services vergleicht die 13 Bibliotheken byteweise mit
den vorbereiteten Dateien und prüft die fünf ausführbaren Dienste über
linker64 --list. Das Laden der Samsung-Adapter über dlopen und dlsym
bestand auch mit den gebauten Bibliotheken. Es wurden weder Binder-Dienste
registriert noch Hardware oder die realen PIN-Daten des Geräts geöffnet.

Die kompilierte Richtlinie erlaubt dem Fingerabdruckdienst den Zugriff
auf den Sensor. Shell, normale Apps, System-Apps und der Kameradienst
erhielten in der Prüfung keinen direkten Zugriff. Der TEE-Dienst darf
Gatekeeper-Einträge anlegen und schreiben. Der Fingerabdruckdienst
selbst darf sie nicht schreiben. Die Prüfung umfasst keine echten
Authentifizierungsvorgänge und keinen Test mit verschlüsseltem USERDATA.

## Separater RAM-Test fp01 auf dem SM-T540 r03

Der Test verwendet den Kernel von system33 mit geändertem Versionsnamen
und eingebautem Diagnoseprogramm. Der Packer prüft die SHA-256-Summe der
lokalen system33-Sicherung, übernimmt den Gerätebaum und prüft BOOT nach
dem erneuten Entpacken. Das ist unabhängig vom Modulprofil oben.

```sh
bash backport/build.sh fp01
python3 -B backport/peripherals/fingerprint/pack.py
```

Der Test startet ohne Android und ohne Zugriff des Testprogramms auf
Blockgeräte. Am geprüften USB-Port meldete sich 1d6b:0104 als
SAMSUNG_Android. Die ACM-Schnittstelle während der 60 Statusmeldungen
durchgehend lesend offen halten. Anschließend fordert PID 1 den
Download-Modus an. Das Diagnose-BOOT durch das gesicherte system33
ersetzen.

Ergebnis auf dem Tablet: GF_IOC_GET_ORIENT lieferte 0 bei Ausrichtung 0.
QSEECOM_IOCTL_GET_QSEOS_VERSION_REQ lieferte 0 mit Versionswert 0x14.
Im Samsung-Treiber steht type_check = -1 für SENSOR_UNKNOWN.
gf_common.c initialisiert diesen Wert und nimmt im sicheren Modus den
Typ über GF_IOC_SET_SENSOR_TYPE entgegen. Die beiden Treiberschnittstellen
sind erreichbar. Die Tests bestätigen weder die Kommunikation mit dem
Sensorchip noch die Registrierung oder Prüfung eines Fingers.

## Zusätzliche Listener von qseecomd

In einer frischen Arbeitskopie mit aidl/fingerprint/LegacyHAL.cpp aus dem
CAF-Modulbau und ohne vorhandenes t540-auth-Verzeichnis ausführen.

```sh
python3 -B backport/peripherals/fingerprint/stage.py "$stage" --listeners
python3 -B backport/peripherals/fingerprint/link-test.py "$stage" --listeners
```

Der erweiterte VM-Test umfasst 28 ARM64-Dateien und hat neun Einsprungpunkte
in acht Bibliotheken per dlopen und dlsym geprüft. libsecureui benötigt
vendor.display.config@1.0 aus CWJ1 zusätzlich zu Version 2.0 für
libdisplayconfig.qti. Beide wurden im selben Suchpfad geladen.
qseecomd nennt zusätzlich libspl.so. Diese fehlt auch in CWJ1 unter
/vendor/lib64. Ob dieser Pfad auf dem Gerät benötigt wird, ist offen.
Kein Listener wurde gestartet, keine RPMB-Operation ausgeführt.

## Vollständiger Build system34

```sh
bash backport/caf/build-caf.sh audio-camera auth
bash backport/caf/test.sh system34
bash backport/caf/check-vintf.sh system34
```

Der letzte Befehl prüft die tatsächlichen HAL-Deklarationen im Image.
Das Ergebnis zur Kernelmatrix separat auswerten. Für den Bionic-Test
das bei diesem Durchlauf unter system34/source.*/sdm845 archivierte
Verzeichnis als erstes Argument an link-test.py übergeben und --image
verwenden. Der Test prüft auch die Installationsliste von VENDOR.

Der Build nutzt den geprüften system33-Kernel. Nur dieses Profil entfernt
die Softwaredienste aus dem Entwicklungsprodukt und verlegt die drei
konkurrierenden GKI-Module während des Builds in einen separaten Pfad.
Die QSEECom-API im Image muss bytegleich mit CWJ1 sein. Die Display-HIDL
1.0 stammt im Image aus CAF. Das Modulprofil verwendet zum Vergleich
die CWJ1-Version. Der Fingerabdruckdienst erwartet die Home-Taste.
Die T540-Regeln erlauben das Anlegen der Gatekeeper-Dateien durch tee
analog zum S5e. Das Profil bindet weder EFS noch SEC_EFS ein und führt
keine Provisionierung von Schlüsseln in diesen Partitionen aus.

Ein erfolgreicher Start des Dienstes ist kein Enrollment-Test. Auf dem
Gerät das Öffnen des HAL prüfen, dann eine Test-PIN und einen Finger
direkt in Android einrichten. Nach einem Neustart zuerst die PIN und
anschließend nach erneutem Sperren die Fingerentsperrung prüfen.
Keine PIN, Sensoraufzeichnungen, Auth-Tokens oder Benutzerdaten ablegen.

## system34b – Erster Start mit Samsung Keymaster

Beim Hardwaretest von system34 war skeymast geladen. Der Zugriff auf
den vorhandenen FBE-Schlüssel von system33 endete in vold mit Fehler
-33 (INVALID_KEY_BLOB), decryptWithKeystoreKey und enablefilecrypto_failed.
init konnte die Recovery-Anforderung ohne MISC-Eintrag in der fstab
nicht setzen und startete den Bootloader. Ein Keystore-Absturz ist
damit nicht belegt. Der Wechsel der Schlüsselverwaltung ist für eine
Neuinstallation vorgesehen. Keine automatische Formatierung im Image.

Zusätzlich scheiterte die Warteprüfung von vendor_init auf /dev/qseecom
an getattr. tee fehlten das Lesen des hwservicemanager-Status und die
Verzeichnissuche in /dev/block. system34b ergänzt diese Rechte und
trennt wie bei Qualcomm den RPMB-Knoten von den normalen Blockgeräten.
Der SELinux-Test prüft die Trennung am gepackten Image. Für einen
erneuten Build oben system34 durch system34b ersetzen. Die Images
bleiben lokal und getrennt von den Diagnoseprotokollen.

Der vollständige system34b-Build bestand den Bionic-Test mit der
Installationsliste, die ext4-Prüfungen, die Dienst- und SELinux-Prüfungen
sowie die HAL-Matrix. Die Kernelmatrix bleibt inkompatibel. Heimdall
bestätigte SYSTEM, VENDOR, PRODUCT und das leere USERDATA-Abbild mit
13 415 931 vollständigen ext4-Blöcken. Keine Bestätigung für den Neustart,
kein Readback. BOOT blieb bei system33. Nach dem Start erschien kurz der
Android-ADB-Transport mit geschlossener Shell, dann MTP. Daraus allein
folgt kein Nachweis für eine erfolgreiche Fingerabdruckregistrierung.

## system34c und system34d – Registrierung auf dem zweiten SM-T540

system34b bootete in den Assistenten. Vor der ersten Berührung brach
die Registrierung mit QKM_SessionOpen 29 ab. Die Samsung-Bibliothek
suchte keymaster.mdt und keymaster64.mdt. Samsung CWJ1 und
[gts4lv-common](https://github.com/anton-scholten/android_device_samsung_gts4lv-common/blob/e675b4e/vendor.prop)
setzen neben ro.hardware.gatekeeper auch ro.hardware.keystore auf mdfpp.
Diese Eigenschaft war im Entwicklungsprodukt leer. Sie ist jetzt Teil
des Buildprofils. Zusätzlich wurden für Goodix der Netlink-Kanal sowie
für Qualcomm die IQSEECom-Registrierung und der isolierte Zugriff auf
den als ssd bestätigten Knoten eingerichtet. Vor anderen Gerätevarianten
die Zuordnung von mmcblk0p29 prüfen.

Der Hardwaretest nutzte unverändert BOOT system33 und SYSTEM/PRODUCT
system34b. Nur VENDOR wurde jeweils aktualisiert. Der Benutzer konnte
mit system34c einen Finger registrieren. Android meldete einen Eintrag,
eine erfolgreiche Erkennung und null HAL-Abstürze. qseecomd erreichte
die Initialisierung von RPMB und SSD, beendete sich aber wiederholt
beim Abgeben der Root-Rechte. system34d ergänzt setgid/setuid sowie
die von Qualcomm verwendeten Wake-Lock-Rechte. Nach dem Neustart
liefen beide Qualcomm-Dienste als system und die Registrierung blieb
erhalten. SELinux war Enforcing. Eine Ablehnung beim Lesen von
vndbinder durch qseecomd bleibt zu beobachten.

Die Skripte repack-prop.sh und repack-policy.sh sind einmalige
Zwischenschritte für die lokal archivierten Builds. Der vollständige
Build audio-camera auth enthält beide Änderungen im Quelltext.
Für einen neuen Build ein separates Ausgabeverzeichnis wählen, damit
die geprüften Hardwarestände mit flash.log erhalten bleiben.

Abschlusstest system34d bestanden. Nach dem Neustart bestätigte der
Benutzer die PIN-Entsperrung und danach das Entsperren mit dem
registrierten Finger nach erneutem Sperren. Android meldete einen
gespeicherten Finger, eine erfolgreiche Erkennung seit dem Neustart
und null HAL-Abstürze. Die Prozess-IDs beider Qualcomm-Dienste blieben
im Prüfzeitraum gleich. Kein Test der biometrischen Sicherheitsklasse.

## system34e – Vendor Binder

Für die unter system34d beobachtete Leseverweigerung von qseecomd
verwendet die gemeinsame Domäne tee nun wie beim S5e vndbinder_use(tee).
Damit dürfen beide TEE-Dienste den Geräteknoten verwenden und den
vndservicemanager aufrufen sowie Referenzen übertragen. Der Test auth34e
prüft diese Rechte in der gepackten Policy und wiederholt die
Isolationstests für Goodix, RPMB und SSD.

Für den Hardwaretest wurde mit repack-policy.sh system34e nur VENDOR
neu gebaut und geflasht. Die Prüfsummen von vendor_sepolicy.cil und
precompiled_sepolicy auf dem Tablet stimmten mit dem Build überein.
Der Kernel meldete 48028 Regeln, SELinux blieb Enforcing. In den
verfügbaren Audit-Einträgen fehlten Ablehnungen für tee und vndbinder.
Der Kernel meldete verworfene Audit-Einträge. Das Protokoll allein ist
deshalb kein vollständiger Nachweis. Die PIN- und Fingerentsperrung
funktionierten nach dem Neustart, mit einer erfolgreichen Erkennung
und null HAL-Abstürzen. Die HAL-Kompatibilitätsprüfung bestand, der
bekannte Kernel-Matrix-Konflikt mit Linux 4.9 blieb bestehen.
