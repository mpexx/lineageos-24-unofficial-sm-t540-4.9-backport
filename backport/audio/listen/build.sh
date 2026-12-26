#!/bin/bash
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
a=$(realpath "$here/../../../../../..")
export JAVA_HOME="$a/prebuilts/jdk/jdk21/linux-x86"
export PATH="$JAVA_HOME/bin:$a/out/host/linux-x86/bin:$PATH"
sdk=$a/prebuilts/sdk/current/public/android.jar
signer=$a/prebuilts/sdk/tools/linux/lib/apksigner.jar
out=$here/../../../work/los-system49/listen
mkdir -p "$out"
cd "$out"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
javac --release 11 -classpath "$sdk" -d . "$here/Listen.java"
d8 --lib "$sdk" --min-api 29 dev/t540/listen/*.class
aapt2 link -I "$sdk" --manifest "$here/AndroidManifest.xml" -o base.apk
zip -q base.apk classes.dex
zipalign 4 base.apk aligned.apk
export SIGNPW=$(openssl rand -hex 24)
keytool -genkeypair -alias listen -keyalg RSA -keysize 2048 -validity 30 -keystore local.p12 -storepass:env SIGNPW -dname 'CN=T540 Local Test'
java -jar "$signer" sign --ks local.p12 --ks-pass env:SIGNPW --out "$out/listen.apk" aligned.apk
java -jar "$signer" verify "$out/listen.apk"
aapt2 dump permissions "$out/listen.apk"
