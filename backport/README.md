# SM-T540 r03 – separater LineageOS-24-Kernelversuch

Ziel ist ein Android-17-Start mit dem Samsung-Kernel und den Android-Backports
des [Tab-S5e-Projekts](https://github.com/anton-scholten/lineageos-galaxy-tab-s5e).
Der GKI-6.18-Bau bleibt separat. Für diesen Versuch wurden keine Änderungen
an den bisherigen GKI-Skripten vorgenommen.

## Aktueller Hardwarestand

Auf dem zweiten SM-T540 startet LineageOS 24 bis zur Einrichtung.
Mit **system12** sind Hochformat mit USB unten, ein passender
Berührungspunkt auf „Start“ und ein sichtbarer Akkufüllstand bestätigt.
Der lokale Satz aus SYSTEM und PRODUCT von system01, BOOT von system10
und VENDOR von system12 ist unter
`work/los-system49/confirmed-touch-system12/` gesichert.

Privater Entwicklungsstand mit öffentlichen Testschlüsseln und
Testdiensten für KeyMint und Gatekeeper. Keine persönlichen Daten
eingeben. Die vollständige Einrichtung bis zum Launcher, Dauerstabilität,
Android-USB, WLAN, Audio und native Adreno-Beschleunigung sind offen.
Die folgenden Abschnitte dokumentieren die einzelnen Versuche in
zeitlicher Reihenfolge. Ältere Befehle und offene Punkte beziehen sich
auf den jeweils beschriebenen Stand.

## Lokaler Bau

Im Geräteverzeichnis ausführen. Der Klon ist ausschließlich für diesen Bau
gedacht. Das Skript ersetzt darin die bearbeiteten Kconfig- und Makefile-Dateien.
Der unveränderte T540-Quellbaum a84d69af unter sm-t540-linux/work/routes,
das dort bereitgestellte Cross-Binutils-Paket, der CWJ1-BOOT-Dump und base.dtb
unter sm-t540-linux/work/stock, das Android-NDK, die LOS24-Clang-Prebuilts
und der öffentliche Android-Testschlüssel aus t540-build werden lokal benötigt.

    git clone --single-branch -b lineage-24.0 https://github.com/anton-scholten/android_kernel_samsung_sdm670.git work/s5e24
    git -C work/s5e24 checkout --detach 4d88c14d44e2fce7fb1659721ef346f6344e453a
    bash backport/build.sh
    python3 backport/pack.py

## Probe 01

Der ARM64-Kernel 4.9.337 enthält den T540-Treiber für das HX8279-Panel,
ISL98608 und FTS1BA90. Die Gerätebeschreibung kommt aus dem T540-BOOT.
Die lokale Signaturprüfung testet Integrität mit dem Android-Testschlüssel.
Ob die Gerätefirmware das Image akzeptiert, muss ein Hardwaretest zeigen.

Das Image work/t540-49/probe01.img enthält ein statisches NDK-Programm als
PID 1. Es exportiert nur einen USB-ACM-Status ohne Shell. Es legt keine
Blockgeräteknoten an und mountet ausschließlich sysfs und configfs.
Es gibt keine grafische Ausgabe. Erwartet werden Binder-Protokoll 8,
erfolgreiches Erstellen einer BPF-Array-Map und die drei sysfs-Indikatoren
für KGSL, DRM und eMMC. Letztere sind noch kein Funktionstest.
Der Rückweg führt über den Download-Modus und das bisherige BOOT-Image.

## Offene Arbeiten

- Echten Android-Init mit einer getrennten Testumgebung starten. Das bestehende
  Linux-Root darf nicht ungeprüft als Android-/data verwendet werden.
- Die GKI-spezifischen Module und Grafikdienste des bisherigen Android-Baus
  durch zum Samsung-Kernel passende Komponenten ersetzen. Vendor-HALs,
  SELinux, VINTF und Android-17-Anpassungen des S5e einzeln abgleichen.
- Die bisherige fstab verlangt fscrypt v2. Die zugehörigen UAPI-Symbole
  fehlen im untersuchten Kernelbaum. Verschlüsselung und Metadatenspeicher
  vor einem dauerhaften Android-Start klären. Keine Partition umwidmen.
- Den Start bis zur Oberfläche, Touch, WLAN und Audio am Gerät prüfen.

## Erster Hardwareversuch

probe01.img SHA-256 0dea5f78887282f7b4f01be559cab9d5f6d77914ab750f287c85ccd3fde5f629.
Heimdall bestätigte den Upload nur auf BOOT, die Neustartbestätigung fehlte.
Der Besitzer beobachtete eine Neustartschleife. Kein ACM-Bericht empfangen.
Nachträglich stellte sich heraus, dass es ein anderes baugleiches Tablet ohne
TWRP ist. Der USB-Port und SDM710 sind kein eindeutiger Gerätenachweis.
Firmware, Recovery, VBMETA und Zustand der Daten dieses zweiten Tablets sind
unbekannt. Das Plasma-Image des ersten Tablets ist kein gesichertes Backup
des zweiten. Vor weiteren Schreibvorgängen Gerät und Firmware zuordnen.

Der Besitzer bestätigt für das zweite Gerät SM-T540 und frühere CFW-Versuche.
Im Download-Modus sind PRODUCT NAME und KG STATUS laut Besitzer nicht sichtbar.
Angezeigt werden OEM LOCK OFF (U) und RP SWREV B4(1.1.1.4.1.1) K4 S4.
Daraus folgt keine eindeutige Firmwareversion. Die früheren Protokolle zum
LineageOS-Imagesatz sind diesem Gerät nicht eindeutig zugeordnet.
Nächster Befund ist die vorhandene Recovery samt Buildkennung oder Fehlermeldung.

## Probe 02 – gesicherte SPI-Pins

TWRP v37 startet auf dem zweiten Gerät. Das letzte Kernelprotokoll enthält
drei Starts von 4.9.337-t540-los24-probe01 auf GTACTIVEXLWIFI r03.
Alle drei scheitern nach 1,095 bis 1,128 s mit SError 0xbe000011 auf CPU6
in der Aufrufkette spi_geni_driver_init → pinctrl_select_state →
msm_pinmux_set_mux+0xe8. Die Meldung tritt vor dem Start des RAM-Programms
auf. Der asynchrone Fehler verrät keine eindeutige GPIO-Nummer.

Das r03-Board aktiviert spi@880000 mit p61 und qupv3_se0_spi_active
(GPIO 0–3). Samsungs T540-Konfiguration reserviert diese Leitungen für
das Secure Element. Der S5e-Kernel enthält die Prüfungen im Treiber, aber
die zugehörigen Kconfig-Definitionen fehlen. Probe 02 stellt ESE_SECURE,
ESE_SPI_GPIO_START=0, ESE_SPI_GPIO_END=3 und ESE_SPI_NUMBER=1 für das
Wi-Fi-T540 wieder her. Der bestehende Schutz für GPIO 81–84 bleibt aktiv.
Der Build und der Packer prüfen die Optionen. Die damaligen Bauschritte
erzeugten work/t540-49/probe02.img. Die Datei enthält weiterhin nur
den RAM-Test.

### Hardwaretest auf dem zweiten SM-T540

SHA-256 von probe02.img
`8257a17c84b6736d4df3fd5028d0aa571874d1eb92330aaea496fc84ed0d08f4`.
Heimdall bestätigte den Upload ausschließlich auf BOOT. Die Quittung für
den Neustart fehlte. Das anschließende TWRP-Protokoll belegt den Start von
4.9.337-t540-los24-probe02 auf dem Gerät.

Der frühere SPI-Absturz trat im ersten Durchlauf nicht mehr auf. Nach
1,20 Sekunden erkannte der Treiber den STM-Controller und forderte
`tsp_stm/fts1ba90_t545.fw` an. Das Testimage enthält diese Datei nicht.
Die letzte Meldung von PID 1 war die Firmwareanforderung. Temperatur- und
Watchdogmeldungen liefen bis zum manuellen Wechsel in TWRP weiter.
Die letzte protokollierte Zeit von 51,36 s lag vor dem regulären Timeout
von 60 s ab der Anforderung (drivers/base/firmware_class.c). Der erste
Durchlauf ist daher kein Nachweis eines dauerhaften Hängers. USB und
der Start des RAM-Programms waren in diesem Zeitfenster nicht nachweisbar.

Beim Wiederholungsversuch per `adb reboot` aus TWRP lud der Bootloader
ohne gedrückte Taste unmittelbar RECOVERY. Das zweite Protokoll enthält
keinen neuen probe02-Start. Die 155 Sekunden USB-Beobachtung sind daher
kein Test des Firmware-Timeouts. TWRP v37 lässt gemäß
`patches/t540-manual-bcb.patch` den Bootloader-Auftrag unverändert.

Die unmittelbar danach im TWRP-Terminal erstellte Kopie der ersten 32
Bytes von MISC bestand vollständig aus Nullen. Das Kommandofeld enthielt
also beim Auslesen kein `boot-recovery`. Im Bootloader-Protokoll des
Wiederholungsversuchs steht vor der Recovery-Auswahl ausdrücklich
`PARAM Flag is PARAM_BOOT_RECOVERY_ENTER:`. Ob dieses Flag danach noch
gesetzt ist, ist unbekannt. MISC und PARAM wurden nicht manuell geändert.

Nach „Reboot → System“ in TWRP blieb das Samsung-Logo sichtbar. Auf dem
bekannten USB-Port erschien ein ACM-Gerät mit 1d6b:0104 und Produkttext
`SAMSUNG_Android`. Die frühere Suche ausschließlich nach dem Produkttext
`T540-LOS24-probe` hätte dieses Gerät übersehen. Drei gelesene Statuszeilen
bestätigen den Start von probe02 einschließlich PID 1 und USB. Die BPF-Map
ließ sich anlegen. KGSL, DRM und mmcblk0 waren in sysfs vorhanden. Das
belegt weder grafische Ausgabe noch Zugriff auf die Datenpartitionen.
Die genaue Startdauer wurde nicht gemessen.

## Probe 03 – Binder über binderfs

Probe02 meldete binder=-1. Der Test suchte unter /sys/class/misc/binder,
aber drivers/android/binder.c registriert dort bei aktiviertem BinderFS
kein Gerät. Wie in system/core/rootdir/init.rc wird nun binderfs mit
stats=global unter /dev/binderfs eingebunden. Erst dabei erzeugt der Kernel
die konfigurierten Binder-Geräte. Erwartet werden binderfs=0 und für binder,
hwbinder und vndbinder jeweils Protokollversion 8. Negative Zahlen melden
den Fehler als negativen errno-Wert. uptime gibt die Zeit seit dem Kernelstart
in Sekunden an. Der aktuelle Bau erzeugt work/t540-49/probe03.img.

### Hardwaretest auf dem zweiten SM-T540

SHA-256 von probe03.img
`154fc996beda81ae0e5505034d4abdb721c0cbfba5d1551f928069fb2edb48b3`.
Heimdall bestätigte ausschließlich den BOOT-Upload. Die Neustartquittung
fehlte. Der Start wurde über USB ACM mit der Kernelkennung
`4.9.337-t540-los24-probe03-g4d88c14d44e2-dirty` nachgewiesen.

Bei 67, 73, 75 und 77 Sekunden Kernel-Laufzeit waren die Werte identisch.

    binderfs=0 binder=8 hwbinder=8 vndbinder=8 bpf_map=1 kgsl=1 drm=1 mmc=1

Das Einbinden von binderfs, die drei Versionsabfragen und das Erstellen
einer BPF-Array-Map gelangen. KGSL, DRM und eMMC waren in sysfs sichtbar.
Der Test prüft keine Binder-Transaktionen, keine Grafik- oder Speicher-I/O
und keinen Start der Lineage-Recovery oder des Android-Systems.

Hardwaretest auf dem zweiten SM-T540 erfolgreich. Bei 67, 73, 75 und
77 Sekunden meldete probe03 jeweils binderfs=0, binder=8, hwbinder=8,
vndbinder=8, bpf_map=1, kgsl=1, drm=1 und mmc=1. Das bestätigt die
Versionsabfragen, noch keine Binder-Transaktionen.

## Lineage Recovery 24 – recovery01

Lokaler Menütest für SM-T540 r03. Im Geräteverzeichnis ausführen:

    bash backport/build-recovery.sh

Zusätzlich zum Kernelbau werden die geprüften lokalen LOS24-Artefakte
work/lineage-recovery/initrd.gz und virt.gz (recovery-loopback), das
CWJ1-Original recovery.img, die VM-Werkzeuge und die Hosttools des
Android-Baus benötigt. Die Ramdisk stammt aus dem vorhandenen Android-17-
User-Build 24.0-20261223-UNOFFICIAL-gtactivexlwifi_recovery. Der Packer
prüft die Hashes der Eingaben, die SELinux-Policy (Version 30, keine
permissiven Domains), die Treiberkonfiguration und die BOOT-Header durch
erneutes Entpacken und Packen. Beide Images tragen lokale Testsignaturen.

- work/losrec49/boot.img – 64 MiB. Erster Hardwaretest über BOOT mit
  eingebetteter Recovery-Ramdisk. TWRP auf RECOVERY bleibt verfügbar.
  Reboot system now startet wieder die Test-Recovery, solange sie auf BOOT liegt.
- work/losrec49/recovery.img – 72.744.960 Bytes. Eigenständiges RECOVERY-Image
  mit externer Ramdisk und Samsung-Recovery-DTBO. Würde TWRP ersetzen.
- Beide Gerätevarianten nutzen den Samsung-Backport 4.9.337 mit den
  T540-Pinreservierungen. Keine GKI-Module, kein Diagnoseprogramm.
  Der Firmware-Fallback über den Userspace ist für diese Recovery deaktiviert,
  damit der Touch-Treiber vor init nicht auf einen fehlenden Helfer wartet.
  Das Verhalten am Gerät ist offen.

Nur Menü und USB-Erkennung testen. Kein Installations- oder Wipe-Test.
Die Test-fstab enthält ausschließlich /system mit ro,noload. Meldungen
über fehlendes /misc sind gewollt. Für eine installierbare Version sind
die Speicherzuordnung, BCB-Behandlung, Verschlüsselung, SELinux-Regeln
und der signierte Updatepfad noch zu prüfen.

ARM64-QEMU mit GKI 6.18, virtueller Anzeige und temporären VM-Modulen:
Recovery-Dienst, Menüwechsel und Apply from ADB erfolgreich. Der virtuelle
USB-Host erkannte 18d1:d001. Kein ZIP übertragen. Der erste Lauf ohne
USB-Loopback hatte FunctionFS-Fehler. Mit dummy_hcd ist der Sideload-Start
bestätigt. Einzelne SELinux-Ablehnungen bei sys_nice, wake_alarm und
pstore/sysfs blieben sichtbar. Kein Test des Samsung-Kernels in QEMU.

### Hardwaretest recovery01 über BOOT

Auf dem zweiten SM-T540 wurde allein BOOT mit dem 64-MiB-Image
`e142deec7e4294020956e3099e7f59ab155ceba9c950199c72e19fc06b323de3`
beschrieben. Heimdall bestätigte den Upload, aber nicht den Neustart.
Anschließend meldete sich das Tablet als 18d1:d001 und wechselte am
selben Port von ADB-Status `unauthorized` über eine kurze Trennung zu
`sideload`. Damit ist die USB-Erkennung im Sideload-Modus am Gerät
bestätigt. Kein ZIP wurde gesendet. RECOVERY mit TWRP blieb erhalten.
ADB bestätigte im Sideload-Modus das Produkt
`lineage_gtactivexlwifi_recovery`, Modell `SM_T540`, Gerät `gtactivexlwifi`.

### system01 – Android 17 auf dem Samsung-4.9-Zweig

Lokaler Entwicklungsbuild für das zweite SM-T540. Der Build übernimmt die
Session-Keyring-Unterstützung aus dem [Tab-S5e-Port](https://github.com/anton-scholten/lineageos-galaxy-tab-s5e)
für [init](https://github.com/anton-scholten/android_system_core/commit/40a6fdb6dca9807f00a10fe0bbbc124dfa5dfea3)
und [vold](https://github.com/anton-scholten/android_system_vold/commit/f8c406dbd98117d73128c74a0c4ccea000c8b9ed).
Das Tablet verwendet ext4 mit fscrypt v1. Der Build nutzt die
Entwicklungsdienste für KeyMint und Gatekeeper und öffentliche Testschlüssel.
Keine Freigabe für persönliche Daten oder regulären Betrieb.

Voraussetzungen sind der lokale Lineage-Baum, die Quellen und Werkzeuge
von probe03, die CWJ1-Vorlage sowie der getestete GKI-VM-Build unter
`work/gki-dev`. Keine parallelen Android-Builds starten. Das Skript wendet
Patches während des Builds an und nimmt sie beim Beenden zurück.

```sh
bash backport/vm-drm.sh
bash backport/build-android.sh
bash backport/build.sh system-boot
python3 -B backport/pack-recovery.py --system
bash backport/test-system.sh
```

Der VM-Test benutzt den virtuellen 6.18-Kernel und einen temporären
Datenträger. Nur die VM bekommt dessen Module. Auf dem Tablet soll der
4.9.337-Kernel die Ramdisk direkt aus BOOT starten. Samsung liefert
`androidboot.hardware=qcom` und `androidboot.bootdevice=7c4000.sdhci`.
Der Gerätebaum benennt für Android 17 den eMMC-Controller als
`soc/7c4000.sdhci`. CACHE dient als /metadata. Die fstab formatiert keine
Partition beim Start. Die vier Images unter `work/los-system49` setzen
vorbereitete ext4-Dateisysteme auf CACHE und USERDATA voraus.
Keines der Skripte führt Gerätezugriffe oder Flashvorgänge aus.

Für den ersten Grafiktest meldete der virtuelle Anzeigetreiber den DRM-Namen
`msm_drm`. Damit testete die VM die Auswahl des damaligen minigbm-Backends
für einfache Grafikpuffer. Der erste Versuch ohne diese Zuordnung
endete mit wiederholtem Abbruch von vendor.graphics.allocator. Der virtuelle
Treiber emuliert weder die Qualcomm-GPU noch das Samsung-Panel. Die VM kann
auch den Session-Keyring-Pfad von Kernel 4.9 nicht nachweisen.

Der PIT-Eintrag USERDATA hat Blockzahl 0. Das zweite SM-T540 meldete für
mmcblk0p57 über TWRP in /proc/partitions 53 663 727 KiB. Daraus folgen
mindestens 107 327 454 Sektoren und genau 13 415 931 volle 4-KiB-Blöcke.
Nur für dieses Layout wurde `bash backport/empty-storage.sh 107327454`
getestet. Das Skript legt lokal neue ext4-Dateisysteme als Sparse-Images
an und prüft nach Rückkonvertierung e2fsck und Bytegleichheit. Es ersetzt
keine sichere Datenlöschung. Keine ungeprüfte Übernahme auf andere Geräte.

Ein erster VM-Lauf erreichte `sys.boot_completed=1`. Die erste Aufnahme
12 Sekunden später war einfarbig. Der Test prüft deshalb auch spätere
Frames und verlangt weiterhin sichtbare Pixelunterschiede.

Der Wiederholungstest mit denselben vier Images erreichte nach rund
168 Sekunden Androids Fertigmeldung. Der Framebuffer zeigte „Welcome to
LineageOS“ und die Start-Schaltfläche. Keine Neustarts von keystore2,
SurfaceFlinger, Zygote oder Grafik-Allocator im Testfenster. Dieser Test
bestätigt weder die AVB-Kette auf dem Gerät noch einen Start des 4.9-Kernels
mit dem vollständigen Android-System.

### system01 auf dem zweiten SM-T540

Heimdall 2.2.2 meldete für SYSTEM, VENDOR, PRODUCT, CACHE, USERDATA
und BOOT jeweils einen erfolgreichen Upload. Die Bestätigung für USERDATA
traf erst mehrere Minuten nach 100 % ein. Anschließend fehlte die
Neustartbestätigung. Kein Partitions-Readback. RECOVERY und VBMETA
waren keine Ziele. Der Hardwarestart ist getrennt vom Upload zu beurteilen.

SHA-256 der übertragenen Dateien (Android-Sparse außer BOOT)

```
9b630472be752506259ad0e2df1c59cbfb73c1b9f0e9e579fc24b5af72aa813b  system.img
a9f606314ded7a234a86a532e9d32565e3f6588c7d1ee7f7116653bbf5f5bbc6  product.img
a7015ed003abb5c61110c13ba3658bc0813311ffcee69156cd0462a2a3755570  vendor.img
02e76f9608dec4f2358f5cea0c9cdea4d48f5c16ffd30e12aafd542def020677  boot.img
39718e9efcae93ae59be4d3ab0c8b335117d280a50db45d2a3af437660d31573  cache.img
2d35e58b41e49442de4d7495893e643c7baeb25d4746d2d86412d697c6516374  userdata.img
```

Die erste TWRP-Auswertung nach dem Flash zeigte den vorherigen regulären
Wechsel aus TWRP in den Download-Modus, anschließend die UEFI-Auswahl
„Recovery Mode, Reset param!“ und das Laden von RECOVERY. Die protokollierte
Tastenabfrage meldete für alle Tasten 0. Der Bootloader protokollierte einen
Schlüsselfehler, setzte den Start im entsperrten Zustand aber ausdrücklich
fort. Dieser Mitschnitt enthält keinen Nachweis für einen Start oder eine
Panik des system01-Kernels. Der Auslöser der Recovery-Auswahl bleibt offen.

Beim anschließenden regulären ADB-Neustart aus TWRP meldete init
`reboot,shell`. Der Bootloader protokollierte ohne gedrückte Taste
`BootReason: 0`, `PARAM Flag is PARAM_BOOT_RECOVERY_ENTER:` und lud
RECOVERY. Die danach aus TWRP gelesenen ersten 32 Bytes von MISC
waren vollständig null. Keine manuelle Änderung an MISC oder PARAM.

„Reboot → System“ aus TWRP führte zum ersten nachgewiesenen Android-Start
auf dem Tablet. Bei stehendem Samsung-Logo lief system_server bis zum
manuellen Wechsel in TWRP (ca. 210 s). Die letzten 512 KiB des Protokolls
zeigen die WelcomeActivity, aber keine Bestätigung von sys.boot_completed.
Der Binder-Fehler an Zeile 3444 trat bei der FD-Übertragung auf. SELinux
verweigerte den Zugriff von system_app, priv_app und platform_app auf die
reservierten minigbm-Metadaten. Auf 4.9 ist der Zieltyp
hal_graphics_allocator_default_tmpfs:file. Die Regel für memfd_file aus
dem GKI-Build erfasst diesen Typ nicht. Separat traten Ablehnungen bei
adbd_tradeinmode auf. Die Ursache des USB-Ausfalls ist noch offen.

### system02 – nur VENDOR

```sh
bash backport/build-android.sh --vendor-only
bash backport/test-vendor49.sh
```

Dieser Vergleich benötigt das ursprüngliche system01-VENDOR im
Arbeitsverzeichnis. libsepol prüft die kompilierten Richtlinien aus
beiden Images einschließlich der App-Kategorien. Der Test ersetzt keine
Prüfung der tatsächlichen Bildausgabe am Gerät.

Der Vergleich der kompilierten Richtlinien mit libsepol reproduzierte
die Ablehnung im Ausgangs-Image. Für system02 sind read, write, getattr
und map für die drei protokollierten Kontexte erlaubt. open, execute,
create und unlink blieben gesperrt. untrusted_app erhielt keines der
acht Rechte. Die vorhandenen permissiven Domänen su und backuptool
blieben unverändert. e2fsck und der Größenvergleich bestanden.
SHA-256 von system02 VENDOR ist
`d98239221550a5b3750b9217f7e73546b8b09edd500639edcfeba251b7ce63d5`.

Der Upload nur von VENDOR für system02 wurde bestätigt, die
Neustartbestätigung fehlte erneut. Auf dem zweiten SM-T540 blieb das Logo
sichtbar. Im Protokoll stand nach 23,97 Sekunden erstmals
`processing action (sys.boot_completed=1)`. Der erhaltene Ausschnitt
zeigt keine Ablehnung dieser Puffer für die drei zuvor betroffenen
App-Domänen, aber weiterhin Ablehnungen für system_server (unter anderem
SetupWizard) und surfaceflinger (Screenshot). Ein Absturz des
Audio-Effekt-Dienstes bei rund 25 Sekunden ist separat zu untersuchen.

### system03 – Grafikpuffer des Fenstermanagers

In system03 kommen nur system_server und surfaceflinger zur Liste der Empfänger hinzu.
Ob der eingeschränkte Zugriff auf die Puffer die einzige Ursache der
fehlenden Bildausgabe ist, ist ungeklärt.

Heimdall bestätigte den Upload ausschließlich auf VENDOR. Die Bestätigung
für den Neustart fehlte. SHA-256 des lokalen system03-Images ist
`1eb2c3a431f16b77c24aa9d1d6aa0c031be62ea3a5ae70e6ed4cd3e7eacd9785`.
Es gab keinen Partitions-Readback. Für die automatisierte Diagnose wurde
anschließend separat die private TWRP-Variante nur auf RECOVERY übertragen.
VBMETA blieb unverändert.

Bei weiterhin sichtbarem Samsung-Logo meldete Android nach 21,699 s
`sys.boot_completed=1`. Im gesicherten Ausschnitt gab es keine weiteren
Ablehnungen für system_server und surfaceflinger am Grafikpuffer. Die zwei
verbliebenen betrafen die reservierten Metadaten von bootanim (read/write).
Die Bootanimation beendete sich nach 21,229 s mit Status 0. Der Mitschnitt
enthält zudem 33 beendete crash_dump64-Prozesse und einen SIGABRT von
vendor.audio-effect-hal-aidl. Die Zählung sagt nichts über die Anzahl
unterschiedlicher Fehlerursachen aus. Für die fehlende Bildausgabe sind
die Absturzgründe der Grafik-Clients gesondert zu prüfen.

### Protokoll des vorherigen Starts automatisch abrufen

Voraussetzung ist die private Recovery aus `docs/lineage-v37-log.md` im
TWRP-Gerätebaum. Vom getesteten System direkt über die Tasten in TWRP
wechseln. Keine Eingabe im Terminal erforderlich. Den folgenden Aufruf
auf dem Rechner vor oder nach dem Wechsel einmal pro Versuch starten.
Für jede neue Aufzeichnung eine eigene Bezeichnung verwenden.

```sh
python3 -B backport/read-lastboot.py system03 --timeout 200
python3 -B backport/read-lastboot.py system03 --verify
```

Der erste Aufruf wartet auf genau ein passendes SM-T540 im Zustand
`recovery` am gewählten USB-Port (`--port`, Vorgabe `8-5.4.2`). Er prüft
die 512-KiB-Kopie im RAM auf Kernel-Zeitstempel und SHA-256 und speichert
sie lokal unter `work/los-system49/lastboot-<Bezeichnung>.txt` mit Modus
0600. Vorhandene Dateien werden nie überschrieben. Der zweite Aufruf
vergleicht optional dieselbe Kopie erneut, solange TWRP noch läuft.
Beide Läufe geben nur eine Zusammenfassung aus. Die Rohdaten bleiben
privat. Die feste Größe gilt für den hier getesteten Samsung-Kernel und
bezeichnet den Protokollpuffer, der ältere Meldungen verlieren kann.

Für einen erneuten Test aus einer bereits laufenden TWRP-Sitzung kann
der PC vor „Reboot → System“ auf einen neuen ADB-Transport warten.

```sh
python3 -B backport/read-lastboot.py neuer-versuch --next-recovery --timeout 240
```

Diese Option ignoriert den aktuellen Transport und erfordert beim Start
ein passendes Tablet in TWRP. Währenddessen den ADB-Server weiterlaufen
lassen und das Kabel angeschlossen lassen. Eine geänderte Transport-ID
allein beweist keinen neuen Android-Start. Auch das Zeitfenster und den
Protokollinhalt prüfen. Die Option wurde gegen acht simulierte Fälle
für Geräteauswahl, erneute Verbindung, Länge und Prüfsumme geprüft.

### system04 – private Diagnose des RenderThread

Das lokale VENDOR-Image von system04 hat SHA-256
`a4667ce83f2037e20034634a97ae6015d372d868d322a6f94ee6d06b101077a3`.

Die Ergänzung für bootanim beschränkt sich auf read, write, getattr und
map für die übergebenen Puffer. Der private userdebug-Bau enthält zusätzlich
`t540-gfxdiag`. Nach Androids Startmeldung liest der Einmaldienst bis zu
500 Einträge des Crash-Puffers. Er sucht einen Bericht für RenderThread
und gibt ausschließlich feste Stichwörter, Zähler und relative Offsets
bekannter Bibliotheken an den Kernel aus. Maximale Laufzeit fünf Sekunden.
Es gibt keinen Eingabekanal. Das Programm hat eine eigene SELinux-Domäne,
läuft ohne root und kann das Debuggerät nicht selbst öffnen.
Die Tests prüfen den Filter mit synthetischen Eingaben, die eingebetteten
Dateien, die SELinux-Kontexte, die kompilierten Rechte und das Dateisystem.
Dieser Dienst gehört in kein öffentliches Image.

Heimdall bestätigte den Upload nur auf VENDOR, die Neustartbestätigung
blieb aus. Auf dem zweiten SM-T540 blieb das Samsung-Logo sichtbar.
Das automatisch übertragene Protokoll enthält `sys.boot_completed=1`
nach 21,553 s und keine Ablehnung am Typ
`hal_graphics_allocator_default_tmpfs`. Die Audit-Ausgabe war zeitweise
ratenbegrenzt. Der Diagnosedienst lief 74 ms und lieferte elf Einträge
für einen SIGABRT im RenderThread. Die 77 beendeten crash_dump64-Prozesse
stammen aus einem längeren Zeitfenster als bei system03.

`libhwui.so` aus dem lokalen SYSTEM-Image ist bytegleich mit der
installierten Build-Datei. Die ELF-Build-ID stimmt mit der ungestrippten
Version überein. `llvm-symbolizer` ordnet `0x72a89c` der Prüfung in
`frameworks/base/libs/hwui/pipeline/skia/SkiaOpenGLPipeline.cpp:111` zu.
`getFrame()` bricht bei `EGL_NO_SURFACE` ab. Auch der Aufruf aus
`CanvasContext::draw` ist im Stack sichtbar. Die Prüfung bleibt erhalten.
Der Stack belegt noch keine bestimmte Ursache für die fehlende Oberfläche.

### system05 – MSM-Render-Knoten

Das lokale Image liegt in `work/los-system49/system05/`.
`bash backport/test-vendor49.sh` vergleicht auch die ABI der beiden
GEM-Aufrufe aus Kernel und libdrm.

In system04 sperrte die VM-Regel den Render-Knoten für die Android-Clients.
Beim 4.9-Kernel sind PRIME-Import und -Export auf dem primären Knoten
an DRM_AUTH gebunden. Der Qualcomm-Render-Knoten unterstützt die
PRIME-Operationen sowie MSM_GEM_NEW und MSM_GEM_INFO. Er unterstützt
die generischen CREATE_DUMB und MAP_DUMB dort nicht. system05 verwendet
die DRM-Regeln aus Androids ueventd.rc, ordnet `msm_drm` dem MSM-Backend
von minigbm zu und verlangt lineare Puffer für die Softwaredarstellung.
Der virtuelle Anzeigetreiber hat keine MSM-GEM-Aufrufe und verwendet ab
system05 den generischen `vkms`-Pfad über den primären Knoten. Die alte
virtuelle Ramdisk aus system01 ist für diesen Test ungeeignet.
ANGLE und SwiftShader bleiben aktiv. Das ist kein Adreno-3D-Treiber.

Für den isolierten VM-Vergleich bleiben `system.img`, `product.img`
und `android.gz` aus system01 unverändert. Die neuen VM-Artefakte
werden unter `work/los-system49/system05/` abgelegt.

```sh
bash backport/vm-drm.sh
python3 -B backport/system-ramdisk.py --system05
bash backport/test-system.sh --system05
```

Die ABI-Prüfung mit beiden Headern ergab `0xc0106442` und `0xc0106443`.
Das VENDOR-Dateisystem und die eingebetteten Dateien bestanden den Test.
Die kompilierte SELinux-Richtlinie ist bytegleich mit system04.
Heimdall bestätigte den Upload nur auf VENDOR, die Neustartbestätigung
blieb aus. SHA-256 des lokalen Images ist
`994ae52ae79d653896eb5768afa69afba3d4900b704f28797dac53df098c0df9`.

In der VM zeigte der Framebuffer nach dem Start die LineageOS-Begrüßung
mit der Schaltfläche „Start“. Das Einhängen der Dateisysteme, FBE,
Benutzer 0 und Keystore2 bestanden die Prüfungen. Im VM-Mitschnitt gab
es keinen crash_dump-Abschluss. Am Gerät war nach dem Samsung-Logo nur
noch Schwarz mit aktiver Beleuchtung zu sehen, auch nach kurzem Drücken
der Einschalttaste. Die automatische TWRP-Kopie zeigt nach 6,72 s eine
Warnung in `drm_atomic_helper.c:212` bei der Encoder-Zuordnung des
Hardware-Composers. Der separate Prozess SurfaceFlinger starb nach
7,00 s, 11,46 s und 16,48 s jeweils mit SIGSEGV. Ein kausaler Zusammenhang
ist offen. Der erhaltene Ausschnitt endet bei 19,68 s. Weder die
Startmeldung noch der daran gebundene Diagnosedienst sind darin zu sehen.

### system06 – frühe Grafikdiagnose

Die Variante liegt lokal unter `work/los-system49/system06/`.
Sie startet das Diagnoseprogramm einmal über `on boot`. Es wartet in
einem eigenen Prozess acht Sekunden und prüft dann den Crash-Puffer
auch auf SurfaceFlinger. Die maximale Laufzeit beträgt 14 Sekunden.
Der Dienst benötigt weder eine Android-Anmeldung noch eine ADB-Shell
im startenden System.

`bash backport/test-vendor49.sh` hat die Dateisysteme, den Filter und die
Richtlinien geprüft. Die Grafikbibliothek und die kompilierte Richtlinie
sind bytegleich mit system05. SHA-256 des lokalen VENDOR-Images ist
`37173d43bc9d34c19950a31f09e9e79bd58813f61874d1a30b1fc1d374522107`.
Heimdall bestätigte den Upload nur auf VENDOR. Die Neustartbestätigung
blieb aus. Es gab keinen Readback. VBMETA blieb unverändert.

Der Bildschirm blieb schwarz. Beim Wechsel in die private TWRP-Version
gelang die vierte automatische Übertragung in Folge. Alle vier lokalen
Kopien (system03 bis system06) sind je 524288 Byte groß und nur für den
lokalen Benutzer lesbar. Ein erneuter Vergleich mit
`python3 -B backport/read-lastboot.py system06 --verify` war erfolgreich.
Im erhaltenen Ausschnitt gab es elf SIGSEGV von SurfaceFlinger, keine
Meldung zu `sys.boot_completed=1` und keine weitere Zugriffsverweigerung
für `hal_graphics_allocator_default_tmpfs`.

Der Crash-Puffer lieferte einen Stack. Die Build-ID des passenden
SurfaceFlinger ist `860048d0837dba430382969d53215ff0`. Die relativen
Adressen aus dem Protokoll ergeben mit `llvm-symbolizer` folgende Kette
in `frameworks/native/services/surfaceflinger/`.

| Adresse | Aufruf |
|---|---|
| `0x4e436c` | `main_surfaceflinger.cpp:144` |
| `0x4ad260` | `SurfaceFlinger::init`, `SurfaceFlinger.cpp:1003` |
| `0x4ad8dc` | `configureLocked`, Zeile 4255, über `Scheduler::dispatchHotplugError` in `Scheduler.cpp:619` zu `hasEventThreads` in `Scheduler.h:401` |

Beim ersten Konfigurieren liefert `processHotplugConnect` keine Modus-ID.
Der Fehlerpfad benutzt bereits `mScheduler`. Erst nach erfolgreichem
Konfigurieren käme `initScheduler` in Zeile 1034 zum Zug. Der Zugriff auf
den noch nicht erzeugten Scheduler erklärt den Absturz im Fehlerpfad.
Der Auslöser für die abgelehnte Display-Anmeldung ist noch offen.
Zu unterscheiden sind eine doppelte Display-ID, ein fehlender oder
unpassender aktiver Modus und ein Wiederverbinden eines unbekannten
Displays. Für das interne Panel vergleicht `loadDisplayModes` bis zu
dreimal die Modusliste mit dem vom Hardware-Composer gemeldeten Modus.
In `drm_hwcomposer` setzt `HwcDisplay::SetConfig` die aktive ID erst
nach erfolgreichem DRM-Commit. Ein bloßer Nulltest im Fehlerpfad würde
deshalb noch kein nutzbares Display erzeugen.

### system07 – Fehler vor dem Absturz unterscheiden

Lokaler Vergleichsbau ohne Hardwaretest. SHA-256 des VENDOR-Images ist
`37e0c235f9232fc46a8b529161aa49a84515261609c49dbfb4b2aae3eb1aa56b`.
Der Diagnosedienst prüft nach zwei und nach weiteren sechs Sekunden
jeweils bis zu 4096 Einträge des Android-Hauptpuffers. Nur für UID 1000
und die Tags `drmhwc` und `SurfaceFlinger` ordnet er bekannte Meldungen
festen Ereignisnamen zu. Diese Namen gelangen maximal einmal pro Start
in das Kernelprotokoll. Die Ausgabe enthält keine freien Meldungstexte.
`checked` zeigt das Erreichen des Endes der beiden Abfragen an. Fehlende
Einträge können auch durch die endliche Größe der Puffer entstehen.
Die Tests mit künstlichen Meldungen prüfen auch falsche UIDs, falsche
Tags, Wiederholungen und die Unterdrückung beliebigen Freitextes.

### system08 – Qualcomm-Writeback vom internen Display trennen

Der 4.9-Treiber `drivers/gpu/drm/msm/sde/sde_wb.c` setzt den Status in
`sde_wb_connector_post_init` auf verbunden. Der Writeback-Ausgang trägt
den Typ `VIRTUAL` und die Eigenschaften `FB_ID` und `DST_W`.
`drm_hwcomposer` stuft diesen Typ normalerweise als internes Display ein.
TWRP zeigt auf dem zweiten Tablet die Einträge `DSI-1`, `DP-1` und
`Virtual-1`. Das belegt die Namen im Recovery-Kernel. Die Statusdateien
ließen sich dort über die ADB-Shell nicht lesen.

`patches/msm-writeback.patch` filtert beim Erzeugen der Anschlüsse nur
die Kombination `msm_drm`, `VIRTUAL`, `FB_ID` und `DST_W`. Das gilt
auch beim erneuten Einlesen. Der Test lässt DSI, DP, reguläres DRM
WRITEBACK und vkms unverändert. `sde_wb_skipped` im Diagnosebericht
belegt einen Treffer. Ob die falsche Zuordnung den Start verhinderte,
muss der Hardwarevergleich zeigen.

```sh
bash backport/build-android.sh --vendor-only
bash backport/test-vendor49.sh
python3 -B backport/system-ramdisk.py --system08
bash backport/test-system.sh --system08
```

In einer lokalen Prüfung des Filters mit 48 Kombinationen aus
Anschlusstyp, Treibernamen und Eigenschaften wurde genau die
Writeback-Kombination ausgeschlossen. Der Vergleich der acht VENDOR-
Dateisysteme hat die Korrektur in der ausgelieferten Composer-Datei
von system08 und deren Fehlen in system07 bestätigt. SELinux-Richtlinie
und minigbm blieben gegenüber system06 unverändert. Die erzeugte
VM-Ramdisk ist mit system05 bytegleich.

SHA-256 des lokalen VENDOR-Images ist
`67c9045bee96a1c8bd2cd8a041117621608bb7481c39c729338db128bc293bb8`.
Heimdall bestätigte den Upload ausschließlich auf VENDOR des zweiten
SM-T540. Die Neustartbestätigung blieb aus. Es gab keinen Readback.
VBMETA blieb unverändert.

Der VM-Start erreichte `sys.boot_completed` nach rund 165 Sekunden
mit aktivem Framebuffer. Auf dem Tablet blieb das Bild schwarz.
Die fünfte automatisch geprüfte TWRP-Kopie zeigt `sde_wb_skipped`,
danach `atomic`, `einval`, `dsi_fail`, `blocking`, `init`,
`no_active_id`, `mode_mismatch` und `hotplug`. Das Herausnehmen des
virtuellen Ausgangs reichte also nicht aus. Der DRM-Commit für das
DSI-Panel scheiterte mit EINVAL. Der Dienst meldete keine aktive ID.
Im erhaltenen Ausschnitt starb SurfaceFlinger achtmal mit SIGSEGV.
Der erste Stack entsprach system06.

### system09 – Deckkraft der DRM-Ebenen

Im 4.9-Kernel legt `drivers/gpu/drm/msm/sde/sde_plane.c:4310` die
Eigenschaft `alpha` als Bereich von 0 bis 255 an. Der Hardware-Composer
multiplizierte die Deckkraft jeder Ebene mit 65535. Schon die erste
voll deckende Ebene überschreitet damit den Bereich. In
`drivers/gpu/drm/drm_atomic.c:1570` führt eine negative Prüfung durch
`drm_property_change_valid_get` zu EINVAL.

`patches/msm-alpha.patch` liest beim Einrichten jeder Ebene die
Bereichsgrenzen aus und verwendet bei exakt [0, 255] den kleineren
Faktor. Die Standardberechnung für 16 Bit bleibt erhalten. Der
Diagnosedienst erkennt diesen Pfad an `alpha8`. Im isolierten C++-Test
mit dem Ausdruck aus dem Patch stimmten alle 65536 Eingabestufen mit
den Erwartungen für beide Bereiche überein. Drei zusätzliche Tests
prüften fehlende, fehlerhafte und abweichende Bereichsangaben.

```sh
bash backport/build-android.sh --vendor-only
bash backport/test-vendor49.sh
python3 -B backport/system-ramdisk.py --system09
bash backport/test-system.sh --system09
```

Der Vergleich der neun lokalen VENDOR-Images bestätigte beide
Korrekturen im Composer von system09. minigbm und die kompilierte
SELinux-Richtlinie sind gegenüber system08 bytegleich. SHA-256 des
lokalen VENDOR-Images ist
`0b6579fb26d86bfff7dc79caf6a8f78d1190f147d72bde71611d93dad22de536`.
Heimdall bestätigte den Upload nur auf VENDOR. Die Bestätigung für den
Neustart blieb aus. Es gab keinen Readback. VBMETA blieb unverändert.

Die VM meldete nach rund 166 Sekunden den abgeschlossenen Start.
Dateisysteme, FBE, Benutzer 0, Keystore2 und aktiver Framebuffer bestanden
die Prüfungen. Die VM verwendet einen anderen Grafiktreiber. Der Test
auf dem zweiten SM-T540 blieb am Samsung-Logo. Die sechste automatische
TWRP-Kopie umfasste 13,49 bis 163,12 Sekunden nach Kernelstart. In diesem
Fenster gab es keinen SIGSEGV von SurfaceFlinger. Der Systemdienst fragte
150-mal vergeblich nach `SurfaceFlingerAIDL`, der erst nach der Rückkehr
aus `SurfaceFlinger::init()` registriert wird. Die 17 beendeten
`crash_dump`-Hilfsprozesse sind keine 17 nachgewiesenen Abstürze.
Die ersten Sekunden mit den Modusmeldungen fehlen im Ringpuffer.

Ein erneuter Start aus dem TWRP-Menü ohne Flashen mit anschließendem
direktem Wechsel in TWRP erfasste die Sekunden 2,07 bis 27,51. Die
Kennungen `sde_wb_skipped` und `alpha8` bestätigen beide Korrekturen.
Die vorherigen DRM- und Hotplug-Fehler blieben aus. Es gab keinen
SIGSEGV von SurfaceFlinger und keinen abgeschlossenen crash_dump.
Der Kernel meldete bei 6,662 s einen unzulässigen dynamischen
Moduswechsel während des ersten Bildes (`DMS is not supposed to be set
on first frame`) und danach `DSI display prepare failed, rc=-22`.
Das System wartete immer noch auf SurfaceFlingerAIDL. Der Benutzer sah
das Samsung-Logo mit einem sehr kurzen Flackern.

### system10 – erster Bildaufbau am DSI-Panel

BOOT-Test mit unverändertem VENDOR aus system09. In
`drivers/gpu/drm/msm/dsi-staging/dsi_drm.c` konnte gerade das noch
aktive Bootlogo die Anforderung für einen dynamischen Moduswechsel
auslösen. In `dsi_display.c` lehnte `dsi_display_prepare` diesen
Zustand ab und verließ die Funktion mit gehaltenem `display_lock`.
`patches/dsi-first-frame.patch` lässt einen dynamischen Moduswechsel
erst nach der Logoübergabe und bei unverändertem Aktivzustand zu.
Der Fehlerpfad nutzt den vorhandenen Ausgang mit `mutex_unlock`.
Die Prüfung auf einen unzulässigen Wechsel bleibt erhalten.

```sh
bash backport/build.sh system10
python3 -B backport/pack-recovery.py --system10
(cd work/los-system49/system10 && sha256sum -c SHA256SUMS)
```

Der Bau verwendet einen separaten Ausgabeordner. Die Originaldateien
des DSI-Treibers werden nach dem Bau wiederhergestellt. Der Vergleich
mit dem lokalen Rückfall-BOOT aus system01 bestätigt identische
Ramdisk, DTB und Hardware-Einstellungen. Nur die Versionskennung
unterscheidet sich in der Kernelkonfiguration. Der Bau meldete ein
fehlendes `arch/arm64/boot/dts/` im Ausgabeordner. Der Packer hängt
den geprüften T540-Gerätebaum separat an. Erneutes Entpacken bestätigte
dieselben 364437 DTB-Bytes wie bei system01. Die isolierte Bedingung
bestand alle 32 Kombinationen der fünf Eingangsmerkmale. Die VM
verwendet einen anderen Kernel und kann diesen DSI-Pfad nicht prüfen.

SHA-256 des lokalen 64-MiB-BOOT-Images ist
`03a3d17336fe7352f9a1662db86b63061594652431c3239f3df8be40af20d7cd`.
Heimdall bestätigte den Upload ausschließlich auf BOOT. Die
Neustartbestätigung blieb aus. Es gab keinen Readback. VBMETA und
RECOVERY blieben unverändert.

Der achte automatische TWRP-Abruf erfasste die Sekunden 2,68 bis
40,48 des system10-Starts. Das Panel war aktiv. Keine DMS-Ablehnung,
kein SIGSEGV von SurfaceFlinger und keine vergebliche Anfrage nach
SurfaceFlingerAIDL im Zeitfenster. Android meldete nach 23,85 Sekunden
`sys.boot_completed=1`. Das Bild blieb schwarz. 13-mal verweigerte
SELinux dem Composer bei der Übergabe der minigbm-Metadaten über Binder
den Lese- und Schreibzugriff. Dazu passten 13 fehlgeschlagene Transfers.

### system11 – erstes sichtbares LineageOS 24 auf dem zweiten SM-T540

Der Composer erhält in `backport/sepolicy/graphics49.te` für die bereits
geöffneten `hal_graphics_allocator_default_tmpfs:file`-Deskriptoren
die Rechte `read write getattr map`. Die reservierte Region wird im
minigbm-Mapper gemeinsam abgebildet. Keine Freigabe für `open`, `execute`
oder `untrusted_app`. Die Prüfung der kompilierten Richtlinie und der
Grafikprogramme im VENDOR-Image bestätigte die Änderung bei gleich
gebliebenem Composer, minigbm und Diagnoseprogramm. Die bestehenden
userdebug-Domänen `su` und `backuptool` bleiben permissiv.

Verwendete Befehle mit dem Quellstand von system11

```sh
bash backport/build-android.sh --vendor-only
bash backport/test-vendor49.sh
python3 -B backport/system-ramdisk.py --system11
bash backport/test-system.sh --system11
```

In der GKI-6.18-VM bestanden Mounts, Verschlüsselung, Benutzer 0,
Keystore2 und aktiver Framebuffer. Android meldete den abgeschlossenen
Start nach 170 Sekunden. Auf dem Tablet bestätigte Heimdall den Upload
nur auf VENDOR. Die Neustartbestätigung blieb aus. Kein Readback.
Der Benutzer bestätigte die Bootanimation und den Willkommensbildschirm.
Das Bild stand im Hochformat mit USB oben. Die Start-Schaltfläche
reagierte zunächst weder direkt noch am gegenüberliegenden Punkt.
Das Batteriesymbol zeigte ein Fragezeichen. Beim erneuten Versuch
reagierte die jeweils gegenüberliegende Stelle auf Berührung.

Der neunte automatische TWRP-Abruf und der anschließende Bytevergleich
bestätigten eine Aufnahme der Sekunden 147,93 bis 352,53. Keine
Ablehnung für Grafikmetadaten und kein SIGSEGV von SurfaceFlinger in
diesem Fenster. Der FTS-Treiber meldete 44 Berührungen und 44
Loslassereignisse. Bei rund 205,8 Sekunden wurde Zygote beendet.
Die Bootanimation lief erneut und Android meldete bei 221,24 Sekunden
den abgeschlossenen Start. Die Kernelzeit lief weiter. Ursache des
Neustarts des Android-Frameworks offen. Der Puffer beginnt zu spät
für die Zeitmessung des ersten Starts.

Lokaler Rückfallstand in `work/los-system49/confirmed-welcome-system11/`
mit erfolgreich geprüfter `SHA256SUMS`. SYSTEM und PRODUCT stammen aus
system01, BOOT aus system10 und VENDOR aus system11. Es sind lokale
Buildprodukte ohne Kopie von USERDATA, CACHE, RECOVERY oder VBMETA.
Die SHA-256 von VENDOR lautet
`d220d1398c8c2db31af0d7f5502b574832d81b57fb6883a7562923291c135ca6`.
Das Testsystem nutzt weiterhin ANGLE und SwiftShader. Eine sichtbare
Oberfläche belegt keine Adreno-Beschleunigung.

### Vergleich mit dem Galaxy Tab S5e

Das [LOS-24-Manifest](https://github.com/anton-scholten/lineageos-galaxy-tab-s5e/blob/57e82cfed7d5597e005b660962e51c2c22c1620f/local_manifests/24/caf-sdm845.xml#L47-L75)
bindet Display, Audio und Medien aus `lineage-23.2-caf-sdm845` ein
und stellt den Soong-Namensraum wieder her. SDM845 benennt hier die
gemeinsame Qualcomm-Quellfamilie. Der [S5e-Gerätebaum](https://github.com/anton-scholten/android_device_samsung_gts4lv-common/blob/e675b4e83eb351e55f3061e2d154bb196ecd4314/gts4lv.mk#L120-L137)
wählt Composer 2.3, `hwcomposer.qcom`, `gralloc.sdm710`, Mapper 2.0,
QTI-Allocator und den alten Gralloc-Pfad. Er aktiviert außerdem
[Legacy-ION](https://github.com/anton-scholten/android_device_samsung_gts4lv-common/blob/e675b4e83eb351e55f3061e2d154bb196ecd4314/gts4lv.mk#L193-L196).
Der CAF-Code trennt [DSI und virtuelle Ausgänge](https://github.com/LineageOS/android_hardware_qcom_display/blob/601faec098fd0eb5ad98bc323d62e5479417f623/sdm/libs/core/drm/hw_info_drm.cpp#L718-L731)
und [skaliert die Deckkraft auf 255](https://github.com/LineageOS/android_hardware_qcom_display/blob/601faec098fd0eb5ad98bc323d62e5479417f623/sdm/libs/hwc2/hwc_layers.cpp#L432-L438).

Der T540-Port hat für die ersten Starts den generischen DRM-Composer
und minigbm aus dem VM-Aufbau verwendet. Die Anpassungen aus system08,
system09 und system11 beziehen sich auf diesen Aufbau. Die originale
T540-Firmware CWJ1 enthält u. a. `hwcomposer.sdm710.so`, `gralloc.sdm710.so`,
QTI-Mapper 2.0, SDM- und Adreno-Bibliotheken. Vor der Übernahme des
CAF-Pfads sind ABI, Abhängigkeiten, VINTF und Richtlinien mit den
T540-Bibliotheken zu prüfen. Das HX8279-Panel bleibt gerätespezifisch.

### system12 – Ausrichtung und Akkuanzeige

Im Hochformat mit USB oben reagierte die Eingabe in system11 an der
gegenüberliegenden Position. Der Android-17-Code prüft in
`SurfaceFlinger::getPhysicalDisplayOrientation` zunächst die Angabe des
HWC3-Dienstes. Der DRM-Composer meldet ohne Montageinformation die
Standardausrichtung. Der private VENDOR-Test setzt deshalb
`debug.sf.ignore_hwc_physical_display_orientation=true` und
`ro.surface_flinger.primary_display_orientation=ORIENTATION_180`.
Das Ziel ist Hochformat mit USB unten. Die Eingabe des
`sec_touchscreen` erhält keine zusätzliche Drehung.

Beim Start von system10 meldete der Kernel einen funktionierenden
SM5705 und der Health-Dienst `No battery devices found`. Im späten
system11-Fenster meldete Health 21-mal `battery none`, bei 126
verweigerten Zugriffen auf allgemeine sysfs-Dateien. Die Kontrolle
in TWRP bestätigte die physischen Pfade für `battery`, `ac` und `usb`
unter `/sys/devices/platform/soc/soc:battery/power_supply/`, einen
vorhandenen Akku und 100 Prozent. Die neue genfscon-Regel weist nur
diesem Unterbaum den Android-Typ `sysfs_batteryinfo` zu.
Keine Änderungen an Ladeparametern oder am Treiber.

```sh
bash backport/build-android.sh --vendor-only
bash backport/test-vendor49.sh
python3 -B backport/system-ramdisk.py --system12
bash backport/test-system.sh --system12
```

Die Prüfung im entpackten Image bestätigte die beiden Ausrichtungswerte
und die SELinux-Kontexte für sieben Dateien. Die Health-HAL hat darauf
`getattr open read`, kein `write` und weiterhin keinen allgemeinen
Lesezugriff auf Dateien des Typs `sysfs`. Die kompilierten Richtlinien
für die vorherigen zehn VENDOR-Stände bestanden ihre jeweiligen Tests.
Beim Vergleich von 207 regulären Dateien in system11 und system12
änderten sich die Richtlinie, die beiden Anzeigeeigenschaften und
Build-Metadaten. Die Grafikprogramme blieben gleich.

SHA-256 von VENDOR ist
`5818735a9af3af1cc8cbe55b5aa2cd7712636dd8e1db0071199f945a24d11566`.
Heimdall bestätigte den Upload ausschließlich auf VENDOR. Die
Neustartbestätigung fehlte. Kein Partitions-Readback. VBMETA blieb
unverändert. Der Benutzer bestätigte am Gerät die richtige Ausrichtung,
die Reaktion von „Start“ direkt unter dem Finger und einen Füllstand
anstelle des Fragezeichens. Die Genauigkeit des Werts und der Verlauf
beim Laden oder Entladen wurden noch nicht gemessen.

Der lokale Rückfallstand enthält die vier geprüften Images und ihre
Prüfsummen. Kein USERDATA-Abbild und keine Protokolle enthalten.

```sh
(cd work/los-system49/confirmed-touch-system12 && sha256sum -c SHA256SUMS)
```

In der separaten GKI-6.18-VM meldete system12 nach rund 167 Sekunden
den abgeschlossenen Start. Die Prüfungen für Mounts, Verschlüsselung,
Benutzer 0, Keystore2 und aktiven Framebuffer bestanden. Beim Vergleich
der beiden VM-Startseiten (1200 × 1920) war die Schnittmenge der
Vordergrundpixel geteilt durch ihre Vereinigung vor der Drehung 0 und
nach einer Drehung um 180° 0,99549. Als Vordergrund zählten Pixel,
deren Grünwert um mehr als 45 vom häufigsten Grünwert abwich.

### system13 – Adreno 615 auf dem zweiten SM-T540

Der [Grafikversuch](caf/README.md) verwendet Qualcomm HWC 2.3, ION und
die T540-Treiber aus CWJ1. Die Schnittstellenprüfung für Framework und HALs
bestand. Die Prüfung einschließlich des realen 4.9-Kernels scheitert an
der fehlenden Kernelversion in der Matrix für FCM 7.
Der separate [WLAN-Plan](WIFI.md) erfasst die noch fehlenden Komponenten.

Heimdall bestätigte für das zweite Gerät den Upload von SYSTEM, VENDOR
und BOOT. Die Neustartbestätigung fehlte. Kein Partitions-Readback.
PRODUCT, CACHE, USERDATA, RECOVERY und VBMETA blieben unverändert.

```
abe1d89adc5c2e3435ec3e413d43557387658f333378a302332908c6a8c24407  system.img
c770d415e629c6ccc507540ee9288ee42841375c4ed9296aea48b2d3f5e7020a  vendor.img
2308c28ca568c170458e0755b562268702932893599845ea4d53885f58aad694  boot.img
```

In den ersten 200 Sekunden der Beobachtung war kein verifizierbares
TWRP-Protokoll erreichbar. Android hatte auch in system12 keine laufende
ADB-Verbindung. Aus dem USB-Status lässt sich deshalb kein Startfehler
ableiten. Der erste Abruf in TWRP ist noch möglich, solange kein weiterer
Start das vorherige Protokoll überschreibt.

```sh
python3 -B backport/read-lastboot.py system13 --timeout 20
```

Der Benutzer bestätigte den Start von system13 und einen deutlich
flüssigeren Bildlauf. Eine Messung der Bildrate und eine Bestätigung der
Rendererkennung stehen aus. Der geprüfte lokale Rückfallstand unter
`work/los-system49/confirmed-setup-system13` enthält die drei übertragenen
Images und das unveränderte PRODUCT von system12.

Der system13-Kernel enthält `CONFIG_SND_SOC_CS35L41=y`. Die Android-
Konfiguration verwendet noch die Cuttlefish-Audiokonfiguration und
`audio.primary.default.so`. Die Lautsprecher des T540 sind damit
noch nicht als funktionierende Audioausgabe bestätigt.
