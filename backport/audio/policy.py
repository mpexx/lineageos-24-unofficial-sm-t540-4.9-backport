"""Remove the S5e direct VoIP output that returns zero bytes/frame on CWJ1."""
import re
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def adapt(data):
    data, count = re.subn(rb' *<mixPort name="voip_rx"[^>]*>.*?</mixPort>\s*\n', b'', data, flags=re.S)
    if count != 1:
        raise ValueError('Expected exactly one direct VoIP output')
    data = data.replace(b',voip_rx', b'')
    p = ET.fromstring(data).find('.//module[@name="primary"]')
    sources = p.find('.//route[@sink="Speaker"]').attrib['sources'].split(',')
    if b'voip_rx' in data or not {'primary output', 'deep_buffer'} <= set(sources):
        raise ValueError('Unexpected speaker routes')
    return data


if __name__ == '__main__':
    f = Path(sys.argv[1])
    f.write_bytes(adapt(f.read_bytes()))
