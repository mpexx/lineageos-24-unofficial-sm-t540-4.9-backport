# Installation · LineageOS 24.0 · SM-T540 · Linux 4.9.337 Backport

[English](#english) · [Deutsch](#deutsch)

## English

**Clean install from Samsung firmware · SM-T540 Wi-Fi only**

**This erases all internal user data.** Back up your files off the tablet and keep the original Samsung firmware available. Read the [Linux 4.9 backport notes](README.md#english) first.

### Before you start

- Start from Samsung T540XXS4CWJ1 with the original partition layout. Boot Samsung Android at least once. This guide assumes an unlocked bootloader.
- Install [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools). Download these three files from the [release](https://github.com/mpexx/lineageos-24-unofficial-sm-t540-4.9-backport/releases).
  - `SM-T540-Recovery-vbmeta.tar`
  - `lineage-24.0-20261226-UNOFFICIAL-gtactivexlwifi.zip`
  - `SHA256SUMS`
- **Optional Google apps** — Download [`MindTheGapps-17.0.0-arm64-20261127_104311.zip`](https://github.com/MindTheGapps/17.0.0-arm64/releases/tag/MindTheGapps-17.0.0-arm64-20261127_104311) and its checksum from MindTheGapps. Skip this download for a Google-free installation.
- Check the SHA-256 hashes against the respective checksum files. Stop if any differ. Keep the ROM and GApps ZIP files intact.

### 1. Flash Lineage Recovery and VBMETA

**The combined TAR replaces Samsung VBMETA and disables Android Verified Boot verification.** The tablet may no longer detect system changes at startup. Lineage Recovery trusts the ROM and MindTheGapps signing keys. Do not relock the bootloader with these images installed.

Connect only the SM-T540. Enter Samsung Download Mode. If USB debugging is enabled and this PC is authorized, you can use `adb reboot download`. Check **OEM LOCK: OFF** and bootloader revision **B4**. Stop if the bootloader is locked, custom binaries are blocked or the revision differs.

**Windows with Odin** — Install the [Samsung USB driver](https://developer.samsung.com/android-usb-driver). Once Odin detects the tablet, select `SM-T540-Recovery-vbmeta.tar` under **AP**. Leave BL, CP, CSC and USERDATA empty. Keep **Re-Partition** off and **Auto Reboot** on. Click **Start**.

**Linux with Heimdall** — Extract the TAR to an empty folder. Open a terminal there. Run the second command only if the first detects the tablet.

```sh
heimdall detect
heimdall flash --RECOVERY recovery.img --VBMETA vbmeta.img
```

**Both platforms** — Keep USB connected. As soon as the screen goes black on restart, hold **Volume Up + Power**. Release at the Samsung logo. In Lineage Recovery, navigate with the volume keys and confirm with Power.

### 2. Format data

Select **Factory reset → Format data/factory reset → Format data**. Wait for **Data wipe complete** and return to the main menu. Do not format System. Lineage Recovery also prepares Samsung CACHE for use as `/metadata`. Skipping this step can cause the tablet to boot back into Download Mode.

### 3. Install LineageOS

On Windows, copy the ZIP files into the extracted `platform-tools` folder. Type `cmd` in the Explorer address bar there and press Enter. On Linux, open a terminal in the folder containing the ZIP files with ADB on your PATH.

Select **Apply update → Apply from ADB**. Run the second command only when exactly one device appears in `sideload` mode.

```
adb devices
adb sideload lineage-24.0-20261226-UNOFFICIAL-gtactivexlwifi.zip
```

Keep USB connected. The PC percentage may pause or exceed 100%. Wait for **Install completed with status 0** on the tablet. For either ZIP, if a signature warning appears, choose **No**. If installation fails, stay in recovery and check the file and error message.

- **Without Google apps** — Select **Reboot system now**. Installation is complete.
- **With Google apps** — Stay in recovery. Continue with step 4 without rebooting or formatting again.

### 4. Optional · Install MindTheGapps

Select **Apply update → Apply from ADB** again. Check for one device in `sideload` mode, then run the second command.

```
adb devices
adb sideload MindTheGapps-17.0.0-arm64-20261127_104311.zip
```

Wait for **Install completed with status 0**, then select **Reboot system now**. The first boot may take several minutes. You can skip Google sign-in during setup.

**Future ROM installations** replace SYSTEM, including Google apps. To keep them, sideload a compatible MindTheGapps package again after the ROM and before rebooting.

## Deutsch

**Neuinstallation ausgehend von Samsung-Firmware · Nur für das SM-T540 Wi-Fi**

**Dabei werden alle internen Nutzerdaten gelöscht.** Sichere deine Dateien extern und halte die originale Samsung-Firmware bereit. Lies zuerst die [Hinweise zum Linux-4.9-Backport](README.md#deutsch).

### Vorbereitung

- Ausgangspunkt ist Samsung T540XXS4CWJ1 mit der ursprünglichen Partitionierung. Starte Samsung Android mindestens einmal. Der Bootloader muss bereits entsperrt sein.
- Installiere die [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools). Lade diese drei Dateien aus dem [Release](https://github.com/mpexx/lineageos-24-unofficial-sm-t540-4.9-backport/releases) herunter.
  - `SM-T540-Recovery-vbmeta.tar`
  - `lineage-24.0-20261226-UNOFFICIAL-gtactivexlwifi.zip`
  - `SHA256SUMS`
- **Optionale Google-Apps** — Lade [`MindTheGapps-17.0.0-arm64-20261127_104311.zip`](https://github.com/MindTheGapps/17.0.0-arm64/releases/tag/MindTheGapps-17.0.0-arm64-20261127_104311) und die zugehörige Prüfsumme direkt bei MindTheGapps herunter. Für eine Installation ohne Google-Dienste entfällt dieser Download.
- Vergleiche die SHA-256-Prüfsummen mit den Angaben des jeweiligen Anbieters. Brich bei Abweichungen ab. Entpacke weder die ROM noch das GApps-Paket.

### 1. Lineage Recovery und VBMETA flashen

**Das Kombipaket ersetzt Samsungs VBMETA und deaktiviert die Prüfung durch Android Verified Boot.** Änderungen am System können beim Start unentdeckt bleiben. Lineage Recovery prüft die ZIP-Signaturen anhand der hinterlegten Schlüssel für die ROM und MindTheGapps. Sperre den Bootloader mit diesen Images nicht wieder.

Schließe nur das SM-T540 an. Wechsle in den Samsung-Download-Modus. Bei aktiviertem USB-Debugging und freigegebenem PC geht das mit `adb reboot download`. Prüfe **OEM LOCK: OFF** und die Bootloader-Revision **B4**. Brich ab, wenn der Bootloader gesperrt ist, Custom-Firmware blockiert wird oder die Revision abweicht.

**Windows mit Odin** — Installiere den [Samsung-USB-Treiber](https://developer.samsung.com/android-usb-driver). Sobald Odin das Tablet erkennt, wähle unter **AP** die Datei `SM-T540-Recovery-vbmeta.tar`. Lass BL, CP, CSC und USERDATA leer. **Re-Partition** bleibt aus und **Auto Reboot** an. Klicke auf **Start**.

**Linux mit Heimdall** — Entpacke die TAR-Datei in einen leeren Ordner und öffne dort ein Terminal. Führe den zweiten Befehl nur aus, wenn der erste das Tablet erkennt.

```sh
heimdall detect
heimdall flash --RECOVERY recovery.img --VBMETA vbmeta.img
```

**Beide Systeme** — Lass das USB-Kabel angeschlossen. Halte **Lauter + Power** gedrückt, sobald das Display beim Neustart schwarz wird. Lass beide Tasten beim Samsung-Logo los. Im Lineage Recovery navigierst du mit den Lautstärketasten und bestätigst mit Power.

### 2. Daten formatieren

Wähle **Factory reset → Format data/factory reset → Format data**. Warte auf **Data wipe complete** und kehre ins Hauptmenü zurück. Formatiere System nicht. Lineage Recovery bereitet auch die Samsung-Partition CACHE für die Nutzung als `/metadata` vor. Ohne diesen Schritt kann das Tablet wieder im Download-Modus landen.

### 3. LineageOS installieren

Kopiere unter Windows die ZIP-Dateien in den entpackten Ordner `platform-tools`. Gib dort in der Adressleiste des Explorers `cmd` ein und drücke Enter. Öffne unter Linux ein Terminal im Ordner mit den ZIP-Dateien. ADB muss im Suchpfad verfügbar sein.

Wähle **Apply update → Apply from ADB**. Führe den zweiten Befehl erst aus, wenn genau ein Gerät im Modus `sideload` erscheint.

```
adb devices
adb sideload lineage-24.0-20261226-UNOFFICIAL-gtactivexlwifi.zip
```

Lass das USB-Kabel angeschlossen. Die Prozentanzeige am PC kann stehen bleiben oder 100 % überschreiten. Warte auf **Install completed with status 0** auf dem Tablet. Bei einer Signaturwarnung für eines der beiden ZIPs wähle **No**. Bleib bei einem Fehler im Recovery und prüfe die Datei und die Fehlermeldung.

- **Ohne Google-Apps** — Wähle **Reboot system now**. Die Installation ist abgeschlossen.
- **Mit Google-Apps** — Bleib im Recovery und fahre direkt mit Schritt 4 fort. Starte das Tablet nicht neu und formatiere nichts mehr.

### 4. Optional · MindTheGapps installieren

Wähle erneut **Apply update → Apply from ADB**. Prüfe, ob genau ein Gerät im Modus `sideload` erscheint, und führe dann den zweiten Befehl aus.

```
adb devices
adb sideload MindTheGapps-17.0.0-arm64-20261127_104311.zip
```

Warte auf **Install completed with status 0** und wähle dann **Reboot system now**. Der erste Start kann mehrere Minuten dauern. Die Google-Anmeldung kannst du bei der Einrichtung überspringen.

**Spätere ROM-Installationen** ersetzen SYSTEM einschließlich der Google-Apps. Wenn du sie weiterhin nutzen möchtest, installiere nach der ROM und vor dem Neustart erneut ein passendes MindTheGapps-Paket.
