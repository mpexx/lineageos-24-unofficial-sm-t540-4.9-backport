# QSEECom auf dem SM-T540 r03 mit ACK 6.18

Der neuere Stand einschließlich der ASN.1-Korrektur und USB-Neustarts ist in [Samsung-Keymaster.md](Samsung-Keymaster.md) dokumentiert.

## Hardwarebefund

Zwei isolierte RAM-Starts erreichten auf dem Tablet die originale CWJ1-Anwendung skeymast. Nur die BOOT-Partition wurde dafür jeweils neu beschrieben. Der Diagnose-Gerätebaum deaktiviert eMMC und verwendet den Bootloader-Framebuffer. Die Steuerung läuft einmalig während des Starts. Über USB wird das Ergebnis als Produktkennung ausgegeben. Ein Readback der geflashten Partition erfolgte nicht.

| Diagnose | Beobachtung auf dem SM-T540 bei 480 Mbit/s |
| --- | --- |
| lifecycle | `km-cycle` nach einer zunächst erfolglosen Suche, erfolgreichem Laden, Abgleich der App-ID, Entladen und erneuter Suche mit -ENOENT |
| sessions | `km-sessions` nach Öffnen einer Ladesitzung und einer Clientsitzung, Schließen der Ladesitzung, Öffnen einer zweiten Clientsitzung und Schließen beider Clients. Die abschließende Suche lieferte -ENOENT |

Der Status `skipped` beschreibt weiterhin den serienmäßigen ACK-Plattformtreiber. Der separat geladene, signierte Testtreiber nutzt den Legacy-Transport. `no-qtee` betrifft die andere OBJREF-Schnittstelle. Eine erfolgreiche Sitzung belegt den Transport zum Laden und Freigeben. Für Hardware-KeyMint fehlt ein erfolgreich verarbeiteter Keymaster-Befehl. Die letzten beiden Tests enthalten keine solchen Befehle.

Die folgenden SHA-256-Werte gehören zu den lokal AVB-geprüften Abbildern unmittelbar vor der Übertragung. Die vorherigen Diagnoseabbilder liegen nur im lokalen work-Verzeichnis. Die Wiederherstellung wurde nicht getestet.

| BOOT | SHA-256 |
| --- | --- |
| Vorheriger Suchtest | `6cd77eac352bfea086acbad63fa72707db33efc2a4f8b6e0b6cb9bb529781612` |
| lifecycle | `16319ffcbba93eb79f1c08402781fcd8a064f7232c6416e3d6dccc8a9b9da799` |
| sessions, zuletzt installiert | `4aff8bc03047f69ae4cbd62f4657812311d3057f0f04dda6b629e40134662875` |

## Quellstand und Grenzen

