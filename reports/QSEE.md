# SM-T540 r03 – ACK 6.18.39 und Qualcomm TEE

Der Hardwaretest gilt für ein eigenständiges RAM-Diagnosesystem. Android, Keystore und eine Android-SELinux-Policy laufen darin nicht. Die Diagnose prüft den Enforcing-Schalter und bietet keine USB-Shell an. Sie verändert weder die QSEECom-Geräteliste noch den QSEECom-Treiber.

## Tatsächliche Starts

- Beim ersten BOOT-Test erschienen die beiden Übergabestreifen, danach blieb das Display schwarz. Kein bestätigter USB-Status.
- Beim zweiten BOOT-Test mit dem v50m-Gerätebaum, simplefb, einem CPU-Kern und deaktivierter eMMC erschien die Konsole. Der Host empfing über USB mit 480 Mbit/s die Kennung `T540-ACK618-QSEE-0x1400000-skipped`. Das Tablet meldete SMC ARM64, fehlende SHM-Bridge-Unterstützung und die Ablehnung durch die QSEECom-Geräteliste. Der Trace im GPU-Takttreiber verhinderte den anschließenden Start von /init nicht.
- SHA-256 des zweiten BOOT-Abbilds vor dem Transfer war `68d7d1e2480269def2474203d82f011fbce4f10bbf7acb8f79f599449224a082`. Es erfolgte kein Readback. Der private Nura-BOOT-Rückweg wurde lokal auf Dateigleichheit und AVB geprüft. Eine Wiederherstellung wurde nicht getestet.
- Beim dritten Start war das signierte ACK-Modul qcomtee geladen. Die USB-Kennung lautete `T540-ACK618-QSEE-0x1400000-skipped-no-qtee-na` bei 480 Mbit/s. Kein qcomtee-Plattformgerät, keine bestätigte QTEE-OBJREF-Schnittstelle und keine Firmwareversionsantwort über diesen Pfad. Der ACK legt bei -EIO des SMCInvoke-Tests kein Plattformgerät an. Auch eine fehlgeschlagene Registrierung ist möglich. Der Rückgabewert wurde nicht direkt gemessen. Die Stock-Konfiguration CONFIG_QCOM_SMCINVOKE=y allein reicht als Nachweis nicht aus.
- SHA-256 des dritten BOOT-Abbilds vor dem Transfer war `11a4337bf979ea53ef474e5adae30d266e8e66db81695450db4790d37b06267f`. Alle drei virtuellen Ladeoffsets und die lokale AVB-Prüfung bestanden. Ausschließlich BOOT wurde beschrieben.
- Der vierte Start ergänzt einen einmaligen Verzeichnisabruf für skeymast. Ergebnis über USB bei 480 Mbit/s war `T540-ACK618-QSEE-0x1400000-skipped-no-qtee-na-km-notfound`. Der ACK bildet QSEECOM_RESULT_FAILURE beim Lookup auf -ENOENT ab. Der Aufruf lieferte somit keine App-ID. Das lässt die Möglichkeit offen, dass das Laden erst später durch einen Client erfolgen muss. Ein Firmwarefehler lässt sich ebenfalls nicht ausschließen.
- SHA-256 vor dem Transfer war `6cd77eac352bfea086acbad63fa72707db33efc2a4f8b6e0b6cb9bb529781612`. Die lokale AVB-Prüfung und die drei virtuellen Ladeoffsets waren erfolgreich. Nur BOOT wurde übertragen, ohne Readback. Der folgende [Transporttest](Transport.md) ersetzt dieses Diagnose-BOOT. [Firmwarepfad und KeyMint-Tests](KeyMint.md).

## Schnittstellen

Die Stock-Bibliotheken für Keymaster 4.0 und Gatekeeper 1.0 referenzieren beide skeymast sowie die QSEECom-API. Das BL-Paket T540XXS4CWJ1 enthält die MDT und acht Segmente in NON-HLOS. Die Bibliothek nennt /dev/qseecom und /dev/ion. Stock sieht reentrante Verarbeitung vor. ACK 6.18 warnt bei unvollständigen oder auf Listener wartenden Aufrufen. Ein positiver Versionsabruf weist keine funktionsfähige TA-Kommunikation nach.

Der [Android-17-SecureMSM-Quellstand](https://github.com/MotorolaMobilityLLC/vendor-qcom-opensource-securemsm-kernel/tree/cfcbd3dd57d40fc42acaa945857cbeeba5fcd7d1) scheitert beim Kompilieren von qseecom/qseecom.o an linux/msm_ion.h. Weitere Abhängigkeiten fehlen ebenfalls. Die beiden ACK-Exporte für die App-Suche und den Aufruf stehen nicht in der geprüften GKI-6.18-Symbolliste. Die Verwendung des eigenen, aus Quellen gebauten Tablet-Kernels bleibt erforderlich.

Der im ACK vorhandene separate qcomtee-Treiber unterstützt Objektaufrufe und Rückrufe. Die dritte Diagnose baut ihn aus demselben Quellbaum und signiert ihn mit dem zum Kernel gehörenden Modulschlüssel. Die Firmwareversion kommt aus der Abfrage des Kernel-Treibers. Das Hilfsprogramm prüft zusätzlich TEE_IOC_VERSION auf QTEE und OBJREF. Eine Version 0.0.0 gilt als unbestätigt. Eine erfolgreiche Abfrage belegt weder einen skeymast-Loader noch ein Hardware-Schlüsselpaar.

## Reproduktion

Vorausgesetzt werden ein gebautes Tablet-Ziel, die lokalen Stock-Images, der Nura-Quellverlauf und ein aktuelles Android-NDK. Alle Befehle laufen im Gerätebaum. Der Build schreibt keine Partition.

```sh
./tablet/qsee/build.sh
python3 tablet/qsee/audit.py
python3 tablet/qsee/status.py
./vm/check-vintf.sh tablet
./vm/check-vintf.sh stock-hal-test
./vm/check-vintf.sh stock-hal-fcm7-test
```

Der USB-Test liefert 2 für das erste erreichte Diagnoseprofil ohne QTEE-Modul, 1 für den fehlenden QTEE-Nachweis und 0 bei erkannter QTEE-OBJREF-Schnittstelle mit Firmwareversion. Ein fehlgeschlagener, unbestimmter oder übersprungener zusätzlicher App-Test liefert 3. Keine dieser Meldungen belegt eine Schlüsseloperation. Die beiden letzten VINTF-Tests verwenden temporäre Kopien und sind negative Tests. Das Tablet-Profil selbst bleibt unverändert. Die reguläre Prüfung meldet COMPATIBLE. Mit den beiden Stock-HIDL-Deklarationen lehnt FCM 202604 beide Schnittstellen als veraltet ab. FCM 7 kennt die Dienste, hat aber keinen Kernel-Eintrag für 6.18. Ein manuell getrenntes Kernel-Level wird von assemble_vintf für FCM 7 untersagt. Ein isoliert bestandener checkvintf-Lauf mit einem solchen Manifest wäre daher kein gültiger Build.

Für den Tablet-Port fehlen eine unterstützte Verbindung zur Samsung-TA und passende HAL-Dienste für KeyMint und Gatekeeper. Die [LineageOS-Anforderungen](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#encryption) gelten weiterhin. Die Samsung-Ausnahme ist nicht nachgewiesen. Das Testprofil mit Software-KeyMint bleibt getrennt.
