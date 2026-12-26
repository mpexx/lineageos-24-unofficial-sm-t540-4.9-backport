# Samsung-Firmware und KeyMint unter Android 17

Der neuere Stand einschließlich der ASN.1-Korrektur und USB-Neustarts ist in [Samsung-Keymaster.md](Samsung-Keymaster.md) dokumentiert.

SM-T540 Wi-Fi r03, LineageOS 24.0, android17-6.18, en-US. Laborstand. Hardware-KeyMint und Gatekeeper sind offen. Die Ergebnisse zu Firmware, ELF-Dateien und VINTF prüfen unterschiedliche Voraussetzungen. Keines dieser Ergebnisse belegt einen funktionierenden TEE-Schlüssel.

Die folgenden Ergebnisse beschreiben den Ausgangsstand. Der [Transporttest](Transport.md) ergänzt das Laden der Anwendung und die Android-Schnittstelle.

## Vom BOOT-Test zur Firmwarepartition

Der [vierte RAM-Test](QSEE.md) erreichte die Qualcomm-Firmware mit QSEECom 0x1400000. Die Suche nach skeymast lieferte keine App-ID. Das signierte Modul im Diagnoseprofil prüft r03 und deaktivierte eMMC. Es ruft einmal die vorhandene ACK-Suchfunktion auf. Es gibt keine Benutzerschnittstelle, keinen Ladevorgang, keine Schlüsselanfrage und keinen Zugriff auf RPMB. Der ACK registriert den regulären QSEECom-Treiber auf diesem Board weiterhin nicht. Die Plattformliste bleibt unverändert. Die verwendete Suchfunktion fehlt in der geprüften GKI-Symbolliste. Das Modul gehört ausschließlich zum Diagnose-BOOT.

Samsungs libkeymaster_helper.so und gatekeeper.mdfpp.so nennen beide `/vendor/firmware_mnt/image/` und `skeymast`. Das lokale BL-Archiv T540XXS4CWJ1 liefert NON-HLOS.bin. Der Test prüft SHA-256 und liest die MDT und alle acht Segmente mit mtools. Das belegt die Lesbarkeit der Dateien im Archiv. Die Signaturprüfung durch die Firmware steht aus.

Das Tablet-Profil verwendet den vorhandenen LineageOS-Mountpoint `vendor_firmware_mnt_mountpoint` aus hardware/qcom-caf/common. fs_mgr soll APNHLOS schreibgeschützt mit nosuid, nodev, noexec und eigenem SELinux-Kontext einbinden. Der Test fügt eine Kopie auf der temporären virtuellen GPT hinzu. Das FAT16-Volume meldet 225280 Sektoren, die PIT gibt 196608 Sektoren à 512 Bytes vor. Der Test begrenzt die Partition auf die PIT-Größe und ergänzt die 64844800 Bytes des Images bis dahin mit Nullen. Der FAT-Header bleibt unverändert. Im isolierten ARM64-Lesetest wurde die Kopie als schreibgeschütztes VirtIO-Gerät eingebunden. Der ACK konnte die neun Dateien unter dem Samsung-Pfad lesen. Alle SHA-256-Werte stimmten mit den Ergebnissen auf dem Host überein. Dieser Test prüft den Kernel und die Daten, die Android-SEPolicy wird erst im separaten Systemstart geprüft. Kein Reparaturversuch, keine Formatierung und kein Flash dieser Partition.

## Android 17 und die Benutzerbibliotheken

Im lokalen Android-17-Quellbaum ruft `system/security/keystore2/src/globals.rs` bei fehlender nativer KeyMint-Instanz den Kompatibilitätsdienst in `km_compat/km_compat_service.cpp` auf. Dieser registriert `android.security.compat` und benötigt für das TEE einen tatsächlich verfügbaren Hardwareanbieter. Der Samsung-Client verwendet Keymaster 4.0 über HIDL. Er darf nicht als aktuelle native AIDL-Implementierung deklariert werden.

Der isolierte Test kombiniert neun über SHA-256 geprüfte CWJ1-Dateien mit 16 aus dem Android-17-Baum gebauten ARM64-Vendor-Komponenten. Dazu gehören die aktuelle libkeymaster4 und der Gatekeeper-Host. In Arbeitskopien von libkeymaster_helper und gatekeeper.mdfpp wird der BoringSSL-Import sk_delete in OPENSSL_sk_delete umbenannt. Die Originaldateien bleiben unverändert. Ein passender Symbolname und eine passende Signatur reichen für eine Freigabe nicht aus. Das Verhalten der Bibliotheken muss auf Hardware geprüft werden.

Alle 25 Dateien bestehen check_elf_file. Eine separate ARM64-VM mit einer einzigen schreibgeschützten Firmwarekopie prüft mit Bionic die Abhängigkeiten von qseecomd, Keymaster und Gatekeeper per linker64 --list. Sie lädt sieben Bibliotheken mit RTLD_NOW und prüft je einen Einstiegspunkt, darunter addKeyMintDeviceService. Der Test trennt Vendor- und Systempfade mit einer eigenen Linker-Konfiguration und begrenzt direkte Systemimporte der Vendor-Dateien auf die LLNDK-Liste. Er startet keine HAL, registriert keinen Binder-Dienst und emuliert keine TrustZone. Das Tablet-Produkt enthält weder dieses Laborpaket noch den Software-KeyMint des separaten Speichertests.

