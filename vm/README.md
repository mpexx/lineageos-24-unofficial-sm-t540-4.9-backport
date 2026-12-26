# ARM64-VM für den SM-T540-Port

**Ausschließlich für QEMU. Keine Flashfreigabe.** Dieses Produkt verwendet Software-KeyMint, Software-Gatekeeper, VirtIO, einen virtuellen Sicherheitspatchstand und SwiftShader. Es prüft weder den Samsung-Bootloader noch das Panel oder den Touchcontroller des Tablets.

## Nachbauen

Voraussetzungen aus dem [Gerätebaum](../README.md) sowie Python 3, sfdisk, mkfs.ext4, avbtool, simg2img und QEMU mit virtueller GPU. Getestet mit QEMU 11.1.4 und dem dazugehörigen Arch-Modul qemu-hw-display-virtio-gpu 11.1.4-1. Bei lokaler Installation des Moduls liegt hw-display-virtio-gpu.so unter work/vm/usr/lib/qemu/. Die Umgebungsvariablen QEMU und QEMU_MODULE_DIR können diese Pfade ersetzen.

Die VM nutzt work/vm/images und einen eigenen Kernel unter work/obj618. Der Android-Zwischenordner unter out/target/product wird beim Produktwechsel neu befüllt. Im Gerätebaum ausführen.

```sh
./vm/kernel.sh
./vm/build.sh
./vm/prepare.sh
./vm/run.py --seconds 1800
```

Der erste Aufruf baut [Android Common Kernel 6.18.39](https://android.googlesource.com/kernel/common/+/2f3e382098ef130bec6414b2defdd53252d32848) mit einer aus dem Nura-Port abgeleiteten Konfiguration. Die kompakte defconfig wurde durch erneutes olddefconfig mit identischem Ergebnis geprüft. Die T540-Treiber entstehen separat als Kernelmodule für einen Kompilierungstest. Die VM verwendet VirtIO und lädt die Tablet-Module nicht.

Während des VM-Builds gibt Minigbm die DRM-Master-Rolle nach dem Öffnen des primären Geräts an den Composer ab. Der kleine Patch wird vor dem Kompilieren angewendet und beim Verlassen des Build-Schritts rückgängig gemacht. Keine parallelen Plattform-Builds im selben Checkout ausführen. Die Android-Frameworkquellen bleiben unverändert.

Der Build prüft die VINTF-Matrizen mit checkvintf, apexd_host und der 6.18-Konfiguration. Die virtuelle Platte enthält eine zusätzliche metadata-Partition für aconfigd. Diese fehlt im bekannten Samsung-Layout. Vor einem Hardwareport ist die Ablage separat zu lösen.
Die Vorbereitung prüft SHA-256 und AVB und erzeugt eine virtuelle GPT mit leerem ext4-USERDATA. QEMU verwendet eine flüchtige Kopie ohne Netzwerk. Kernel und Ramdisk werden direkt übergeben. Android prüft die Systempartitionen mit dm-verity. Der direkte Kernelstart prüft die Signaturkette des Geräts nicht.

Das serielle Protokoll liegt in work/vm/boot.log. QMP speichert alle fünf Sekunden das angezeigte Bild in work/vm/screen.ppm. Für ein Fenster kann QEMU mit passendem Anzeigemodul über --display gtk gestartet werden. Nur eine Instanz pro Arbeitsordner betreiben.

## Diagnose

Die lokale VM-Konsole startet die Android-Shell als UID 2000. Während der Laufzeit in einem zweiten Terminal im Gerätebaum ausführen und die Ausgabe in boot.log prüfen.

```sh
printf '%s\n' 'getenforce; getprop ro.product.locale; getprop sys.boot_completed' >work/vm/console.in
tail -f work/vm/boot.log
```

Mit `touch work/vm/stop` den Test vorzeitig beenden. Die Änderungen an USERDATA verfallen beim Beenden.

## SELinux und APEX

Beim Wechsel des Mount-Namespace unter Linux 7.3.7 verlor der Property-Dienst den Zugriff auf die SELinux-Schnittstelle. Auch zulässige Anfragen für ro.cold_boot_done scheiterten. Ohne komprimierte APEX-Pakete kann Android 17 auf einer frischen Installation die Pakete vor /data einhängen. Der problematische Wechsel entfällt. Dieser Test deckt keine späteren APEX-Updates ab.

Die VM ordnet die Softwaredienste, Mapper und Grafikbibliotheken nach den Vorbildern in device/google/cuttlefish/shared und device/generic/goldfish zu. Nur das VM-Produkt verwendet die Regeln in vm/sepolicy. Der SwiftShader-JIT benötigt ausführbaren Speicher. Diese Ausnahme gehört nicht auf das Tablet.

## Treble und Upgrades

Das Produkt trennt System, Product und Vendor. `vm/check-vintf.sh` prüft ihre Manifeste einschließlich der von apexd_host aktivierten APEX-Pakete und der Kernelkonfiguration. Ein Upgrade-Test erfordert zusätzlich den Start mit dem bisherigen Vendor-Image und dem neuen System einschließlich der Prüfung der AVB-Deskriptoren. CTS, VTS, ein GSI-Test und ein echter Versionswechsel stehen aus.

Der Kernel stammt aus dem [Android-17-Zweig](https://source.android.com/docs/core/architecture/kernel/android-common), verwendet aber eine eigene Konfiguration. Die separat kompilierten Module sind noch nicht für die stabile [GKI-Schnittstelle](https://source.android.com/docs/core/architecture/kernel/generic-kernel-image) qualifiziert. In der ARM64-Symbolliste des mitgelieferten 6.18-Prebuilts fehlen devm_of_icc_bulk_get, icc_bulk_set_bw und of_node_put. Die tatsächlich benötigten Symbole sind erneut mit GKI-Konfiguration zu prüfen. Zusätzlich fehlen ein Test des Ladens und der Funktionsnachweis der Treiber am Gerät.

Der VM-Build ist ein inoffizieller Prüfstand. Für eine Veröffentlichung gelten die [LineageOS-Anforderungen](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md). Der getrennte Tablet-Build verwendet seit der [ACK-Umstellung](../ack/README.md) ebenfalls 6.18.39. Die dort angepassten Treiber werden unabhängig von den unveränderten VM-Testmodulen geprüft. Niemals die virtuellen Partitionen auf das Tablet schreiben.

[Starttest mit QEMU-Aufnahmen und bekannten Einschränkungen](../reports/vm/README.md)
