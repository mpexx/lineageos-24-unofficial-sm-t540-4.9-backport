# SM-T540 und Galaxy Tab S5e im Vergleich

Stand 23. Dezember 2026. **Entwicklungsstand ohne Flashfreigabe.** Das
SM-T540 meldet sich im passiven GKI-Diagnosesystem. Die USB-Statusabfrage
war erfolgreich. Beim Vergleich wurde keine Partition des Tablets beschrieben.

## Geprüfte Dateien

Die Referenz ist das [geprüfte offizielle Wi-Fi-Nightly](SHA256SUMS-s5e-reference)
`lineage-22.2-20261223-nightly-gts4lvwifi-signed.zip` für SM-T720 und
SM-T720N. Der [Geräteeintrag](https://github.com/LineageOS/lineage_wiki/blob/main/_data/devices/gts4lvwifi.yml)
nennt Kernel 4.9. Das SM-T540 verwendet den unveränderten Google-GKI 6.18
mit separat gebauten Treibern. Die Partitionsgrößen stammen aus der T540-PIT.

| Merkmal | Offizielles Tab S5e Wi-Fi | SM-T540 r03 im Labor |
|---|---|---|
| Android | 15, LineageOS 22.2 | 17, LineageOS 24.0 |
| VBMETA als Datei | 4.096 Byte | 131.072 Byte, einschließlich Partitionsfüllung |
| Tatsächliche VBMETA-Länge | 3.840 Byte | 3.840 Byte |
| Plattform- und Vendor-Patchstand laut VBMETA | Dezember 2026 und November 2022 | Dezember 2026 und Oktober 2023 |
| Hash-Deskriptoren | BOOT und DTBO | BOOT |
| Hashbaum-Deskriptoren | SYSTEM und VENDOR | SYSTEM, VENDOR und separates PRODUCT |
| Signaturverfahren für VBMETA und Recovery | SHA256_RSA4096 | SHA256_RSA4096, anderer öffentlicher Schlüssel |
| Versionszähler der Haupt-VBMETA | 1796083200 | 1796083200 |
| Versionszähler der Recovery | 1 | 1796083200 im Labor |
| Recovery als Datei | 67.108.864 Byte | 72.744.960 Byte |
| Recovery-Header und Seitengröße | v1, 4.096 Byte | v1, 4.096 Byte |
| Patchmonat im Recovery-Header | Dezember 2026 | Feld leer, Prüfung der Gerätefirmware und des Kernels offen |
| Gerätebaum-Overlay in der Recovery | 1.305.887 Byte | 857.901 Byte aus der SM-T540-Recovery CWJ1 |
| Recovery-Ramdisk | 14.033.060 Byte | 14.843.076 Byte, ohne VM-Treiber |
| Recovery-Variante | userdebug | user, separates Testziel |
| Verschiedene öffentliche OTA-Schlüssel in der Recovery | 1 | 2, einschließlich eines öffentlichen Testschlüssels |

Die 3.840 Byte ergeben sich in beiden Fällen aus 256 Byte Header, 576 Byte
Authentifizierungsdaten und 3.008 Byte Zusatzdaten. Die Referenz verwendet
avbtool 1.3.0, der Port 1.4.0. Beide Images setzen mindestens libavb 1.0
voraus. In beiden Gerätedatensätzen verwenden VBMETA und Recovery innerhalb
eines Geräts denselben öffentlichen AVB-Schlüssel. Die [Board-Konfiguration
des Tab S5e](https://github.com/LineageOS/android_device_samsung_gts4lv-common/blob/lineage-22.2/BoardConfigCommon.mk)
bestätigt das Recovery-Signaturverfahren.

Der [lokale Vergleich](../tablet/recovery/compare.py) prüft den SHA-256-Wert
des archivierten ZIP, die CMS-Signatur gegen den öffentlichen
[LineageOS-OTA-Schlüssel](https://github.com/LineageOS/update_verifier)
und die Bytegleichheit beider separat bezogenen S5e-Dateien mit dem
signierten Paket. libavb prüft die eigenständige S5e-VBMETA gegen den
erwarteten öffentlichen Referenzschlüssel. Der Vergleich prüft zusätzlich
die Recovery-Signaturen und beide lokalen Android-Profile. Die von der
S5e-VBMETA beschriebenen Dateisysteme werden dabei nicht neu berechnet.
Der S5e-Build hat eine andere AVB-Prüfkonfiguration.
Seine Paketunterschrift belegt die Herkunft des Downloads. Aus ihr lässt
sich keine Freigabe des SM-T540-Bootloaders ableiten. Die Dateigröße
allein erklärt die Schlüsselablehnung ebenfalls nicht. Die Versionszähler
der Recovery lassen sich nur zusammen mit den jeweiligen geräteeigenen
Mindestständen bewerten. Der Wert des S5e wurde nicht übernommen.

## Änderungen und Prüfumfang

Die erste T540-Test-Recovery hatte die richtigen Partitionsmaße, aber
keinen r03-Einstieg und kein eigenes Overlay. Das neue Laborabbild enthält
die separate Ramdisk, den r03-Einstieg und das geräteeigene Overlay. Das
folgt der [AOSP-Empfehlung für ein eigenes Recovery-Overlay](https://source.android.com/docs/core/architecture/bootloader/recovery-images).
Die Header-Version 1 folgt dem ursprünglich mit Android 9 ausgelieferten
Gerät. Die Eignung des gesamten Aufbaus für Android 17 bleibt zu prüfen.
Die normale T540-VBMETA enthält weiterhin keinen Deskriptor für die
Samsung-DTBO-Partition. Das integrierte Overlay der Recovery ist Bestandteil
der signierten Recovery. Ob die Firmware den gesamten normalen Gerätebaum
authentifiziert, bleibt ungeklärt.

Androids [libavb](https://android.googlesource.com/platform/external/avb/+/master/README.md#booting-into-recovery)
prüft im Hostmodell das separate Recovery-Image mit einem fest hinterlegten
öffentlichen Laborschlüssel. Das Modell ordnet den Recovery-Zähler dem
von CWJ1 verwendeten Speicherplatz 6 zu. Als Laboruntergrenze dient der
Zeitstempel der Android-Plattform vom 1. Dezember 2026. Das Layout-Skript
ermittelt den Zähler aus der Recovery-Ramdisk. Es akzeptiert mehrfach
enthaltene gleichlautende Eigenschaften und weist widersprüchliche Werte
zurück. Die separate Recovery-Konfiguration des Gerätebaums verwendet jetzt
ebenfalls den Plattform-Zeitstempel. Der Test liest und schreibt keinen
Zähler am Gerät. Ein falscher Schlüssel, ein zu alter
Versionsstand und Einzeländerungen an Kernel, Ramdisk oder Overlay müssen
jeweils abgewiesen werden.

Der r03-Einstieg prüft Größe, Ausrichtung, freien RAM und Überschneidungen
der externen Ramdisk vor der Übergabe. Die Samsung-Ladeadressen im
v1-Header belegen keine tatsächliche Speicherplatzierung nach dem Entpacken.
Für die Hardware stehen diese Adressen, der übergebene AVB-Datensatz und
der Start des Panels noch zur Prüfung aus. Die VM verwendet eine eigene
Hardwarebeschreibung, einen eigens dafür kompilierten Einstieg und weitere
signierte Module. Sie führt keine Samsung-Firmware aus.

## Abgleich mit den LineageOS-Anforderungen

| Anforderung | Nachweis oder offener Punkt |
|---|---|
| [Build](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#build-type) und [Kernel](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#kernel) | Beide Android-Produkte sind userdebug. Für dieses ursprünglich mit einem älteren Kernel ausgelieferte Tablet ist die Einordnung als GKI-Gerät ungeklärt. Nur für GKI-Geräte erlaubt die Charta ein vorgebautes Google-GKI. Alle aus Quellcode baubaren Module müssen dafür selbst gebaut werden. |
| [SELinux](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#selinux-status) | Enforcing bleibt aktiv. Das separate Recovery-Testziel ist user, da der lokale LineageOS-Zweig für userdebug die Recovery-Domäne auf permissive stellt. Die SELinux-Regeln wurden für die Grafikdiagnose nicht erweitert. |
| [Verity](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#verity) | SYSTEM ist im userdebug-Start ohne Laufzeit-dm-verity eingebunden. VENDOR und PRODUCT haben aktive SHA-256-Prüfbäume. Das erfüllt im getesteten Profil die SYSTEM-Pflicht und die VENDOR-Empfehlung. |
| [Verschlüsselung und Ausnahmen](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#exceptions) | Software-KeyMint ist ein Entwicklungsprofil. Die Samsung-Ausnahme setzt voraus, dass Knox oder TEE Hardwareverschlüsselung tatsächlich verhindern. Das ist für das SM-T540 ungeklärt. |
| [Recovery und Add-ons](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#lineageos-recovery) | Ein bedienbares Menü in der VM genügt für den Installationsnachweis auf dem Tablet nicht. Geräteinstallation und Add-ons sind offen. |
| [Updater](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#updater) | Kein verifiziertes Update aus einer vorherigen Installation. CACHE dient im Entwicklungsprofil als /metadata und wird von TWRP als /cache behandelt. Ein Cache-Wipe würde Metadaten löschen. |
| [Bluetooth](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#bluetooth) | Dem Entwicklungsprofil fehlt die HCI-HAL. Die Korrektur der Feature-Angabe verhindert eine falsche Zusage an Android. Für die Freigabe ist funktionierendes Bluetooth erforderlich. |

## Recovery in QEMU

Das [separat signierte VM-Image](SHA256SUMS-recovery-layout) startete
mit 45 Tablet-Modulen, vier Virtio-Modulen und dem aus dem passenden
Kernelquellstand gebauten USB-Loopback-Treiber. Die VM erkannte das
emulierte USB-Gerät. Die Menüfolge „Apply update“ und „Apply from ADB“
öffnete [ADB Sideload](lineage-recovery-sideload-vm.png). Ohne den
virtuellen USB-Controller war der FunctionFS-Mount zuvor fehlgeschlagen.
Ein erster Durchlauf unter hoher Build-Last erfasste den Bildschirm zu
früh. Der Test wartet jetzt auf den Abschluss der Recovery-Initialisierung.
Eine Paketübertragung oder Installation fand nicht statt. In beiden
Android-Images ist die Updater-App vorhanden. Das Systemzertifikat beider
Builds ist jeweils in der Recovery enthalten und gehört zum Testschlüssel.
Er ist für eine Veröffentlichung ungeeignet. Die Recovery protokolliert
noch SELinux-Ablehnungen bei pstore und einzelnen sysfs-Verzeichnissen.
Der Layout-Test verwendet die zuvor gebaute Recovery-Ramdisk mit 45
Tablet-Modulen. Für die virtuelle Variante kommen fünf Module hinzu.
Die Abfrage der Android-Buildvariablen mit Soong bestätigte für das
Recovery-Produkt Größe, Signaturverfahren, Zähler und Speicherplatz 6.
Die neue Signatur entstand beim separaten Verpacken der Recovery.
Die Ramdisk wurde nach der Änderung der BoardConfig nicht neu kompiliert.

## Android-Start mit Software-KeyMint

Der [frühere VM-Test](AVB.md) meldete Zygote-Neustarts. Ein eigener
signierter Diagnosebuild mit gefiltertem Logcat auf der virtuellen UART
zeigte einen SIGSEGV in `system_server`. Der erste Stackframe lag in
`swiftshader_jit`, gefolgt von `vulkan.pastel.so`. Kurz davor verweigerte
SELinux ausführbaren Speicher im RenderThread. Zygote endete daraufhin
mit SIGKILL. Unabhängig davon waren acht Bluetooth-Abbrüche beim Abruf der
fehlenden HCI-HAL sichtbar. Die ursprüngliche Auswertung des Diagnose-
Skripts wurde durch eine gleichzeitige Skriptänderung unterbrochen. Die
nachträgliche Auswertung des gesicherten Logs hat den Neustart bestätigt.

Im Entwicklungsprofil setzt `ro.config.avoid_gfx_accel=true` den
Android-Standardpfad für reduzierte Grafikbeschleunigung im Systemprozess.
Die Feature-Liste meldet Bluetooth im Entwicklungsprofil als nicht
verfügbar. Das Hardwareprofil bleibt davon unberührt. Die fertigen
Dateisysteme enthalten die beiden Änderungen, en-US und keinen zusätzlichen
Logcat-Dienst. Das VINTF-Ergebnis für den unveränderten Google-GKI war
`COMPATIBLE`. Die neue [r03-Fassung](SHA256SUMS-gui-r03-dev) und die
[QEMU-Fassung](SHA256SUMS-gui-vm) haben bytegleiche SYSTEM-, VENDOR- und
PRODUCT-Images. Die Boot-Images und die zugehörigen Haupt-VBMETAs sind
verschieden.

Der erste Kaltstart mit den korrigierten Images meldete nach 164,09
Sekunden `sys.boot_completed=1`. Der Testprozess auf dem Host endete
vor der Eingabe. Zwei weitere Kaltstarts erreichten die Begrüßung und
bestanden die Start- und Speicherprüfungen. Mit der emulierten USB-Maus
blieb der Assistent auf derselben Seite. Die kleinen Bildänderungen im
animierten Logo erfüllten die Prüfung nicht.

Mit der virtuellen USB-Tastatur gelang der Wechsel von der
[Begrüßung](gui-welcome.png) zur [Sprachauswahl](gui-language.png).
Der erste Tastaturlauf meldete den Android-Start nach 202,51 Sekunden.
Der automatische Wiederholungstest auf einer frischen virtuellen Platte
meldete ihn nach 162,52 Sekunden. Das erste Bildschirmupdate kam nach
23,14 Sekunden. Die verlinkten Aufnahmen stammen aus diesem zweiten Lauf.
Er lud 49 Module
und bestätigte AVB-Übergabe, aktive Prüfbäume, Dateiverschlüsselung,
Initialisierung von Benutzer 0 und den Start von keystore2. Im
Beobachtungszeitraum traten weder ein Zygote-Neustart noch ein Absturz
des Systemprozesses auf. SELinux blieb im Modus Enforcing. Ablehnungen
unter anderem beim Zugriff auf Suspend-Statistiken und beim Lesen der
Seriennummer durch die Software-KeyMint-HAL bleiben offen.

Der [Eingabetest](../tablet/dev/check-ui.py) prüft den Fokus der
Start-Schaltfläche und den Aufbau der Sprachauswahl im dunklen en-US-Layout
bei 1.200 × 1.920 Pixeln. Eine Markierung der Bedienungshilfen und ein
weiterhin sichtbarer Begrüßungsbildschirm scheiterten in den Negativtests.
Der automatische Test zählte nach der Eingabe 145.434 geänderte Bildpunkte
und erkannte das Listenlayout. Die Sichtprüfung bestätigte die Sprachliste.
Die Einrichtung wurde nicht abgeschlossen. Aussagen über Touch, Akku,
Funk oder den Betrieb des Displays auf dem Tablet erfordern Hardwaretests.

## Entscheidung für das Tablet

Die [frühere Linux-Installation](Development.md#physical-device) übernahm
die vorhandene VBMETA. Sie enthält keine Beschreibungen der heutigen
Android-Partitionen. Der erfolgreiche Linux-Start belegt daher keine
Authentifizierung des jetzigen Android-Systems. Die RAM-Diagnose erhielt
keinen vollständigen AVB-Datensatz für den Android-Start.

Der einzige beobachtete Fehler 5 betraf eine separate signierte
Diagnose-VBMETA. Dieselbe Schlüsselidentität wird für die lokalen
Android-Images verwendet. Weder der neue Satz noch die Recovery wurden auf
dem Tablet ausprobiert. Eine von Samsung unterstützte Registrierung des
eigenen AVB-Schlüssels für SM-T540 mit CWJ1 konnte nicht belegt werden.
[Android](https://source.android.com/docs/security/features/verifiedboot/device-state)
beschreibt die zusätzliche Vertrauenswurzel als optionale Funktion.
[Samsung](https://docs.samsungknox.com/admin/fundamentals/whitepaper/samsung-knox-mobile-security/system-security/trusted-boot/)
beschreibt die Vertrauenskette allgemein. Die verfügbaren Quellen liefern
keinen modellbezogenen Freigabenachweis. Die [Software Customization
Services](https://www.samsungknox.com/en/software-customization-services)
sind ein Ansprechpartner für die Klärung, eine Freigabe externer ROMs für
dieses Modell ist dort nicht dokumentiert. TWRP und das passive
Diagnose-BOOT bleiben als bisherige Rückkehrmöglichkeiten erhalten.