## Android-Start in QEMU

Der erste Versuch mit der neuen fstab scheiterte am SELinux-Recht relabelfrom. Die gerätespezifischen Regeln orientieren sich an device/qcom/sepolicy_vndr/sm8450/generic/vendor/common/init.te. Sie betreffen die Dateisystemklasse des Firmwarekontexts. Es wurde keine Ausnahme für den Zugriff auf Schlüssel oder für ptrace hinzugefügt.

Beim [erneut gebauten Tablet-Profil](SHA256SUMS-tablet-firmware) bestanden die Neverallow-Prüfung, AVB und die SHA-256-Verity-Tabellen für system, product und vendor. Die VBMeta-Flags sind null. Android mountete /metadata, /vendor/firmware_mnt und /data erfolgreich. Das serielle Protokoll enthält keine weitere Ablehnung für den Firmwaretyp. Andere Ablehnungen bleiben sichtbar, insbesondere für kdevtmpfs und für den ptrace-Versuch von crash_dump64 auf keystore2. SELinux bleibt Enforcing.

**Der vollständige Starttest schlägt weiterhin fehl.** Im Tablet-Profil ohne TEE-Anbieter brach keystore2 fünfmal mit SIGABRT ab. Die VM startete nach rund 26,7 Sekunden in Richtung Bootloader neu. Die genaue Abbruchstelle wurde mit diesem Test nicht ermittelt. Es gibt keinen erfolgreichen Binder-Test, keinen Nachweis für hardwaregestützte FBE und keine grafische Sitzung in diesem Profil. Der bestehende [Konflikt mit der Cache-Nutzung durch TWRP](Storage.md) bleibt vor einem Android-Flash zu lösen. Auf dem physischen Tablet läuft ausschließlich das Diagnoseprofil.

## VINTF

| Profil | Ergebnis von checkvintf |
| --- | --- |
| tablet | COMPATIBLE ohne die beiden Stock-HALs |
| stock-hal-test | INCOMPATIBLE. FCM 202604 lehnt Keymaster 4.0 und Gatekeeper 1.0 ab |
| stock-hal-fcm7-test | INCOMPATIBLE. Das ältere Framework-Level 7 kennt die Dienste, aber keinen entsprechenden 6.18-Kernel |
| stock-hal-fcm7-gki-test | COMPATIBLE im Vergleich mit dem Google-Referenzkernel 6.18.16-android17-1-gb61cd7ae4209-ab15097451-4k |

Für den letzten Versuch liest checkvintf die Kernelstufe 202604 aus der Versionskennung des echten Referenz-GKI und warnt über die abweichende Stufe 7 im temporären Manifest. Die Konfiguration stammt aus dessen IKCONFIG. Das ist ein Vergleich der [VINTF-Regeln](https://source.android.com/docs/core/architecture/vintf/match-rules). Die Referenz wurde auf dem Tablet nicht gebootet. Der selbst gebaute ACK 6.18.39 behält seine eigene Kennung und seine Konfiguration. Die Produktmatrix bleibt unverändert.

## Reproduktion im Gerätebaum

Lokale Voraussetzungen ergänzend zur README sind das CWJ1-BL-Archiv, das extrahierte vendor.img, mtools, lz4, debugfs, LLVM, Android-NDK und die Android-17-Quellen mit dem GKI-Prebuilt. Den zurzeit fehlschlagenden Systemstart und die beiden erwarteten negativen VINTF-Prüfungen einzeln ausführen und die jeweilige Meldung prüfen.

```sh
./build.sh
./test-android.sh
./test-disk.sh
python3 tablet/qsee/audit.py
./tablet/keymint/build.sh
python3 tablet/keymint/stage.py
python3 tablet/keymint/load-test.py
./vm/check-vintf.sh tablet
./vm/check-vintf.sh stock-hal-test
./vm/check-vintf.sh stock-hal-fcm7-test
./vm/check-vintf.sh stock-hal-fcm7-gki-test
```

## Offene Nachweise

Erforderlich sind ein unterstützter Ladepfad für die signierte TA, die Listener und Rückrufe der verwendeten QSEECom-Version, eine kompatible Speicherübergabe und eine zulässige HAL-Integration. Die alte Bibliothek erwartet /dev/ion und /dev/qseecom. Der bestehende ACK deckt diese Schnittstellen nicht ab. Das separate QTEE-Objektprotokoll wurde auf r03 nicht bestätigt. Erst mit funktionierendem Transport sind Registrierung, TEE-Hardwareinformationen, Schlüsselerzeugung, Signaturprüfung, Gatekeeper, FBE nach Kaltstart sowie VTS und CTS aussagekräftig. Die [LineageOS-Anforderungen](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#encryption) bleiben Freigabekriterien. Eine gerätespezifische Ausnahme ist nicht belegt.
