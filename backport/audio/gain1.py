"""Private system28d/e/f/g/h/i comparison. Keep idle, calls and combined outputs unchanged."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

stage = sys.argv[2] if len(sys.argv) > 2 else 'system28d'
target = {'system28d':'529', 'system28e':'625', 'system28f':'721', 'system28g':'817', 'system28h':'817', 'system28i':'817'}[stage]
file = Path(sys.argv[1])
raw = file.read_bytes()
root = ET.fromstring(raw)
changes = []
for name in ('speaker', 'dual-spk', 'dual-dual-speaker'):
    path, = root.findall(f'path[@name="{name}"]')
    for side in ('Left', 'Right'):
        gain, = path.findall(f'ctl[@name="{side} AMP PCM Gain"]')
        volume, = path.findall(f'ctl[@name="{side} Digital PCM Volume"]')
        if gain.get('value') != '0' or volume.get('value') != '529':
            raise ValueError(name)
        changes.extend([(gain,'0'), (volume,'529')])
        gain.set('value', {'system28h':'7', 'system28i':'10'}.get(stage,'1'))
        volume.set('value', target)
out = ET.tostring(root)
if len({id(node) for node, _ in changes}) != 12:
    raise ValueError('unexpected number of controls')
for node, old in changes:
    node.set('value', old)
if ET.tostring(root) != raw:
    raise ValueError('unexpected mixer diff')
file.write_bytes(out)
