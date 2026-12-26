"""Check one isolated system30 silence or stereo run on the system28d/e/f/g/h/i mixer."""
import re
import sys

pattern = re.compile(
    r"11-004([13]): T540AMP pwr=(\w+)/(\w+) mute=(\d+) gain=(\d+) vol=(\w+) "
    r"asp=(\w+) slots=(\w+) rx=(\w+)/(\w+) dac=(\w+) raw=(\w+)"
)
gain_target = {'system28h':7, 'system28i':10}.get(sys.argv[-1],1)
volume_target = 0x6e0
if sys.argv[2:] in (['system28e'], ['system28f'], ['system28g'], ['system28h'], ['system28i']):
    volume_target = {'system28e': 0x740, 'system28f': 0x7a0, 'system28g': 0, 'system28h': 0, 'system28i': 0}[sys.argv.pop()]
if sys.argv[1:] not in (['silence'], ['stereo']):
    raise SystemExit('Expected silence or stereo')
counts = {1: 0, 3: 0}
bad = False
for line in sys.stdin:
    if 'T540AMP read' in line:
        raise SystemExit('I2C read error')
    match = pattern.search(line)
    if not match:
        continue
    addr, p1, p2, mute, gain, volume, asp, slots, rx1, rx2, dac, raw = (
        int(value, 10 if field in (3, 4) else 16)  # mute and gain use %u
        for field, value in enumerate(match.groups())
    )
    frame = counts[addr]
    counts[addr] += 1
    active = sys.argv[1] == 'stereo' and (addr, frame) in {(3, 1), (1, 2)}
    checks = {
        'global': p1 & 1, 'amp': p2 & 1, 'boost': ((p2 >> 4) & 3) == 2,
        'unmuted': mute == 0, 'gain': gain == gain_target, 'volume': volume == volume_target,
        'ASPRX1': asp & (1 << 16), 'slot': (slots & 63) == (addr == 1),
        'RX1': (rx1 & 127) == 8, 'RX2': (rx2 & 127) == 8,
        'DAC': (dac & 127) == (0x32 if active else 0),
    }
    extra = re.search(r"mbox=(\w+) irq3=(\w+) cache=(\w+) boot=(\d) route=(\d)", line)
    power = re.search(r"psq=(\w+) ipk=(\w+) vpk=(\w+) cal=(\w+)", line)
    if not extra or not power:
        raise SystemExit('Incomplete system30 snapshot')
    mbox, irq3, cache, boot, route = (int(x, 16) for x in extra.groups())
    psq, ipk, vpk, cal = (int(x, 16) for x in power.groups())
    checks.update(mailbox=mbox == 0, PLL=not (irq3 & 0x10),
                  cached_DAC=(cache & 127) == 0x32, boot=boot, route=route, cal=cal == 1)
    missing = [k for k, v in checks.items() if not v]
    print(f'0x4{addr} #{frame} dac={dac:#x} psq={psq} ipk={ipk} vpk={vpk}',
          'unexpected ' + ', '.join(missing) if missing else 'route matches')
    bad |= bool(missing)
if counts != {1: 3, 3: 3}:
    raise SystemExit(f'Expected three snapshots per channel, got {counts}')
sys.exit(int(bad))
