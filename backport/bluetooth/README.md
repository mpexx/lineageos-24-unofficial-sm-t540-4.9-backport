# SM-T540 Bluetooth, system31d

Unter system30 fehlt der Adapter. Der Aufruf von
`isLeAudioBroadcastSourceSupported()` in SettingsLib schlägt bei
`ConnectedDeviceDashboardFragment.onAttach` mit einer NullPointerException fehl.

Der Build verwendet wie gts4lv-common e675b4e die HIDL-Schnittstelle
IBluetoothHci 1.0, den QTI-Dienst, den Cherokee-Typ und die Bluetooth-
und LE-Features. Die Binärdateien stammen ausschließlich aus der lokalen
SM-T540 CWJ1-Firmware. Die Datenleitung ist ttyHS0 laut T540-HAL.
Die ueventd-Regeln betreffen nur ttyHS0 und btpower. Keine Geräteadresse
einbetten und keine Schreibrechte auf EFS hinzufügen.

Im Gerätebaum ausführen:

```sh
bash backport/caf/build-caf.sh audio-bt
bash backport/caf/test.sh system31d
bash backport/caf/check-vintf.sh system31d
```

Der letzte Befehl prüft die HALs und separat die bekannte Abweichung
des 4.9-Kernels von der Android-Kompatibilitätsmatrix. Die Offline-Prüfung
verwendet das Referenz-BOOT system25. Für den Gerätetest auf dem zweiten
Tablet bleibt BOOT system30 installiert. Der Mixer entspricht system28i.

Auf dem Tablet Adapterstatus und Dienst getrennt prüfen. Das Öffnen von
„Verbundene Geräte“ allein belegt weder einen funktionierenden Controller
noch die Kopplung oder Bluetooth-Audio.

## Diagnose am Gerät

- system31 hat den QTI-Dienst gestartet. Der Bluetooth-Manager fehlt.
- system31b entfernt nur die Sperrdatei auf VENDOR. Das ist ein negativer
  Vergleichstest. SystemConfig meldet weiterhin
  `Skipping feature addition for compile-time disabled feature: android.hardware.bluetooth`.
- system31c entfernt die Sperrdatei vor der Generierung von RoSystemFeatures
  und prüft das generierte Ergebnis. SettingsLib behandelt einen fehlenden
  Adapter bei der Audiofreigabe als fehlende Unterstützung. Dafür ist auch
  das neu gebaute SYSTEM erforderlich.
- system31c auf SYSTEM mit system31b auf VENDOR startete den Manager und
  öffnete die Einstellungen. SELinux blockierte den Schreibzugriff von
  vendor_init für die beiden Chiptyp-Properties. Der HAL versuchte Pronto
  und beendete sich beim Timeout.
- system31d ergänzt set_prop für genau diesen Property-Typ. Der Test auf
  VENDOR nutzte repack.sh mit dem fertigen system31c-Baum und prüfte zuerst
  die bytegleiche Reproduktion der Richtlinie. Der reguläre Build nutzt
  dieselbe Regel in sepolicy/bluetooth.te. Auf SYSTEM bleibt system31c.
  BOOT ist system30. Der UART-Controller lud die Samsung-Firmware und
  Android meldete ON bei null Bluetooth-Abstürzen. SELinux bleibt Enforcing.
  Eine abgewiesene Versionsmeldung für vendor.bluetooth_fw_ver und optionale
  FM-, ANT- und Samsung-Schnittstellen sind gesondert zu beurteilen.
  Beim anschließenden Öffnen von „Neues Gerät koppeln“ bestätigte der
  Nutzer sichtbare Geräte. Der Manager meldete danach weiter ON und
  null Abstürze. Keine Kopplung oder Audioübertragung getestet.
