"""Load Goodix's Samsung bridge under Android Bionic in a diskless guest."""
from pathlib import Path
import os
import re
import subprocess as sp
import sys
import tempfile

here = Path(__file__).resolve().parent
device = here.parents[2]
tree = device.parents[2]
lab = tree.parent/'sm-t540-linux/work'
out = tree/'out/target/product/gtactivexlwifi'
stage = Path(sys.argv[1]).resolve()
if sys.argv[2:] not in ([], ['--listeners'], ['--services'], ['--image']):
    raise ValueError('Expected STAGE [--listeners|--services|--image]')
from qsee_listeners import listeners
installed = sys.argv[2:] == ['--image']
extra = listeners if installed or sys.argv[2:] == ['--listeners'] else {}
sp.run([sys.executable, '-B', here/'check-elf.py',stage,*(['--listeners'] if extra else [])],check=True)
work = device/'work/los-system49/auth-audit'
obj = device/'work/tablet-obj'
ndk = Path(os.environ.get('ANDROID_NDK_ROOT','/opt/android-ndk'))
with tempfile.TemporaryDirectory(dir=work) as tmp:
    tmp = Path(tmp)
    sp.run([ndk/'toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android35-clang',
            '-Os','-Wall','-Werror',device/'tablet/keymint/load.c','-ldl','-o',tmp/'load'],check=True)
    llndk = (out/'system/etc/llndk.libraries.txt').read_text().splitlines()
    (tmp/'ld.config.txt').write_text("""dir.vendor = /vendor/bin
[vendor]
additional.namespaces = system
namespace.default.isolated = true
namespace.default.search.paths = /vendor/lib64
namespace.default.links = system
namespace.default.link.system.shared_libs = """+':'.join(llndk)+"""
namespace.system.isolated = true
namespace.system.search.paths = /system/lib64:/apex/com.android.runtime/lib64/bionic
""")
    files = {'/init':tmp/'init', '/bin/busybox':lab/'minimal/busybox',
             '/vendor/bin/load':tmp/'load', '/linkerconfig/ld.config.txt':tmp/'ld.config.txt',
             '/system/bin/linker64':out/'apex/com.android.runtime/bin/linker64'}
    source = (stage/'aidl/fingerprint/LegacyHAL.cpp').read_text()
    names = sorted(set(re.findall(r'dlsym\(handle,\s*"(ss_\w+)"',source)))
    if len(names) != 13:
        raise ValueError('Unexpected fingerprint ABI')
    commands = ['#!/bin/busybox sh','set -e','/bin/busybox mount -t proc proc /proc',
                '/bin/busybox mount -t devtmpfs devtmpfs /dev']
    service_deps = []
    if installed or sys.argv[2:] == ['--services']:
        for name in ('hw/android.hardware.biometrics.fingerprint-service.samsung',
                     'hw/android.hardware.keymaster@4.0-service.samsung',
                     'hw/android.hardware.gatekeeper@1.0-service',
                     't540-audit/qseecomd','t540-audit/vendor.qti.hardware.qseecom@1.0-service'):
            if installed:
                name = name.replace('t540-audit/qseecomd','qseecomd').replace('t540-audit/', 'hw/')
            binary = out/'vendor/bin'/name
            path = '/vendor/bin/'+name
            files[path] = binary
            info = sp.check_output(['readelf','-d',binary],text=True,env={'LC_ALL':'C'})
            service_deps.extend((d,True) for d in re.findall(r'\(NEEDED\).*?\[([^]]+)\]',info))
            commands.append('/system/bin/linker64 --list '+path)
        commands.append('echo T540-SERVICES-PASS')
    commands += ['/vendor/bin/load '+lib+' '+sym for lib,syms in extra.items() for sym in syms]
    commands += ['/vendor/bin/load libbauthserver.so '+name for name in names]
    commands += ['/vendor/bin/load gatekeeper.mdfpp.so HMI',
                 '/vendor/bin/load libskeymaster4device.so _ZN10skeymaster22CreateSKeymasterDeviceEN7android8hardware9keymaster4V4_013SecurityLevelE',
                 'echo T540-AUTH-LINK-PASS','/bin/busybox poweroff -f']
    (tmp/'init').write_text('\n'.join(commands)+'\n')
    sources = {p.name:p for p in (stage/'t540-auth/lib64').rglob('*.so')}
    if service_deps:
        for lib, src in sources.items():
            built = out/'vendor/lib64/t540-audit'/lib
            if installed:
                built = out/'vendor'/src.relative_to(stage/'t540-auth')
            if lib != 'vendor.display.config@1.0.so' and built.read_bytes() != src.read_bytes():
                raise ValueError('Staged and compiled module differ: '+lib)
            sources[lib] = built
    for entry in (device/'tablet/keymint/vendor-modules.txt').read_text().splitlines():
        if entry.endswith('.vendor'):
            lib = entry.removesuffix('.vendor')+'.so'
            if not service_deps and not (out/'vendor/lib64'/lib).exists():
                sources.setdefault(lib, device/'work/keymint/staged'/lib)
    sources['libcrypto-v33.so'] = tree/'hardware/lineage/compat/vndk/v33/arm64/libcrypto-v33.so'
    if installed:
        sources['libcrypto-v33.so'] = out/'vendor/lib64/libcrypto-v33.so'
    pending = [('libbauthserver.so',True),('gatekeeper.mdfpp.so',True),('libskeymaster4device.so',True)]
    pending.extend((lib,True) for lib in extra)
    pending.extend(service_deps)
    while pending:
        name, vendor = pending.pop()
        dirs = (['vendor/lib64'] if vendor else []) + ['apex/com.android.runtime/lib64/bionic','system/lib64']
        for directory in dirs:
            local = directory == 'vendor/lib64'
            if vendor and not local and name not in llndk:
                continue
            dest = '/'+directory+'/'+name
            if dest in files:
                break
            host = sources.get(name,out/directory/name) if local else out/directory/name
            if not host.is_file():
                continue
            files[dest] = host
            info = sp.check_output(['readelf','-d',host],text=True,env={'LC_ALL':'C'})
            pending.extend((d,local) for d in re.findall(r'\(NEEDED\).*?\[([^]]+)\]',info))
            break
        else:
            raise FileNotFoundError(name)
    if installed:
        # A previous standalone module build can leave stale files in out/vendor.
        listing = (out/'obj/PACKAGING/vendor_intermediates/file_list.txt').read_text().splitlines()
        for host in files.values():
            if host.is_relative_to(out/'vendor') and str(host.relative_to(out/'vendor')) not in listing:
                raise ValueError('Missing from packed VENDOR: '+str(host))
    dirs = {str(p) for f in files for p in Path(f).parents if str(p) != '/'} | {'/proc','/dev','/sys'}
    lines = [f'dir {d} 0755 0 0' for d in sorted(dirs)]
    lines += ['nod /dev/console 0600 0 0 c 5 1','nod /dev/null 0666 0 0 c 1 3']
    lines += [f'file {dst} {src.resolve()} 0755 0 0' for dst,src in files.items()]
    (tmp/'manifest').write_text('\n'.join(lines)+'\n')
    with (tmp/'initrd').open('wb') as f:
        sp.run([obj/'usr/gen_init_cpio','-t','0',tmp/'manifest'],stdout=f,check=True)
    with (work/'vm.log').open('wb') as log:
        sp.run([lab/'usr/bin/qemu-system-aarch64','-machine','virt','-cpu','cortex-a72',
                '-m','1024','-nodefaults','-nic','none','-display','none','-serial','stdio',
                '-no-reboot','-kernel',obj/'arch/arm64/boot/Image','-initrd',tmp/'initrd',
                '-append','console=ttyAMA0 rdinit=/init enforcing=1 panic=1'],
               stdout=log,stderr=sp.STDOUT,timeout=45,check=True)
    log = (work/'vm.log').read_text(errors='replace')
    if service_deps and 'T540-SERVICES-PASS' not in log:
        raise SystemExit('Inspect auth-audit/vm.log for service errors')
    if log.count('Loaded libbauthserver.so') != 13 or 'T540-AUTH-LINK-PASS' not in log or 'WARNING: linker:' in log:
        raise SystemExit('Inspect auth-audit/vm.log')
    print('PASS: Bionic resolved all 13 fingerprint entry points, Gatekeeper and Keymaster in RAM')
