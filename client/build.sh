#!/bin/bash
# KH AppForge client — manual Android build chain (no Gradle):
# javac -> d8 -> aapt2 link -> zip classes.dex -> zipalign -> apksigner
set -e
cd "$(dirname "$0")"
export JAVA_HOME="${APPFORGE_JAVA_HOME:-$HOME/workspace/tools/jdk-21}"
export PATH="$JAVA_HOME/bin:$PATH"
SDK="${APPFORGE_ANDROID_SDK:-$HOME/workspace/tools/android-sdk}"
BT="$SDK/build-tools/35.0.0"
AJAR="$SDK/platforms/android-35/android.jar"
KS_PASS="${APPFORGE_KS_PASS:-appforge-local-dev}"
KS="../signing/appforge.keystore"

mkdir -p ../signing build/classes build/dex
if [ ! -f "$KS" ]; then
  keytool -genkeypair -keystore "$KS" -storepass "$KS_PASS" -keypass "$KS_PASS" \
    -alias appforge -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=KH AppForge,O=KH,C=EG" >/dev/null 2>&1
  chmod 600 "$KS"
fi
javac -encoding UTF-8 -cp "$AJAR" -d build/classes $(find src -name "*.java")
"$BT/d8" --lib "$AJAR" --output build/dex $(find build/classes -name "*.class")
"$BT/aapt2" link -o build/app-unsigned.apk -I "$AJAR" --manifest AndroidManifest.xml \
  --min-sdk-version 21 --target-sdk-version 35 --version-code 1 --version-name 1.0
(cd build && zip -j app-unsigned.apk dex/classes.dex >/dev/null)
"$BT/zipalign" -f 4 build/app-unsigned.apk build/app-aligned.apk
"$BT/apksigner" sign --ks "$KS" --ks-pass "pass:$KS_PASS" --key-pass "pass:$KS_PASS" \
  --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true \
  --out KH-AppForge-v1.0.apk build/app-aligned.apk
rm -f build/app-unsigned.apk build/app-aligned.apk
"$BT/apksigner" verify --verbose KH-AppForge-v1.0.apk | grep -E "Verified using v[123] "
"$BT/zipalign" -c 4 KH-AppForge-v1.0.apk && echo "ALIGN OK"
"$BT/aapt2" dump badging KH-AppForge-v1.0.apk | head -1
echo "APK OK: KH-AppForge-v1.0.apk ($(stat -c%s KH-AppForge-v1.0.apk) bytes)"
