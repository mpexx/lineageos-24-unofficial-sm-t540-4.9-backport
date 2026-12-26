# SM-T540 r03 mit Android Common Kernel 6.18

Der Tablet-Port baut den Kernel und beide Gerätetreiber aus Quellcode. Er ist ein Non-GKI-Laborziel. Für die spätere Trennung von System und Treibern werden dieselben Treiber auch als externe Module gegen saubere Kernelbäume gebaut. Die Modulprüfungen installieren nichts auf dem Host oder Tablet.

## Tablet

Im [Gerätebaum](../README.md) mit den dort genannten Voraussetzungen ausführen.

```sh
./build.sh
./test-android.sh
./test-disk.sh
```

Der Kernel wird bei jedem Build über Kbuild aktualisiert. Der Quellstand ist [android17-6.18, 2f3e3820](https://android.googlesource.com/kernel/common/+/2f3e382098ef130bec6414b2defdd53252d32848). Die Tablet-Konfiguration basiert auf der mit 6.18 geprüften SDM670-Konfiguration des VM-Versuchs. check.py prüft die für Android und die Hardware benötigten Optionen. Der Arbeitsordner work/tablet618 ist getrennt von work/ack618 und vom früheren work/linux.

Das Skript board.sh extrahiert aus dem geprüften Nura-Archiv nur die DTS-Includes und DT-Bindings für die bekannte r03-Speicherbelegung und die zusätzlichen Subsysteme. ACK fehlen unter anderem die passenden Definitionen für Wi-Fi, ADSP und Audio. Der Hashvergleich schützt vor unbeabsichtigten Änderungen am eingebetteten Gerätebaum. Der unveränderte äußere Samsung-DTB dient dem Bootloader. Beim inneren ARM64-Image ist TEXT_OFFSET jetzt null. Der Einstieg verschiebt es auf die nächste niedrigere 2-MiB-Grenze. Das äußere Ladeformat bleibt erhalten.

## Treiberschnittstellen

Der Patch wird nur auf die Arbeitskopien der beiden Treiber angewendet. Der Linux-Port bleibt unverändert.

| Ursprünglicher Import | Ersatz |
|---|---|
| devm_of_icc_bulk_get | devm_of_icc_get pro Pfad für mdp0-mem und mdp1-mem mit verwalteter Lebensdauer und Fehlerweitergabe |
| icc_bulk_set_bw | icc_set_bw pro Pfad mit unveränderten Bandbreiten und Abbruch beim ersten Fehler |
| of_node_put | fwnode_find_reference, i2c_get_adapter_by_fwnode und fwnode_handle_put für bias-bus und charger-bus |

Beide Treiber geben die Firmware-Referenz auch bei verzögerter I²C-Erkennung frei. Die Adapterreferenz wird weiterhin per i2c_put_adapter freigegeben.

## Separater KMI-Test

Nach dem Tablet-Build im Gerätebaum ausführen. Die Tests benötigen unter anderem pahole, kmod, LLVM, QEMU, die lokalen Android-Prebuilts und die statische ARM64-BusyBox.

```sh
./ack/kmi.sh
./ack/reference.sh
```

kmi.sh baut einen zweiten Kernel mit gki_defconfig und die Treiber als separate Module. check-kmi.py prüft die tatsächlichen ELF-Importe einschließlich der Versionssymbole gegen die [KMI-Symbollisten](https://source.android.com/docs/core/architecture/kernel/abi-monitor) des ACK und gegen die 6.18-Liste der Plattform. Prüfsignaturen für den lokalen Kernel verwenden ausschließlich den lokal von Kbuild generierten Schlüssel. Der Ladetest verwendet eine leere QEMU-Maschine ohne Datenträger und Netzwerk.

reference.sh prüft den mit der Plattform gelieferten unveränderten 4-KiB-Kernel 6.18.16 mit passend neu übersetzten Modulen. Er verwendet den [passenden ACK-Stand](https://android.googlesource.com/kernel/common/+/b61cd7ae42094609ac6e6f1b8b06842638696906) und Android Clang r584948b. Der Referenzkernel dient nur dem Test und ist in keinem Tablet-Image enthalten. Ein erfolgreicher Modulstart registriert die Treiber. QEMU emuliert weder die Panel-Elektronik noch die Touch- und Ladecontroller des SM-T540.
