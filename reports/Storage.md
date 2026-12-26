# Speicher und Keystore auf dem SM-T540 r03

LineageOS 24.0, Android 17, ACK 6.18.39, userdebug, en-US. Laborversuch in QEMU mit dem Tablet-Kernel. Die grafische VM verwendet weiterhin ihr eigenes Profil.

## Partitionen

Die Samsung-PIT bleibt unverändert. check.py prüft die Größen der vier Android-Images, VBMETA (128 KiB), CACHE (400 MiB) und USERDATA (Rest des Mediums). Eine METADATA-Partition fehlt. Im Versuch dient CACHE als /metadata. Die vorhandene TWRP-Recovery führt diese Partition als /cache. **Ein Cache-Wipe würde Android-Metadaten löschen.** Vor einem Hardwareeinsatz müssen Recovery, Updatepfad und Speicherzuordnung zusammenpassen.

Das frühe init mountet /metadata. Das gerätespezifische init startet vold und ruft mount_all für beide Phasen auf. USERDATA wird als /data mit ext4, Quota und FBE v2 eingebunden. Die fstab erlaubt kein automatisches Formatieren. test-disk.sh initialisiert ausschließlich eine neue temporäre Datei mit 6 GiB Test-USERDATA und separatem CACHE. Ein zweiter Start mit erhaltenen Schlüsseln ist damit nicht geprüft.

## Integrität

Der Einstieg übergibt aus den Bootloader-Angaben nur die geprüften Felder für Größe, Algorithmus und Digest von VBMeta. Bei fehlenden oder widersprüchlichen Angaben stoppt dieser Android-Startpfad vor dem Kernel. In QEMU liefert der Test die Werte aus dem lokal signierten Image. Die Übergabe durch den Samsung-Bootloader ist offen. Der lokale Schlüssel belegt keine Vertrauenskette auf dem Gerät.

BOOT wird mit SHA-256 geprüft, SYSTEM, PRODUCT und VENDOR haben SHA-256-Hashbäume. Die [LineageOS-Geräteanforderungen](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#verity) für SYSTEM bei userdebug sind damit nicht erfüllt. Die Integritätsprüfung bleibt aktiv.

## Abgrenzung der Ziele

Das Profil lineage_gtactivexlwifi_storage verwendet den Software-KeyMint aus AOSP und den Test-Gatekeeper für eine isolierte VM. vold meldet bei der Anforderung von Rollback-Schutz Fehler -67 und verwendet Schlüssel ohne diese Eigenschaft. Diese Images unter work/storage-test gehören ausschließlich auf die virtuelle Testplatte. Die Testkonsole steht nur über deren virtuelle UART zur Verfügung.

Das Tablet-Profil unter work/android enthält diese Testdienste nicht. In der Stock-Firmware sind Keymaster 4.0, Gatekeeper und QSEECom vorhanden. Im ACK-Quellbaum unterstützt drivers/firmware/qcom/qcom_scm.c weder samsung,gtactivexlwifi noch qcom,sdm670 in seiner QSEECOM-Geräteliste. Der Treiber unterstützt keine reentranten Aufrufe. qcom_qseecom.c registriert nur uefisecapp. Ein kompatibler Weg zu den hardwaregebundenen Sicherheitsdiensten und eine Prüfung auf dem Tablet stehen aus. VINTF-Kompatibilität allein weist diese Funktionen nicht nach.

## Reproduktion im Gerätebaum

```sh
cc -Wall -Wextra -Werror tablet/test-avb.c -o /tmp/t540-test-avb
/tmp/t540-test-avb
./build.sh storage
./test-android.sh
./test-disk.sh storage
```

Der C-Test prüft unter anderem die Zurückweisung doppelter und abgeschnittener Felder. Der QEMU-Test verwendet den gleichen AVB-Parser wie der r03-Einstieg. Er prüft die eingebettete Ramdisk, synthetische Blockgeräte und einen Start mit frischen Dateisystemen. Der tatsächliche Samsung-Bootloader und die eMMC werden dabei nicht ausgeführt.

| Prüfpunkt im Speicherprofil | Ergebnis |
|---|---|
| checkvintf mit Kernel und APEX | COMPATIBLE |
| AVB und Verity | Erfolg, SHA-256-Tabellen für alle drei Dateisysteme |
| /metadata und /data | Beide ext4-Mounts erfolgreich |
| keystore2 | Ein Start, keine Wiederholung im 65-Sekunden-Test |
| vdc cryptfs enablefilecrypto und init_user0 | Beide mit Status 0 beendet |
| Konsole nach 42 Sekunden Hostzeit | Enforcing, keystore2 running, Binder-Dienst gefunden |
| Vollständiger Start | sys.boot_completed zu diesem Zeitpunkt leer |

Die [Prüfsummen des Speicherprofils](SHA256SUMS-storage-test) sind vom Hardwareprofil getrennt. Das reguläre Ziel wird mit ./build.sh, ./test-android.sh und ./test-disk.sh geprüft. Der letzte Schritt muss bei einem Keystore-Absturz einen Fehler liefern.

## Gegenprobe mit dem Tablet-Profil

Der [Tablet-Build](SHA256SUMS-tablet-storage) bestand die VINTF- und AVB-Prüfungen. Der separate Test in QEMU erreichte /metadata nach 0,80 Sekunden und /data nach 6,21 Sekunden. Ohne Keymaster oder KeyMint folgte der erste SIGABRT von keystore2 nach 6,50 Sekunden. Android forderte nach 26,40 Sekunden den Neustart zum Bootloader an. test-disk.sh lieferte wie vorgesehen Status 1. Das angeschlossene Tablet wurde nicht beschrieben.
