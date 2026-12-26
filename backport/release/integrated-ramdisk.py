"""Generate the first-stage archive without the separate product mount."""
import gzip, hashlib, sys
from pathlib import Path
d=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(d.parents[3]/'sm-t540-linux/tools'))
from boot_archive import archive_members,write_archive
w=d/'work/los-system49'
blob=(w/'ramdisk.gz').read_bytes()
assert hashlib.sha256(blob).hexdigest()=='89606a89597e9771f09d157a932c1d9e6a9ac6c0ea0ff601d3c21c8b5e37265e'
items=archive_members(gzip.decompress(blob))[0]
old=(d/'backport/fstab.qcom').read_bytes()
new=b''.join(line for line in old.splitlines(True) if not line.startswith(b'/dev/block/by-name/product '))
assert new!=old
idx,=[i for i,(name,_,_) in enumerate(items) if name=='first_stage_ramdisk/fstab.qcom']
n,f,b=items[idx]
assert b==old
items[idx]=(n,f,new)
# Ship the public Android fingerprint instead of the local development user.
for i,(name,fields,props) in enumerate(items):
    if b'ro.bootimage.build.fingerprint=' not in props: continue
    assert name.endswith('prop.default') or name.endswith('build.prop'), name
    import re
    for key,value in [('fingerprint','samsung/lineage_gtactivexlwifi/gtactivexlwifi:17/CP2A.260605.016/20261226:user/release-keys'),('tags','release-keys'),('type','user'),('version.incremental','20261226')]:
        props,count=re.subn(rb'(?m)^ro\.bootimage\.build\.'+re.escape(key.encode())+rb'=.*$',b'ro.bootimage.build.'+key.encode()+b'='+value.encode(),props)
        assert count==1
    items[i]=(name,fields,props)
raw=write_archive(items,0)
assert b'/eng.' not in raw and b'20261226:user/release-keys' in raw
assert [(n,b) for n,_,b in archive_members(raw)[0]]==[(n,b) for n,_,b in items]
(w/'system37').mkdir(exist_ok=True)
(w/'system37/ramdisk.gz').write_bytes(gzip.compress(raw+bytes(-len(raw)%512),mtime=0))