Die Laborversion basiert auf dem [Android Common Kernel](https://android.googlesource.com/kernel/common/+/2f3e382098ef130bec6414b2defdd53252d32848) 6.18.39 mit der Konfiguration des Tablet-Builds. Der [Entwicklungszweig von Dawid Wróbel](https://github.com/wrobelda/linux/tree/4855f9e2f0a1e44e32404c7c4ce56e5052fd04ce) liefert die SCM- und MDT-Erweiterungen sowie die experimentelle Linux-TEE-Schnittstelle. Der [separate RFC wurde zurückgezogen](https://lore-kernel.gnuweeb.org/lkml/tencent_E2B164FCF1BB7BD1B37CF08EAF0F0F0F9D07%40qq.com/T/). Das Skript prüft den SHA-256-Wert des Diffs, wendet nur ausgewählte Änderungen in einer eigenen Arbeitskopie an und vergleicht die Kernelkonfiguration. Weder der Samsung-Kernel noch ein Linux-7-Kernel wurden eingesetzt.

Die Firmware stammt aus dem lokalen BL-Archiv. Das ELF32-MDT hat 7004 Bytes, die vollständige Eingabe in Programmheader-Reihenfolge einschließlich der acht Segmente hat 1236179 Bytes. Die identischen Offsets der beiden letzten Segmente werden nicht zum Überschreiben bereits gelesener Daten verwendet. Die Stock-DTB nennt die Unterstützung durch den Bootloader und die Reentranzstufe 2. Die Suche liefert bei einer generischen QSEE-Fehlermeldung im ACK -ENOENT. Dieses Ergebnis allein wäre kein sicherer Nachweis für das Fehlen einer Anwendung.

Die erste Diagnose prüft die Prüfsummen im Kernel. Die zweite prüft die neun Dateien vor dem Laden des Moduls. Der mit dem NDK gebaute Bionic-Client verwendet die Linux-TEE-Schnittstelle mit getrennten privilegierten und normalen Sitzungen. Die experimentelle Implementierungsnummer 5 stammt aus dem festgelegten Treiberzweig. Das im RAM-System verwendete Modul nimmt nur den festen Namen skeymast an. Es hat keine Invoke-Funktion und keine Registrierung von Listenern. Das vollständige externe Modul wird ausschließlich zum Prüfen der Kompilierbarkeit erzeugt. Die Diagnosemodule sind keine GKI-KMI-konformen Produktmodule. Es gibt keine Änderungen an der ACK-Geräteliste und keinen allgemeinen Zugang zu TrustZone über USB.

## Android 17

Der zuvor leere Vendor-Patchstand ist auf den aus Samsungs vendor/build.prop und VBMeta nachgewiesenen Stand 2023-10-01 gesetzt. Die Überprüfung liest die erzeugte Vendor-Partition und das endgültige VBMeta erneut aus. Der Systemstand bleibt 2026-12-01. Der BOOT-Patchstand des eigenen Android-Images bleibt bis zur Prüfung des Bootpfads offen. Ein korrektes Vendor-Datum allein belegt keine [Versionsbindung durch die Hardware](https://source.android.com/docs/security/features/keystore/version-binding).

Der [neue Tablet-Build](SHA256SUMS-tablet-spl) enthält die Diagnosemodule nicht. In QEMU bestanden die Prüfung von AVB, SHA-256-Verity, APNHLOS, /metadata und /data. Im selben Test fiel keystore2 fünfmal mit SIGABRT aus. Nach rund 26 Sekunden forderte init einen Neustart an. Der genaue Abbruchort ist ungeklärt. Der Hardwareport enthält weiterhin keinen registrierten KeyMint-Anbieter. Weder die Signaturprüfung noch die SELinux-Erzwingung wurde abgeschaltet.

## Fehlende Anbindung

* Die Samsung-Bibliotheken erwarten die QSEECom-API mit gemeinsamem Speicher. Das erfolgreiche Öffnen der TEE-Sitzungen ersetzt diese ABI und den Befehlsverkehr noch nicht. Die Initialisierung von Samsungs Dienst ruft nwd_configure auf. Die Abfrage getHardwareInfo allein reicht als Beleg für eine Schlüsseloperation nicht aus.
* Der SCM-Port kann normale Rückfragen verarbeiten, aber eine durch einen belegten Listener blockierte Anforderung nicht fortsetzen. Dieser Fall liefert -EBUSY. Welche Dienste die Samsung-Anwendung beim Konfigurieren und Verwenden tatsächlich anfordert, ist noch offen.
* [qsee-supplicant](https://github.com/wrobelda/qsee-supplicant) deckt FS und GPFS ab. Zeit und RPMB fehlen dort. [Qualcomms RPMB-Referenz](https://github.com/qualcomm/minkipc/tree/a99e537a9ccdd1e140417537816028002bf2e996/listeners/librpmbservice) setzt auf MinkIPC und SMCInvoke. Die Übertragbarkeit auf diese Firmware ist ungeprüft. Es wurden weder RPMB-Zugriffe noch Ersatzantworten eingesetzt.
* Die [VINTF-Grenzen](KeyMint.md) bestehen fort. Die alten Stock-Dienste werden von FCM 202604 abgelehnt. Die [LineageOS-Anforderungen](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#encryption) erfordern weitere Hardwaretests. Vor Freigabe müssen der vertrauenswürdige Bootpfad, der Konflikt um CACHE mit TWRP, die HALs, eine echte TEE-Schlüsseloperation und FBE nach Kaltstart geprüft werden.

## Reproduktion

Vorausgesetzt sind der bereits gebaute Tablet-Quellbaum und die lokalen Eingaben aus dem [KeyMint-Bericht](KeyMint.md). Die folgenden Befehle erzeugen Diagnoseabbilder und prüfen sie ohne Flash. Das letzte Kommando liest nur die USB-Kennung. Die Abbilder enthalten lokale Samsung-Firmware und gehören nicht in Git.

```sh
tablet/qsee/transport/build.sh
tablet/qsee/build.sh --lifecycle
tablet/qsee/build.sh --sessions
python3 tablet/qsee/transport/check.py
python3 tablet/qsee/status.py
```

QEMU prüft drei Ladeoffsets pro Abbild. Erwartet werden die vollständig zusammengesetzte Firmware im ersten Test und -ENODEV beim Ladeversuch ohne SCM im zweiten. Die VM liefert keinen positiven Hardwarebeleg. Der Statusdecoder gibt für die beiden erfolgreichen Hardwaretests 0 und für die virtuellen Ergebnisse 4 zurück.
