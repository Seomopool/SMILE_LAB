#!/bin/sh
# Local test key only. No production signing, installation, telemetry or publishing.
set -eu
cd "$(dirname "$0")"
sdk=${ANDROID_HOME:-"$HOME/Library/Android/sdk"}
tools="${ANDROID_BUILD_TOOLS:-$sdk/build-tools/33.0.2}"
android="${ANDROID_JAR:-$sdk/platforms/android-33-ext5/android.jar}"
temp=$(mktemp -d);trap 'rm -rf "$temp"' EXIT
mkdir -p "$temp/classes" "$temp/dex"
javac --release 11 -classpath "$android" -d "$temp/classes" src/org/earpulse/bench/*.java
java -cp "${R8_JAR:-$tools/lib/d8.jar}" com.android.tools.r8.D8 --min-api 31 --lib "$android" --output "$temp/dex" "$temp"/classes/org/earpulse/bench/*.class
"$tools/aapt2" link --manifest AndroidManifest.xml -I "$android" -o "$temp/bare.apk"
(cd "$temp/dex"; zip -q "$temp/bare.apk" classes.dex)
"$tools/zipalign" -f 4 "$temp/bare.apk" "$temp/app.apk"
keytool -genkeypair -alias ephemeral -keyalg RSA -keysize 2048 -dname 'CN=EarPulse Local Test' -validity 365 -keystore "$temp/test.p12" -storepass localbench -noprompt
"$tools/apksigner" sign --ks "$temp/test.p12" --ks-pass pass:localbench --out EarPulse-bench.apk --v4-signing-enabled false "$temp/app.apk"
"$tools/apksigner" verify --verbose EarPulse-bench.apk
