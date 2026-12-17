#!/bin/bash
# KH AppForge — Flutter worker build script (v1.1, per-app identity).
# Usage: ./build_flutter.sh [output.apk]
# Identity: com.kh.nasl_clinic_tasks / label "مهام عيادة نسل" / generated icons.
# Production signing: set KEYSTORE_BASE64, KEYSTORE_PASSWORD, KEY_ALIAS,
# KEY_PASSWORD in the environment. Without them the APK is debug-signed
# (installable/shareable, NOT for Play Store) and a warning is printed.
# First run downloads Flutter/Gradle dependencies (10-20 min is normal);
# later builds reuse the pub/Gradle caches and are much faster.
set -e
cd "$(dirname "$0")"
OUT="${1:-app-release.apk}"
export APPFORGE_SLUG="nasl_clinic_tasks"
export APPFORGE_APP_NAME="مهام عيادة نسل"
command -v flutter >/dev/null || { echo "Flutter SDK not found on PATH"; exit 1; }

# Icons: shipped in the zip. In the KH AppForge repo sample (text-only
# snapshot, no PNGs) regenerate them from appforge-spec.json instead.
if [ ! -d android-icons ] && [ -f ../../appforge/icon.py ]; then
  echo "Generating launcher icons from appforge-spec.json ..."
  python3 - <<'PYEOF'
import json, os, sys
sys.path.insert(0, os.path.abspath("../.."))
from appforge import icon
spec = json.load(open("appforge-spec.json", encoding="utf-8"))
for density, png in icon.icon_pngs(spec).items():
    d = os.path.join("android-icons", "mipmap-" + density)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "ic_launcher.png"), "wb").write(png)
print("icons generated:", ", ".join(sorted(icon.DENSITIES)))
PYEOF
fi

rm -rf _build_app
flutter create --platforms=android --org com.kh --project-name "$APPFORGE_SLUG" _build_app
cp lib/main.dart _build_app/lib/main.dart
cp pubspec.yaml _build_app/pubspec.yaml

# --- Identity: label + generated icons (drop adaptive-icon XML so the
# generated PNG is what launchers show on every Android version) ---
RES=_build_app/android/app/src/main/res
if [ -d android-icons ]; then
  for d in android-icons/mipmap-*; do
    mkdir -p "$RES/$(basename "$d")"
    cp "$d/ic_launcher.png" "$RES/$(basename "$d")/ic_launcher.png"
  done
  rm -rf "$RES/mipmap-anydpi-v26"
  echo "Generated launcher icons installed (5 densities)"
else
  echo "WARNING: android-icons missing — template default icon will be used"
fi
python3 - <<'PYEOF'
import os, re
name = os.environ["APPFORGE_APP_NAME"]
label = (name.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))
path = "_build_app/android/app/src/main/AndroidManifest.xml"
xml = open(path, encoding="utf-8").read()
xml = re.sub(r'android:label="[^"]*"', 'android:label="%s"' % label, xml, count=1)
if "android:icon=" not in xml:
    xml = xml.replace("<application", '<application android:icon="@mipmap/ic_launcher"', 1)
open(path, "w", encoding="utf-8").write(xml)
print("Android label set to:", name)
PYEOF

# --- Production signing (optional, env-driven) ---
if [ -n "$KEYSTORE_BASE64" ] && [ -n "$KEYSTORE_PASSWORD" ] && [ -n "$KEY_ALIAS" ] && [ -n "$KEY_PASSWORD" ]; then
  echo "Production signing: decoding release keystore from environment ..."
  KS_PATH="$(pwd)/.appforge-release.keystore"
  printf '%s' "$KEYSTORE_BASE64" | base64 -d > "$KS_PATH"
  chmod 600 "$KS_PATH"
  cat > _build_app/android/key.properties <<EOF
storePassword=$KEYSTORE_PASSWORD
keyPassword=$KEY_PASSWORD
keyAlias=$KEY_ALIAS
storeFile=$KS_PATH
EOF
  python3 - <<'PYEOF'
import os, re, sys
base = "_build_app/android/app"
kts = os.path.join(base, "build.gradle.kts")
groovy = os.path.join(base, "build.gradle")
if os.path.exists(kts):
    src = open(kts, encoding="utf-8").read()
    if "keystoreProperties" not in src:
        header = (
            "import java.util.Properties\n"
            "import java.io.FileInputStream\n\n"
            "val keystoreProperties = Properties()\n"
            "val keystorePropertiesFile = rootProject.file(\"key.properties\")\n"
            "if (keystorePropertiesFile.exists()) {\n"
            "    keystoreProperties.load(FileInputStream(keystorePropertiesFile))\n"
            "}\n\n")
        src = header + src
        signing = (
            "    signingConfigs {\n"
            "        create(\"release\") {\n"
            "            keyAlias = keystoreProperties[\"keyAlias\"] as String\n"
            "            keyPassword = keystoreProperties[\"keyPassword\"] as String\n"
            "            storeFile = file(keystoreProperties[\"storeFile\"] as String)\n"
            "            storePassword = keystoreProperties[\"storePassword\"] as String\n"
            "        }\n"
            "    }\n")
        src, n = re.subn(r"(?m)^(\s*)buildTypes\s*\{", signing + r"\1buildTypes {", src, count=1)
        if n == 0:
            sys.exit("build.gradle.kts: buildTypes block not found")
        src = src.replace('signingConfig = signingConfigs.getByName("debug")',
                          'signingConfig = signingConfigs.getByName("release")')
        open(kts, "w", encoding="utf-8").write(src)
    print("build.gradle.kts: release signingConfig wired")
elif os.path.exists(groovy):
    src = open(groovy, encoding="utf-8").read()
    if "keystoreProperties" not in src:
        header = (
            "def keystoreProperties = new Properties()\n"
            "def keystorePropertiesFile = rootProject.file('key.properties')\n"
            "if (keystorePropertiesFile.exists()) {\n"
            "    keystoreProperties.load(new FileInputStream(keystorePropertiesFile))\n"
            "}\n\n")
        src = header + src
        signing = (
            "    signingConfigs {\n"
            "        release {\n"
            "            keyAlias keystoreProperties['keyAlias']\n"
            "            keyPassword keystoreProperties['keyPassword']\n"
            "            storeFile file(keystoreProperties['storeFile'])\n"
            "            storePassword keystoreProperties['storePassword']\n"
            "        }\n"
            "    }\n")
        src, n = re.subn(r"(?m)^(\s*)buildTypes\s*\{", signing + r"\1buildTypes {", src, count=1)
        if n == 0:
            sys.exit("build.gradle: buildTypes block not found")
        src = src.replace("signingConfig signingConfigs.debug",
                          "signingConfig signingConfigs.release")
        open(groovy, "w", encoding="utf-8").write(src)
    print("build.gradle: release signingConfig wired")
else:
    sys.exit("no build.gradle(.kts) found in Flutter template")
PYEOF
  echo "Production signing: ENABLED (release keystore)"
else
  echo "WARNING: KEYSTORE_BASE64/KEYSTORE_PASSWORD/KEY_ALIAS/KEY_PASSWORD not set."
  echo "WARNING: APK will be signed with the Flutter DEBUG key — installable and"
  echo "WARNING: shareable, but NOT production signing and NOT for Play Store."
fi

cd _build_app
flutter pub get
flutter build apk --release
cp build/app/outputs/flutter-apk/app-release.apk "../$OUT"
echo "APK OK: $OUT"
