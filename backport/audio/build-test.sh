#!/bin/bash
set -eu
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../../../.."
export JAVA_HOME=$PWD/prebuilts/jdk/jdk21/linux-x86
export PATH="$JAVA_HOME/bin:$PATH"
sdk=$PWD/prebuilts/sdk/current/public/android.jar
out=$here/../../work/los-system49/audio-test
mkdir -p "$out"
javac --release 11 -cp "$sdk" -d "$out" "$here/T540AudioTest.java"
out/host/linux-x86/bin/d8 --lib "$sdk" --min-api 28 --output "$out/test.jar" "$out/T540AudioTest.class"
