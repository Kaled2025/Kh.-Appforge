#!/bin/bash
# KH AppForge — Flutter build worker.
# Usage: flutter_worker.sh <flutter-source.zip> <output.apk>
#
# Security model: AI-generated Dart code is untrusted. Run this inside a
# disposable container with resource limits, and — after the pub/Gradle
# caches are warm — with no network during compilation, e.g.:
#   docker run --rm --network none --memory 4g --cpus 2 \
#     -v "$PWD:/work" appforge-worker \
#     /app/worker/flutter_worker.sh /work/flutter-source.zip /work/app.apk
# First-ever build needs network to fetch Flutter/Gradle dependencies and
# typically takes 10-20 minutes; cached builds are a few minutes.
set -e
ZIP="${1:?usage: flutter_worker.sh <flutter-source.zip> <output.apk>}"
OUT="${2:?usage: flutter_worker.sh <flutter-source.zip> <output.apk>}"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cd "$WORK"
unzip -q "$ZIP"
chmod +x build_flutter.sh
timeout 1800 ./build_flutter.sh app-release.apk
cp app-release.apk "$OUT"
echo "WORKER APK OK: $OUT ($(stat -c%s "$OUT") bytes)"
