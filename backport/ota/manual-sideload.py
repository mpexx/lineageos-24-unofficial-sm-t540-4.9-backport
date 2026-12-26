"""Rebuild only recovery.cpp. Verify the original Soong link first."""
from pathlib import Path
import shlex, subprocess as sp, os, hashlib
d=Path(__file__).resolve().parents[2]
os.chdir(d.parents[2])
w=Path('device/samsung/gtactivexlwifi/work/losrec35g')
w.mkdir(exist_ok=True)
src='bootable/recovery/recovery.cpp'
root='out/soong/.intermediates/bootable/recovery/'
lib=root+'librecovery/android_recovery_arm64_armv8-a_static/'
obj=lib+'obj/bootable/recovery/recovery.o'
exe=root+'recovery/android_recovery_arm64_armv8-a/'
link=exe+'unstripped/recovery'
sig='44106df58777f8ae625dde68234f0168acdf6b2204fe2a065667a8143b1f3def'
commands=sp.check_output(['prebuilts/build-tools/linux-x86/bin/ninja','-f','out/combined-lineage_gtactivexlwifi_recovery.ninja','-t','commands',exe+'recovery'],text=True).splitlines()
compile_cmd,=[c for c in commands if ' -o '+obj+' ' in c]
link_cmd,=[c for c in commands if ' -o '+link+' ' in c]
strip_cmd=commands[-1]
def run(cmd):
    args=shlex.split(cmd)
    env=os.environ.copy()
    while '=' in args[0]:
        k,v=args.pop(0).split('=',1)
        env[k]=v
    sp.run(args,env=env,check=True)
for path in Path('out/soong').glob('build.lineage_gtactivexlwifi_recovery.*.ninja'):
    if sp.run(['grep','-qF',link+':',path]).returncode==0:
        edge=path.read_text().split(link+':',1)[1].split('\n\n',1)[0]
        libs=edge.split('libFlags = ',1)[1].splitlines()[0]
        objs=[s.strip().rstrip(' $') for s in edge.splitlines() if s.strip().startswith(exe+'obj/')]
        break
assert len(objs)==2 and libs.count(lib+'librecovery.a')==1 and '$' not in libs
def relink(archive):
    rsp=w/'link.rsp'
    rsp.write_text(' '.join(objs)+' '+libs.replace(lib+'librecovery.a',archive))
    run(link_cmd.replace('@'+link+'.rsp','@'+str(rsp)).replace(' -o '+link+' ',' -o '+str(w/'unstripped')+' '))
    run(strip_cmd.replace(link,str(w/'unstripped')).replace(exe+'recovery',str(w/'recovery')))
relink(lib+'librecovery.a')
assert hashlib.sha256((w/'recovery').read_bytes()).hexdigest()==sig
s=Path(src).read_text()
i=s.index('bool ask_to_continue_unverified(')
j=s.index('bool ask_to_continue_downgrade(',i)
s=s[:i]+'''// The ADB listener is created and joined inside ApplyFromAdb.
// Do not allow this prompt during unattended sideload, rescue or storage installs.
static bool manual_adb_sideload = false;
static InstallResult ManualAdbSideload(Device* device, Device::BuiltinAction* action) {
  manual_adb_sideload = true;
  auto result = ApplyFromAdb(device, false, action);
  manual_adb_sideload = false;
  return result;
}

bool ask_to_continue_unverified(Device* device) {
  if (!manual_adb_sideload || !device->GetUI()->IsTextVisible()) return false;
  device->GetUI()->SetProgressType(RecoveryUI::EMPTY);
  return yes_no(device, "Signature verification failed. Package may be unsafe.",
                "Install this package anyway?");
}

'''+s[j:]
for arg in ('reboot_action','&reboot_action'):
    old='ApplyFromAdb(device, false /* rescue_mode */, '+arg+')'
    assert s.count(old)==1
    s=s.replace(old,'ManualAdbSideload(device, '+arg+')')
assert 'ApplyFromAdb(device, false /* rescue_mode */, &next_action)' in s
assert 'headers, items, 0, true' in s and 'return (chosen_item == 1)' in s
(w/'recovery.cpp').write_text(s)
run(compile_cmd.replace(obj,str(w/'recovery.o')).replace(src,str(w/'recovery.cpp')))
(w/'librecovery.a').write_bytes(Path(lib+'librecovery.a').read_bytes())
sp.run([shlex.split(link_cmd)[0].replace('clang++','llvm-ar'),'rcsD',w/'librecovery.a',w/'recovery.o'],check=True)
relink(str(w/'librecovery.a'))
assert b'Package may be unsafe' in (w/'recovery').read_bytes()
print('PASS verified baseline and rebuilt manual ADB confirmation')
