# KH AppForge — Flutter worker + API server image.
# Base: Cirrus Labs Flutter image (Flutter SDK + Android SDK + JDK).
# NOTE: this image was NOT built/tested in the authoring VM (no Docker
# there). First build on the server downloads Flutter/Gradle deps.
FROM ghcr.io/cirruslabs/flutter:stable

RUN apt-get update && apt-get install -y --no-install-recommends python3 zip \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY server.py ./
COPY appforge ./appforge
COPY worker ./worker
RUN mkdir -p data/builds signing

ENV HOST=0.0.0.0 PORT=8765
# Instant engine needs JDK + Android SDK paths inside this image:
# adjust if the base image layout differs on your server.
ENV APPFORGE_JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV APPFORGE_ANDROID_SDK=/opt/android-sdk-linux

EXPOSE 8765
# Run as non-root where possible; mount data/ and signing/ as volumes.
CMD ["python3", "server.py"]
