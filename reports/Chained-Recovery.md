# SM-T540 r03 – Recovery in der AVB-Kette

Die originale CWJ1-VBMETA referenziert RECOVERY über einen
Chain-Descriptor mit Rollback-Speicherplatz 6. Der Test übernimmt
diese Beziehung mit dem eigenen Entwicklungsschlüssel. Die Firmware
wird nicht ersetzt. Die separate Recovery-Prüfung bleibt als Vergleich
erhalten. [Testaufbau](../tablet/avb/README.md#samsung-cwj1-recovery-chain-comparison)

## Ergebnisse

* Android 17 libavb erzeugte beim separaten Recovery-Test 2112 Byte
  Metadaten. Bei beiden verketteten r03-Profilen waren es 7104 Byte.
  BOOT und RECOVERY lieferten im verketteten Test denselben Digest.
  avbtool bestätigte ihn unabhängig. Eine veränderte Recovery wurde
  zurückgewiesen.
* Die VM mit zusätzlichen virtuellen Treibern und VM-Markierung hatte
  7168 Byte verkettete Metadaten. Die Recovery erreichte das Menü und
  erkannte das virtuelle USB-Gerät im Sideload-Modus.
* Der erste normale VM-Start scheiterte beim Einrichten von VENDOR.
  Der Pfad /dev/block/by-name/recovery fehlte im ersten Startabschnitt.
  Der Eintrag vbmeta,recovery unter /firmware/android/vbmeta/parts
  löste das Problem. Die SHA-256-Wurzeln von VENDOR und PRODUCT stimmten
  mit den signierten Prüfbäumen überein. SELinux blieb Enforcing.
* Die VM erreichte sys.boot_completed nach 165,77 Sekunden.
  Nach Auswahl der Starttaste erschienen die Sprachen. Der Test zählte
  145230 veränderte Bildpunkte. Die virtuelle Eingabe erfolgte per Tastatur.
* Die SM-T540-Transportkopien von SYSTEM, VENDOR und PRODUCT wurden mit
  expliziten Füllblöcken gepackt. Die entpackten Kopien waren bytegleich
  zu den geprüften Originalen. Die Signaturen und Prüfbäume bestanden
  die erneute Kontrolle.

## Hardware

Die PIT war bytegleich mit dem früheren SM-T540-Abzug. Heimdall meldete
erfolgreiche Übertragungen für BOOT, SYSTEM, VENDOR, PRODUCT und VBMETA.
Die bereits installierte Recovery stimmt laut lokalem Imagevergleich mit
der verketteten Variante überein. Kein erneutes Schreiben von RECOVERY,
CACHE, USERDATA, PIT oder Firmware. Der Neustart wurde von Heimdall
nicht bestätigt. Anschließend erschien am USB-Bus wieder der Download Mode.

Am Tablet erschien für die Partition vbmeta die Meldung
`Public key used to sign data rejected (5)`. Der öffentliche Schlüssel
der übertragenen VBMETA ist bytegleich mit dem unabhängig festgelegten
Laborschlüssel und dem früheren BOOT-Einzelversuch. Er unterscheidet
sich vom Schlüssel der CWJ1-VBMETA. Die Ablehnung betrifft nun auch
den vollständigen Satz. Der GKI und Android init wurden bei diesem
Versuch nicht erreicht. Die frühere Diagnose der Recovery-Übergabe
erfolgte unter einer anderen VBMETA und ist hiervon zu unterscheiden.
Das Gerät blieb im Download Mode. Es erfolgte keine Wiederherstellung.
