"""Flutter source package generator: complete buildable source zip.

Contains pubspec.yaml + lib/main.dart + build_flutter.sh which runs
flutter create (android only), overlays our source, and builds a release
APK. The package is built on a Flutter worker/server — this VM has no
Flutter, so nothing here claims a Flutter APK was built locally.
"""
import io
import re
import zipfile

from . import ai_client, dart_gen

BUILD_SCRIPT = """#!/bin/bash
# KH AppForge — Flutter worker build script.
# Usage: ./build_flutter.sh [output.apk]
# First run downloads Flutter/Gradle dependencies (10-20 min is normal);
# later builds reuse the pub/Gradle caches and are much faster.
set -e
cd "$(dirname "$0")"
OUT="${1:-app-release.apk}"
command -v flutter >/dev/null || { echo "Flutter SDK not found on PATH"; exit 1; }
rm -rf _build_app
flutter create --platforms=android --project-name appforge_app _build_app
cp lib/main.dart _build_app/lib/main.dart
cp pubspec.yaml _build_app/pubspec.yaml
cd _build_app
flutter pub get
flutter build apk --release
cp build/app/outputs/flutter-apk/app-release.apk "../$OUT"
echo "APK OK: $OUT"
"""

PUBSPEC = """name: appforge_app
description: "__DESC__"
publish_to: "none"
version: 1.0.0+1

environment:
  sdk: ">=3.3.0 <4.0.0"

dependencies:
  flutter:
    sdk: flutter
  shared_preferences: ^2.3.2

flutter:
  uses-material-design: true
"""

README = """# __NAME__ — مصدر Flutter من KH AppForge

هذا مصدر تطبيق Flutter كامل وظيفي (إضافة/تعديل/حذف/حالة/بحث/حفظ محلي).
مصدر الكود: __SOURCE__

## البناء
على جهاز أو خادم عليه Flutter SDK:
```bash
./build_flutter.sh my-app.apk
```
أول بناء قد يأخذ ١٠–٢٠ دقيقة (تنزيل الاعتماديات)، وبعدها أسرع بكثير.
الناتج APK release موقّع بمفتاح debug الافتراضي من قالب Flutter — قابل
للتثبيت والمشاركة، وللنشر على متجر Play يلزم مفتاح توقيع خاص وبناء AAB.
"""


def make_flutter_zip(spec, log):
    """Returns (zip_bytes, source_label)."""
    dart, source = ai_client.generate_dart(spec, log)
    if dart is None:
        dart = dart_gen.dart_source(spec)
        source = "قوالب ذكية (قالب: " + spec["template_label"] + ")"
    desc = re.sub(r'["\n]', " ", spec["description"] or spec["app_name"])[:120]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("pubspec.yaml", PUBSPEC.replace("__DESC__", desc))
        z.writestr("lib/main.dart", dart)
        z.writestr("build_flutter.sh", BUILD_SCRIPT)
        z.writestr("README.md", README.replace("__NAME__", spec["app_name"]).replace("__SOURCE__", source))
        z.writestr("appforge-spec.json",
                   __import__("json").dumps({k: spec[k] for k in
                       ("app_name", "description", "template", "color", "package", "version_name")},
                       ensure_ascii=False, indent=2))
    log("حزمة مصدر Flutter جاهزة — مصدر الكود: " + source)
    return buf.getvalue(), source
