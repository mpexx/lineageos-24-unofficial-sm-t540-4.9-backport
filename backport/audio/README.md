# system27 – ARM32-Audio auf dem SM-T540

Das Profil `audio32` ergänzt den Stand system26 nur während des Modulbaus.
Es erzeugt kein neues flashbares SYSTEM oder VENDOR. Auf dem Gerät bleibt
die bisherige Audio-Policy in Betrieb. Android-Apps verwenden weiterhin
die 64-Bit-Zygote. Der Kernel von system25 hat CONFIG_COMPAT=y.

## Voraussetzungen und Build

Die Voraussetzungen des [Sensorprofils](../peripherals/README.md) gelten
weiterhin. Der Build liest die HIDL-Implementierung mit git archive aus
[dem S5e-Gerätebaum](https://github.com/anton-scholten/android_device_samsung_gts4lv-common/tree/e675b4e83eb351e55f3061e2d154bb196ecd4314/audio/impl).
Der lokale Checkout liegt unter work/los-system49/device_samsung_gts4lv-common.
Die Samsung-Binärdateien stammen ausschließlich vom SM-T540 CWJ1.
Die Prüfsummen beziehen sich auf die Originaldateien vor dem Anpassen.

Vom Stammverzeichnis des Gerätebaums aus:

```sh
bash backport/caf/build-caf.sh audio32
bash backport/audio/check.sh
```

Der Android-Build installiert die Ergebnisse im lokalen Produktverzeichnis.
Vor einer späteren Image-Erstellung immer das gewünschte komplette Profil
neu bauen. Der Modulbau allein garantiert keine vollständige Laufzeit im
Android-Runtime-APEX.

## Prüfgrenzen

Der ARM32-Dienst nutzt die HIDL-6.0-Geräte- und Effektmodule. Der primäre
Treiber erhält den SONAME audio.primary.qcom.so. Zwei Bibliotheken für
SoundAlive und SamsungRec benötigen eine explizite Abhängigkeit von
libc++.so. Soong prüft weiterhin die ELF-Abhängigkeiten.

check.sh kontrolliert Architektur und exportierte Symbole und stellt die
Abhängigkeiten in einem neuen Arbeitsverzeichnis zusammen. Dort enthält
libtest den Linker, die Bibliotheken, den Dienst und t540-audio-probe.
Der Linker darf den Dienst für den Test nur mit --list untersuchen.
Der Testprozess lädt die primäre HAL mit RTLD_NOW und prüft HMI, Modul-ID
und Methodentabelle. Er ruft keine Hardwaremethode auf.

Das temporäre Verzeichnis bildet die Android-Linker-Namespaces des
Vendor-Dienstes nur teilweise ab. Für Audio im System fehlen noch die
Integration der Laufzeit ins Image, die HIDL-Manifeste, der Wechsel der
Audio-Policy, die gerätespezifische ACDB-Konfiguration und ein geprüfter
CS35L41-Schutzpfad. Keine Verstärkungswerte vom S5e übernehmen.

## Ergebnis auf dem zweiten SM-T540

Mit system25 auf BOOT und system26 auf VENDOR zweimal erfolgreich geprüft.
Der Linker konnte die Abhängigkeiten des Android-Audiodienstes auflösen.
Die Samsung-HAL wurde aus einem Testverzeichnis mit insgesamt 67 ARM32-Dateien
geladen und ihr HMI geprüft. Der Dienst wurde nicht gestartet. Es gab
keinen Wiedergabetest. Die Testdateien wurden vom Tablet entfernt.

Zur Wiederholung die aktuelle Transport-ID aus `adb devices -l` verwenden
und `bash backport/audio/test-device.sh TRANSPORT_ID` im Gerätebaum ausführen.

## system28c – vollständiger Android-Build

```sh
bash backport/caf/build-caf.sh audio-image
bash backport/caf/test.sh system28c
bash backport/caf/check-vintf.sh system28c
bash backport/audio/build-test.sh
```

Der letzte VINTF-Test meldet wegen Kernel 4.9 weiterhin INCOMPATIBLE.
Der getrennte HAL-Test bestand. Das Profil ergänzt system26 um die
ARM32-Laufzeit, die beiden HIDL-6.0-Factories, den Samsung-Treiber,
die sieben CWJ1-ACDB-Dateien unter etc/audconf/OPEN und die T540-Mixerpfade.
Im Gegensatz zum S5e mit vier Kanälen verwendet das T540 Left und Right.
Die drei Schutzdateien erhalten den Typ vendor_t540_amp_fw. Nur für diese
Dateien wird dem Kernel Lesezugriff hinzugefügt. SELinux bleibt Enforcing.

* system28 blieb in der Bootanimation. Der direkte VoIP-RX-Pfad mit
  Flags 0x8001 lieferte null Bytes pro Frame und audioserver brach ab.
* system28b entfernte diesen Ausgang und seine Verweise aus der S5e-Policy.
  Android startete vollständig. Beide Verstärker meldeten Fehler -13 beim
  Laden der Schutzfirmware. repack.sh dient nur dem damaligen Zwischenstand.
* system28c korrigiert die SELinux-Kennzeichnung. Auf dem zweiten SM-T540
  liefen SYSTEM aus system28, VENDOR aus system28c und BOOT aus system25.
  PRODUCT, RECOVERY, EFS, VBMETA und USERDATA wurden nicht geflasht.
  Beide Verstärker luden DSP-Firmware 400a4. Die EFS-Dateien waren nicht
  verfügbar. Der Kernel meldete für beide Kanäle Standardwerte 8580 und 23.
  Keine individuelle Werkskalibrierung nachgewiesen.

Der Testmixer setzt AMP PCM Gain auf 0 und Digital PCM Volume höchstens
auf 529 statt 817. Der Java-Test benutzt die bestehende Medienlautstärke,
48 kHz, Stereo und kurze Signale mit 1000 von 32767 PCM-Spitzenwert.
Die Modi silence und stereo bleiben unverändert. Der separate Vergleich
stereo12 verwendet 3981 statt 1000 als Spitzenwert (+12 dB). Für den Test mit
app_process das JAR in ein neues temporäres Verzeichnis kopieren, vor
dem Start schreibschützen und nach dem Test wieder entfernen. Vor der
Wiedergabe die Firmware beider Verstärker und den Stille-Test prüfen.
Die Treiber meldeten PMU, mute=0, mute=1 und PMD für 11-0041 und 11-0043.

Bei Medienlautstärke 8/15 waren weder stereo noch stereo12 hörbar.
AudioTrack meldete in beiden Fällen die internen Lautsprecher und keine
Pufferunterläufe. Das belegt keine Spannung am Lautsprecherausgang.
Die Samsung-Treiber des T540 und S5e markieren den Minimalwert von
AMP PCM Gain in den ALSA-Metadaten als stumm. Der 6.18-Treiber setzt
dieses Flag für dasselbe Registerfeld nicht. Die Wirkung von Stufe 0
auf dem Gerät ist damit offen. Die Originalmixer beider Modelle verwenden
bei aktiven Lautsprechern Stufe 17. Diese ist im Testimage gesperrt.

## system28d – privater Vergleich mit Stufe 1

Bei unverändertem Build-Ausgabeverzeichnis von system28c erzeugt
`bash backport/audio/repack-gain1.sh` eine separate VENDOR-Variante.
`bash backport/caf/test.sh system28d` prüft die gepackten Images.
Nur speaker, dual-spk und dual-dual-speaker ändern den Gain von 0 auf 1
für Left und Right. Digital PCM Volume bleibt bei 529. Der normale
Imagebau bleibt auf Stufe 0. Für den Vergleich zuerst silence und dann
stereo mit dem ursprünglichen Testpegel verwenden.

Auf dem Gerät blieb auch dieser Test ohne hörbaren Ton. Die HAL meldet
dual-speaker → dual-spk und low-latency-playback speaker. Der ACDB-Loader
meldet für ID 15 bei 48 kHz Fehler -19 bei AudProc vol und AFE. Die
Bedeutung für die Wiedergabe ist noch ungeklärt.

## system29 – privater BOOT-Test zu system28d

`bash backport/build.sh system29` und danach
`python3 -B backport/pack-recovery.py --system29` bauen den Diagnosekernel.
Bei der Freigabe liest der Codec-Treiber elf feste Register je Verstärker
per I²C. Die T540AMP-Zeilen für einen isolierten Stille-Test können per
Standardeingabe an `python3 backport/audio/check-snapshot.py` gehen.
Dies ist eine Momentaufnahme der Konfiguration. Sie misst weder die
Nutzdaten der TDM-Schnittstelle noch die Lautsprecherspannung.
Die zweite Diagnoseversion wiederholt die Messung nach 900 ms und
vergleicht die DAC-Quelle mit dem Regmap-Wert. Laut sdm660-common.c ist
11-0041 rechts (Slot 1) und 11-0043 links (Slot 0). Der Treiber erwartet
für den DSP-Ausgang 0x32. Eine Abweichung ist kein Grund, den DSP zu
umgehen oder den Gain zu erhöhen.

Auf dem zweiten SM-T540 beim Stille-Test zeigt system29 beim Freischalten
und nach etwa 900 ms für beide Verstärker cache=32 und dac=0. Global,
Boost und AMP sind aktiv, mute=0, gain=1, vol=6e0, rx=8/8, boot=1,
route=1, mbox=0. Das PLL-Unlock-Bit war nicht gesetzt. Ob der DSP bei
Stille absichtlich trennt, muss mit der gleichen Messung während des
ersten Tons geprüft werden. Keine Register zur Umgehung des Schutzes setzen.

Beim ersten Ton mit system29 wechselte der linke Chip nach 900 ms auf
0x32, der rechte blieb auf 0. Der Anwender hörte nichts. Diese Messung
enthielt keinen Messpunkt während des zweiten Tons.

## system30 – Vergleich der DSP-Telemetrie

Mit `bash backport/build.sh system30` und
`python3 -B backport/pack-recovery.py --system30` wird nur BOOT erstellt.
Das Profil ergänzt system29 um einen Messpunkt nach 1900 ms. Der Treiber
liest zusätzlich OUTPUT_POWER_SQ, I_PEAK, V_PEAK und CAL_STATUS. Weder
Kalibriermodus noch Rücksetzen der Spitzenwerte sind Teil des Versuchs.
Die Rohwerte sind firmwareabhängig. Ohne gültigen Skalennachweis ergibt
sich daraus keine absolute Ausgangsspannung oder Lautstärke.

Für genau einen isolierten Durchlauf die sechs T540AMP-Zeilen chronologisch
an `python3 backport/audio/check-snapshot.py silence` oder
`python3 backport/audio/check-snapshot.py stereo` übergeben. Im Stereotest
soll bei 900 ms links und bei 1900 ms rechts der DSP ausgewählt sein.
Ein Zeitversatz kann die Zuordnung verfälschen.

Auf dem zweiten SM-T540 lieferte system30 bei Stille an allen sechs
Messpunkten DAC=0. Bei stereo war nach 900 ms nur links, nach 1900 ms
nur rechts DAC=0x32. Beide Kanäle meldeten Gain 1, vol=0x6e0 und
CAL_STATUS=1. AudioTrack meldete beim Tonversuch keine Unterläufe.
Der Benutzer hörte keinen Ton. PSQ, IPK und VPK blieben durchgehend null.
Die XM-Offsets 0x90 bis 0x92 der CWJ1-WMFW passen relativ zu CAL_R
(Offset 6) zu den verwendeten Treiberadressen. cirrus_cal_v_status_store
lädt für die Spannungsprüfung über cirrus_cal_start die separate
Kalibrierkonfiguration. Diese wurde bei unseren Tests nicht aktiviert.
Aus Nullwerten im normalen Wiedergabemodus lässt sich daher keine
fehlende Ausgangsspannung ableiten.

## system28e – VENDOR mit Digitalwert 625 für system30

Aus dem unveränderten system28c-Build mit
`bash backport/audio/repack-gain1.sh system28e` erzeugen und mit
`bash backport/caf/test.sh system28e` prüfen. Der Pakettest verwendet
das unveränderte Referenz-BOOT aus system25. Auf dem Tablet nur VENDOR
ersetzt, der Diagnosekernel system30 blieb aktiv. Im Vergleich zu
system28d ändern sich nur die sechs aktiven Digitalwerte in speaker,
dual-spk und dual-dual-speaker von 529 auf 625. Die Registerprüfung
mit `check-snapshot.py silence system28e` und
`check-snapshot.py stereo system28e` bestätigte 0x740 und Gain 1.
Bei stereo12 mit Android 8/15 schalteten beide Ausgänge zeitlich passend
auf 0x32, ohne AudioTrack-Unterlauf. PSQ, IPK und VPK blieben bei null.

Der Benutzer hörte bei stereo12 mit system28e nichts. Der Vergleich
midband verwendet 1600 und 2400 Hz mit demselben Spitzenwert 3981 und
derselben Hüllkurve. Android AudioFlinger meldete bei 8/15 einen aktiven
Track mit −21 dB und keine Stummschaltung. Die Leistungsstatistik beider
Testpaare zeigte pro Ton acht 50-ms-Fenster mit einem Plateau von −45,4
dBFS über beide Kanäle. Beide DACs folgten dem jeweiligen Kanal. Die
DSP-Telemetrie blieb null. Das ist keine akustische Pegelmessung.
Beim wiederholten midband-Test war kein Ton hörbar.

### Lokaler, manuell gestarteter Hörtest

`bash backport/audio/listen/build.sh` baut eine separate APK ohne
Berechtigungen im ignorierten Arbeitsverzeichnis. Der lokale Schlüssel
ist temporär. Ein Neubau hat eine andere Signatur. Die APK ist kein Teil
des ROMs. Die App startet ohne Ton. Bei Medienlautstärke 8 von 15 und
internen Lautsprechern startet jeder Tipp einen einzelnen Durchlauf.
Die Schritte verwenden 3981, 7943 und 15849 als PCM-Spitzenwert.
Nur bei Stille die nächste Stufe wählen. Keine Mixeränderung.
Nach dem Test kann die App über Android deinstalliert werden.

Auf system28e war der lokale Hörtest ab +6 dB hörbar, auch +12 dB
blieb sehr leise. Die DSP-Werte PSQ, IPK und VPK blieben selbst bei
hörbarem Signal null und sind hier kein Kriterium für Stille.

## system28f – Lautsprecher mit 12 dB weniger Dämpfung

Wie system28e mit `bash backport/audio/repack-gain1.sh system28f` und
`bash backport/caf/test.sh system28f` bauen und prüfen. Die Prüfung
kontrolliert nun für beide Varianten auch die sechs Pfadzuordnungen.
Digitalwert 721 (Registerwert 0x7a0) bei analoger Stufe 1, für normale
Lautsprecherausgabe ebenso wie für die Test-App. Der erste App-Schritt
entspricht rechnerisch dem vorherigen +12-dB-Schritt. Keine Erhöhung
der Android-Medienlautstärke. Registertest mit system30 über
`python3 backport/audio/check-snapshot.py silence system28f`.

Auf system28f waren laut Hörtest alle drei Stufen hörbar, auch die
höchste blieb leise. Die App verlangt Stufe 8/15. Bei der späteren
ADB-Prüfung stand die Medienlautstärke auf 12/15. Vor dem Wechsel zu
system28g wurde sie über die Lautstärketasten auf 8/15 zurückgestellt.

## system28g – digitaler Samsung-Standardwert

`bash backport/audio/repack-gain1.sh system28g` und
`bash backport/caf/test.sh system28g`. Nur für die drei zuvor geprüften
Lautsprecherpfade steigt der Digitalwert von 721 auf 817. Das entspricht
dem Registerwert 0 für 0 dB. Der Mixerwert 0 wäre hingegen stumm.
Der analoge Gain bleibt auf Stufe 1, die Schutzfirmware unverändert.
Zum Vergleich mit Stufe 1 in der App beginnen. Der vorherige +12-dB-Test
ist rechnerisch etwa gleich laut. Keine Aussage über den Schalldruck.

Auf system28g erschienen die drei Teststufen subjektiv ähnlich laut.
AudioFlinger zeigte für beide Kanäle in den Tonfenstern −45,4 / −39,4 /
−33,4 dBFS. Der Nutzer meldete zu leise Videos auch bei maximaler
Medienlautstärke. Die Ursache hinter dem Audiomischer ist noch offen.

## system28h – analoger Vergleich

`bash backport/audio/repack-gain1.sh system28h` und
`bash backport/caf/test.sh system28h`. Nur die sechs aktiven
AMP-PCM-Gain-Einträge steigen von 1 auf 7. Samsungs Referenz ist 17.
Digitalwert 817, DSP und Schutzdateien unverändert. Mit system30
`python3 backport/audio/check-snapshot.py silence system28h` verwenden.
Für den Hörvergleich bei 8/15 mit der ersten Stufe und dem gleichen
Video beginnen. Bei Verzerrungen Wiedergabe beenden.

Auf system28h war das Video laut Rückmeldung lauter, aber bei maximaler
Lautstärke noch etwas zu leise. Kein hörbares Kratzen oder Verzerren.
Die ausgewerteten Kernelmeldungen enthielten keine Verstärkerwarnung.

## system28i – analoger Vergleich mit Stufe 10

`bash backport/audio/repack-gain1.sh system28i` und
`bash backport/caf/test.sh system28i`. Gegenüber system28h ändern sich
nur die sechs AMP-PCM-Gain-Einträge von 7 auf 10. Die digitale Stufe
bleibt bei 817. Die Mixer der Stände system28e bis system28h ließen sich
nach Anpassung der XML-Prüfung bytegleich reproduzieren. Mit system30
`python3 backport/audio/check-snapshot.py silence system28i` verwenden.

**Bestätigter Stand für die internen Lautsprecher:** Auf dem zweiten
SM-T540 mit system30 auf BOOT und system28i auf VENDOR bestätigte der
Nutzer beim erneuten Videotest ausreichende Lautstärke ohne hörbare
Verzerrungen. Beide CS35L41 meldeten im Stille-Test Gain 10 und den
Digitalregisterwert 0 (Mixer 817). Beide luden die Schutzfirmware 400a4.
Der Registerprüfer liest Gain und Mute entsprechend dem Kernel-Log dezimal.
Stufe 10 für die weitere Integration beibehalten. Das Ergebnis gilt für
diese Testkombination mit Samsung-Standardkalibrierung. Die Übernahme in
den regulären Imagebau und ein Test ohne Diagnosekernel stehen noch aus.
