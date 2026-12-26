#!/bin/bash
set -euo pipefail
ver=${1:-35}
[[ $ver == 35 || $ver == 36 || $ver == 36e || $ver == 37 ]]
umask 077
cd "$(dirname "$0")"
a=$(realpath ../../../../..)
w=$(realpath ../../work/los-system49/ota$ver)
host=$a/out/host/linux-x86
export PATH="$a/prebuilts/jdk/jdk21/linux-x86/bin:$PATH"
cd "$w"
key=../private-ota35
if [[ $ver == 36* || $ver == 37 ]]; then
    key=${T540_KEYS:?}
    cmp "$key/ota.x509.pem" ../private-ota35/ota.x509.pem
elif mkdir -m700 "$key" 2>/dev/null; then
    openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 -outform DER |
        openssl pkcs8 -topk8 -inform DER -outform DER -nocrypt -out "$key/ota.pk8"
    openssl req -new -x509 -sha256 -days 3650 -keyform DER -key "$key/ota.pk8" \
        -subj '/CN=SM-T540 system35 development OTA/' -out "$key/ota.x509.pem"
fi
props=$a/out/target/product/gtactivexlwifi/system/build.prop
stamp=$(sed -n 's/^ro.build.date.utc=//p' "$props")
inc=$(sed -n 's/^ro.build.version.incremental=//p' "$props")
[[ $stamp =~ ^[0-9]+$ && $inc =~ ^[a-zA-Z0-9_.-]+$ ]]
label=system35
if [[ $ver == 36* || $ver == 37 ]]; then
    grep -Fxq ro.build.tags=release-keys "$props"
    grep -Fxq ro.build.type=user "$props"
    label=$(date -u -d "@$stamp" +%Y%m%d)-UNOFFICIAL
    if [[ $ver == 36e ]]; then label=$label-r2; fi
else
    test "$stamp" = 1798281021
fi
build=$(sed -n 's/^ro.build.fingerprint=//p' "$props")
test -n "$build"
cat >metadata <<META
ota-type=BLOCK
pre-device=gtactivexlwifi
post-build=$build
post-build-incremental=$inc
post-sdk-level=37
post-security-patch-level=2026-12-01
post-timestamp=$stamp
ota-required-cache=0
META
proto=$a/build/make/tools/releasetools
protoc -I "$proto" --encode=build.tools.releasetools.OtaMetadata ota_metadata.proto >metadata.pb <<META
type: BLOCK
precondition { device: "gtactivexlwifi" }
postcondition { device: "gtactivexlwifi" build: "$build" timestamp: $stamp build_incremental: "$inc" sdk_level: "37" security_patch_level: "2026-12-01" }
META
python3 - <<'PY'
from zipfile import ZipFile
from pathlib import Path
with ZipFile('unsigned.zip','w',allowZip64=False) as z:
    for f in ('metadata','metadata.pb'):
        z.write(f,'META-INF/com/android/'+f)
    z.write('update-binary','META-INF/com/google/android/update-binary')
    for p in ('system','vendor','product','boot'):
        if p=='product' and Path.cwd().name=='ota37': continue
        z.write(p+'.img.gz')
PY
mkdir -p dist
"$host/bin/signapk" -J-Xmx4g -J-Djava.library.path="$host/lib64" -w "$key/ota.x509.pem" "$key/ota.pk8" unsigned.zip dist/"lineage-24.0-$label-gtactivexlwifi.zip"
