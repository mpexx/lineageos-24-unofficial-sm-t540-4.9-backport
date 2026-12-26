"""Build the recovery-only file installer policy for SM-T540."""
import hashlib,sys,subprocess as sp
from pathlib import Path
def build(a,out):
    base=a/'out/soong/.intermediates/system/sepolicy'
    tools=a/'out/host/linux-x86/bin'
    cil=base/'recovery_sepolicy.cil/android_common/gtactivexlwifi/recovery_sepolicy.cil'
    genfs=base/'compat/plat_sepolicy_genfs_202604.cil/android_arm64_armv8-a/plat_sepolicy_genfs_202604.cil'
    src=cil.read_bytes()
    if hashlib.sha256(src).hexdigest()!='406b9c02d205f26e1fd6567f482d39580dafd31681e8552c8ff800cd47ad417f' or hashlib.sha256(genfs.read_bytes()).hexdigest()!='3bdfcfba699936cb12d007fee7bca2feb1a88c75cc947f98b14c55fe4932b0d3':
        raise ValueError('Unexpected recovery build inputs')
    policy=src.decode()
    # Restrict the exception to the indicated operations and types.
    extra=['(allow recovery cpu_variant_prop (file (getattr open read map)))',
           '(typeattribute t540_other_domains)','(typeattributeset t540_other_domains (and (domain) (not (recovery))))',
           '(typeattribute t540_other_system)','(typeattributeset t540_other_system (and (system_file_type) (not (system_file system_lib_file))))',
           '(allow recovery tmpfs (lnk_file (create read getattr rename unlink)))',
           '(allow recovery tmpfs (file (relabelfrom)))']
    for cls in ('file','dir'):
        for subj,ops,need in [('domain','write create setattr relabelfrom append unlink link rename','write create setattr'),('base_typeattr_397','relabelto','relabelto')]:
            if cls=='dir' and need=='relabelto':continue
            rule=f'(neverallow {subj} system_file_type ({cls} ({ops})))'
            if policy.count(rule)!=1:raise ValueError(rule)
            rules=[rule.replace(' system_file_type ',' t540_other_system ')]
            for typ in ('system_file','system_lib_file'):
                if typ=='system_lib_file' and need=='relabelto':
                    rules.append(rule.replace('system_file_type',typ))
                    continue
                required=need
                if cls=='file' and typ=='system_file' and subj=='domain':
                    required+=' relabelfrom'
                elif cls=='dir' and typ=='system_lib_file':
                    required='write setattr'
                remain=' '.join(x for x in ops.split() if x not in required.split())
                others='t540_other_domains' if subj=='domain' else 't540_other_relabel'
                rules.append(f'(neverallow {others} {typ} ({cls} ({required})))')
                if remain:rules.append(f'(neverallow {subj} {typ} ({cls} ({remain})))')
                extra.append(f'(allow recovery {typ} ({cls} ({required})))')
            policy=policy.replace(rule,'\n'.join(rules))
    extra+=['(typeattribute t540_other_relabel)','(typeattributeset t540_other_relabel (and (base_typeattr_397) (not (recovery))))',
            '(allow recovery system_file (dir (add_name)))','(allow recovery system_lib_file (dir (add_name)))']
    path=out/'installer.cil'
    path.write_text(policy+'\n'+'\n'.join(extra)+'\n')
    p=out/'policy-new'
    sp.run([tools/'secilc','-m','-M','true','-G','-c','30',path,genfs,'-o',p,'-f','/dev/null'],check=True)
    if sp.check_output([tools/'sepolicy-analyze',p,'permissive']).strip():raise ValueError('permissive domain')
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]))
