#!/bin/bash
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
