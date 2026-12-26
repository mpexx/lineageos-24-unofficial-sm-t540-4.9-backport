"""Audit installed Android release artifacts and verify APEX key correspondence."""
from pathlib import Path
import hashlib, os, subprocess as sp, sys, zipfile
keys, product = map(Path,sys.argv[1:])
def check(ok,what):
    if not ok:
        raise ValueError(what)
def cert(f):
    return hashlib.sha256(sp.check_output(['openssl','x509','-in',f,'-outform','DER'])).hexdigest()
def signer(f):
    data=sp.check_output(['java','-jar','/opt/android-sdk/build-tools/34.0.0/lib/apksigner.jar','verify','--min-sdk-version','37','--print-certs',f],text=True)
    return next(s.split(': ')[1] for s in data.splitlines() if s.startswith('Signer #1 certificate SHA-256 digest:'))
props=(product/'system/build.prop').read_text().splitlines()
for spec in ('ro.product.system.model=SM-T540','ro.build.tags=release-keys','ro.build.type=user','ro.product.system.name=lineage_gtactivexlwifi'):
    check(spec in props,spec)
check(not any('Development' in x or 'test-keys' in x for x in props),'unexpected build property')
check(signer(product/'system/framework/framework-res.apk')==cert(keys/'platform.x509.pem'),'platform')
with zipfile.ZipFile(product/'system/etc/security/otacerts.zip') as archive:
    check((keys/'ota.x509.pem').read_bytes() in [archive.read(f) for f in archive.namelist()],'OTA certificate')
expected={f.stem for f in keys.glob('*.avbpubkey')}
seen=set()
errors=[]
trees=['system','vendor','system_ext']
if not (product/'system/product').is_symlink():
    assert (product/'system/product/app/Aperture/Aperture.apk').is_file()
    partitions=trees+['system/product']
else:
    trees.append('product')
    partitions=trees
for partition in partitions:
    for f in sorted((product/partition/'apex').glob('*.apex')):
        n=f.stem
        if n=='com.android.apex.cts.shim':
            continue
        seen.add(n)
        if signer(f)!=cert(keys/(n+'.x509.pem')):
            errors.append(n+' container')
        with zipfile.ZipFile(f) as z:
            if z.read('apex_pubkey')!=(keys/(n+'.avbpubkey')).read_bytes():
                errors.append(n+' payload')
check(expected==seen,expected^seen)
check(not errors,errors)
print('PASS user release-keys SM-T540, platform, OTA and',len(seen),'APEX pairs')
security=product.parents[3]/'build/make/target/product/security'
check((security/'platform.x509.pem').is_file(),security)
stock={cert(p) for p in security.glob('*.x509.pem')}
signed={cert(p) for p in keys.glob('*.x509.pem')}
check(not stock.intersection(signed),'overlap with test certificates')
apks=[apk for tree in trees for apk in (product/tree).rglob('*.apk')]
other=[]
for apk in apks:
    digest=signer(apk)
    check(digest not in stock,apk)
    if digest not in signed:
        other.append(apk.name)
check(len(apks) >= 100 and not other,('unexpected APK count or certificates',len(apks),other))
print('PASS',len(apks),'APK signatures checked against AOSP test keys. Other certificates:',other)
