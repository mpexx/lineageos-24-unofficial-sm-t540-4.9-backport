"""Stage the pinned Samsung sensor bridge and the T540-specific SSC sub-HAL."""
import hashlib
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "wifi"))
from extract import CWJ1, read_stock, elf_module, config_module, package, SOURCE


def stage_sensors(image, dest, samsung):
    with image.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != CWJ1:
            raise ValueError('Wrong vendor firmware')
    rev = '2a94607df4a57460302c54d4310843389430d4b2'
    src = dest / 'samsung-sensors'
    src.mkdir()
    for filename in ('Android.bp', 'HalProxySamsung.cpp', 'HalProxySamsung.h', 'service.cpp',
                     'android.hardware.sensors-service.samsung-multihal.rc',
                     'android.hardware.sensors-samsung-multihal.xml', 'sensors.sysprop',
                     'SensorHubWaitForMCUInit.cpp'):
        data = subprocess.check_output(['git', '-C', samsung, 'show', rev + ':aidl/sensors/' + filename])
        (src / filename).write_bytes(data)
    files = [line.split() for line in (here / 'stock.sha256').read_text().splitlines()]
    if (dest / "t540-rpc.enabled").exists():
        files += [line.split() for line in (here / "rpc.sha256").read_text().splitlines()]
    libs = SOURCE.copy()
    libs["libion.so"] = "libion"
    libs["libprotobuf-cpp-lite-3.9.1.so"] = "libprotobuf-cpp-lite-3.9.1-vendorcompat"
    for name in ('libhardware', 'libhidltransport', 'libhidlbase', 'android.hardware.sensors@2.0',
                 'android.hardware.sensors@2.0-ScopedWakelock', 'android.hardware.graphics.mapper@3.0',
                 'android.hardware.graphics.mapper@2.0', 'vendor.qti.hardware.display.mapper@3.0',
                 'vendor.qti.hardware.display.mapper@1.1'):
        libs[name + '.so'] = name
    for _, path in files + [line.split() for line in (here.parents[1]/'wifi/stock.sha256').read_text().splitlines()]:
        if path.startswith('lib64/'):
            libs[Path(path).name] = package(path)
    modules = []
    for sha, path in files:
        target = dest / 'wifi-stock' / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(read_stock(image, path, sha))
        modules.append(config_module(path) if path.startswith('etc/') else elf_module(path, target, libs)[0])
    with (dest / 'Android.bp').open('a') as f:
        f.write(''.join(modules))
    with (dest / 't540-trial.mk').open('a') as f:
        print('PRODUCT_PACKAGES += android.hardware.sensors-service.samsung-multihal',
              *(package(p) for _, p in files), file=f)


if __name__ == '__main__':
    stage_sensors(*map(Path, sys.argv[1:]))
