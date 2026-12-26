#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/../../../.."/..
root=$PWD
dst=$1
mkdir -m 700 -- "$dst"
cd "$dst"
install -m600 "$root"/device/samsung/gtactivexlwifi/work/los-system49/private-ota35/ota.{pk8,x509.pem} .
export root
generate() {
 set -eo pipefail
 name=$1
 openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 2>/dev/null | openssl pkcs8 -topk8 -nocrypt -outform DER -out "$name.pk8"
 openssl req -new -x509 -sha256 -days 10950 -keyform DER -key "$name.pk8" -subj "/O=SM-T540/CN=$name" -out "$name.x509.pem"
 if [[ $name == com.* ]]; then
   openssl genrsa -traditional -out "$name.pem" 4096
   "$root/out/host/linux-x86/bin/avbtool" extract_public_key --key "$name.pem" --output "$name.avbpubkey"
 fi
}
export -f generate
{ echo 'platform shared media releasekey bluetooth networkstack nfc sdk_sandbox lineage'
 for f in "$root"/out/target/product/gtactivexlwifi/{system,product,vendor,system_ext}/apex/*.apex; do
  [[ -f $f && $f != *cts.shim* ]] || continue
  basename "$f" .apex
 done
} | xargs -n1 |sort -u | xargs -P8 -n1 bash -c 'generate "$1"' _
for x in *.x509.pem; do
 openssl x509 -in "$x" -pubkey -noout | cmp - <(openssl pkey -inform DER -in "${x%.x509.pem}.pk8" -pubout)
done
sha256sum *.x509.pem *.avbpubkey >PUBLIC.sha256
wc -l PUBLIC.sha256
