"""Rebuild just the SM-T540 menu handler from the pinned recovery Soong graph."""
from pathlib import Path
import shlex, subprocess as sp, os, hashlib
d=Path(__file__).resolve().parents[2]
a=d.parents[2]
os.chdir(a)
w=Path('device/samsung/gtactivexlwifi/work/losrec35c')
w.mkdir(exist_ok=True)
root='out/soong/.intermediates/bootable/recovery/recovery_ui/librecovery_ui/android_recovery_arm64_armv8-a_'
src='bootable/recovery/recovery_ui/device.cpp'
obj=root+'static/obj/'+src[:-3]+'o'
lib='librecovery_ui.so'
link=root+'shared/unstripped/'+lib
stripped=root+'shared/before_final_validations/'+lib
sig='bc9fcca149597d6368b6b7366bc092e589617f3968f28eba264b80a0bde26bf9'
def ninja(op,target):
    return sp.check_output(['prebuilts/build-tools/linux-x86/bin/ninja','-f','out/combined-lineage_gtactivexlwifi_recovery.ninja','-t',op,target],text=True).splitlines()
def run(cmd):
    args=shlex.split(cmd)
    env=os.environ.copy()
    while '=' in args[0]:
        k,v=args.pop(0).split('=',1)
        env[k]=v
    sp.run(args,env=env,check=True)
compile_cmd=ninja('commands',obj)[-1]
commands=ninja('commands',stripped)
link_cmd=next(c for c in commands if ' -o '+link+' ' in c)
strip_cmd=commands[-1]
objects=[s.strip() for s in ninja('query',link) if s.startswith('    out/') and s.endswith('.o')]
assert obj in objects and len(objects)==8
for file in Path('out/soong').glob('build.lineage_gtactivexlwifi_recovery.*.ninja'):
    if sp.run(['grep','-qF',link+':',file]).returncode==0:
        data=file.read_text().split(link+':',1)[1].split('\n\n',1)[0]
        libs=data.split('libFlags = ',1)[1].splitlines()[0]
        break
assert '$' not in libs and 'libminui.a' in libs
def relink(repl):
    rsp=w/'link.rsp'
    rsp.write_text(' '.join(objects).replace(obj,repl)+' '+libs)
    cmd=link_cmd.replace('@'+link+'.rsp','@'+str(rsp)).replace(' -o '+link+' ',' -o '+str(w/'unstripped.so')+' ')
    run(cmd)
    run(strip_cmd.replace(link,str(w/'unstripped.so')).replace(stripped,str(w/lib)))
relink(obj)
if hashlib.sha256((w/lib).read_bytes()).hexdigest()!=sig:
    raise ValueError('relinked baseline differs from tested recovery')
source=Path(src).read_text()
assert source.count('case KEY_VOLUMEUP:')==source.count('case KEY_VOLUMEDOWN:')==1
source=source.replace('case KEY_VOLUMEUP:', 'case T540_TEMP:').replace('case KEY_VOLUMEDOWN:', 'case KEY_VOLUMEUP:').replace('case T540_TEMP:', 'case KEY_VOLUMEDOWN:')
(w/'device.cpp').write_text(source)
run(compile_cmd.replace(obj,str(w/'device.o')).replace(src,str(w/'device.cpp')))
relink(str(w/'device.o'))
assert hashlib.sha256((w/lib).read_bytes()).hexdigest()!=sig
print('PASS: identical baseline, rebuilt menu handler')
