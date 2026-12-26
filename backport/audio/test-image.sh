# Sourced after simg2img by caf/test.sh, with vendor as the current raw image.
audio="$d/backport/audio"
if [[ $stage == system28[cdefghi] || $stage == system31 || $stage == system31[bcd] || $stage == system32 || $stage == system32[bcd] || $stage == system34 || $stage == system34[bcde] || $stage == system3[567] ]]; then
    while read -r hash file; do check_label "$file" vendor_t540_amp_fw; done < "$audio/../peripherals/speaker.sha256"
fi
for module in bin/hw/android.hardware.audio.service lib/hw/{audio.primary.qcom,android.hardware.audio@6.0-impl.gts4lv,android.hardware.audio.effect@6.0-impl}.so; do
    dump_file "$module" elf
    LC_ALL=C readelf -h "$tmp/elf" >"$tmp/header"
    grep -Eq 'Class: +ELF32$' "$tmp/header"
    grep -Eq 'Machine: +ARM$' "$tmp/header"
done
check_label bin/hw/android.hardware.audio.service hal_audio_default_exec
for list in "$audio"/cal-{libs,files}.sha256 "$audio/../peripherals/speaker.sha256"; do
    while read -r hash file; do
        [[ $file != etc/mixer_paths.xml ]] || continue
        dump_file "$file" asset
        printf '%s  %s\n' "$hash" "$tmp/asset" | sha256sum -c --status
    done < "$list"
done
dump_file etc/mixer_paths.xml mixer
dump_file etc/audio_policy_configuration.xml audio-policy
dump_file etc/vintf/manifest.xml device-manifest
python3 - "$tmp" "$stage" <<'PY'
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
root = Path(sys.argv[1])
m = ET.parse(root/'mixer')
stage = "system28i" if sys.argv[2] in ("system31", "system31b", "system31c", "system31d", "system32", "system32b", "system32c", "system32d","system34","system34b","system34c","system34d","system34e","system35","system36","system37") else sys.argv[2]
target = {'system28d':'529', 'system28e':'625', 'system28f':'721', 'system28g':'817', 'system28h':'817', 'system28i':'817'}.get(stage)
analog = {'system28h':'7', 'system28i':'10'}.get(stage,'1')
active = {'speaker','dual-spk','dual-dual-speaker'}
for side in ('Left','Right'):
    for name, values in [('AMP PCM Gain', {'0',analog} if target else {'0'}),
                         ('Digital PCM Volume', {'0','529',target or '529'}),
                         ('DSP1 Firmware', {'Protection'}), ('DSP1 Preload Switch', {'1'}),
                         ('PCM Source', {'DSP','0'})]:
        assert {n.get('value') for n in m.findall(f'.//ctl[@name="{side} {name}"]')} == values, name
    if target:
        for name in ('AMP PCM Gain','Digital PCM Volume'):
            key = f'ctl[@name="{side} {name}"]'
            assert m.find(key).get('value') == '0'
            expected = analog if name == 'AMP PCM Gain' else target
            for path in active:
                node, = m.findall(f'path[@name="{path}"]/{key}')
                assert node.get('value') == expected
            if expected != '529':
                assert len(m.findall(f'.//{key}[@value="{expected}"]')) == len(active)
if b"voip_rx" in (root/"audio-policy").read_bytes():
    raise ValueError("Unsafe direct VOIP_RX path")
assert ET.parse(root/'audio-policy').findtext('.//module[@name="primary"]/defaultOutputDevice') == 'Speaker'
for name in ['android.hardware.audio','android.hardware.audio.effect']:
    assert ET.parse(root/'device-manifest').find(f'.//hal[name="{name}"]') is not None
PY
echo 'PASS HIDL service and modules, T540 ACDB, speaker protection and limited gain'
