"""Instant APK engine: spec -> signed APK via the proven manual chain
javac -> d8 -> aapt2 link -> zip classes.dex -> zipalign -> apksigner
(v1+v2+v3). No Gradle. Paths default to this VM's toolchain and can be
overridden by env: APPFORGE_JAVA_HOME, APPFORGE_ANDROID_SDK.
Signing keystore lives in <project>/signing/ and is never uploaded.
Password from APPFORGE_KS_PASS (default is a local-dev value; set a real
one in production).
"""
import os
import shutil
import subprocess
import zipfile
from pathlib import Path

from . import android_gen

PROJECT = Path(__file__).resolve().parent.parent
JAVA_HOME = Path(os.environ.get("APPFORGE_JAVA_HOME", Path.home() / "workspace/tools/jdk-21"))
SDK = Path(os.environ.get("APPFORGE_ANDROID_SDK", Path.home() / "workspace/tools/android-sdk"))
BT = SDK / "build-tools" / "35.0.0"
AJAR = SDK / "platforms" / "android-35" / "android.jar"
KS_PASS = os.environ.get("APPFORGE_KS_PASS", "appforge-local-dev")
TIMEOUT = 300


def _run(cmd, log, cwd=None):
    log("$ " + " ".join(str(c) for c in cmd[:3]) + " …")
    env = dict(os.environ)
    env["PATH"] = str(JAVA_HOME / "bin") + os.pathsep + env.get("PATH", "")
    env["JAVA_HOME"] = str(JAVA_HOME)
    proc = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True,
                          text=True, timeout=TIMEOUT, env=env)
    if proc.returncode != 0:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-8:]
        raise RuntimeError("فشلت خطوة بناء:\n" + "\n".join(tail))
    return proc.stdout


def ensure_keystore(log):
    ks_dir = PROJECT / "signing"
    ks_dir.mkdir(exist_ok=True)
    ks = ks_dir / "appforge.keystore"
    if not ks.exists():
        log("إنشاء مفتاح توقيع AppForge (يبقى محليًا ولا يُرفع)")
        _run([JAVA_HOME / "bin/keytool", "-genkeypair", "-keystore", ks,
              "-storepass", KS_PASS, "-keypass", KS_PASS, "-alias", "appforge",
              "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000",
              "-dname", "CN=KH AppForge,O=KH,C=EG"], log)
        ks.chmod(0o600)
    return ks


def build_apk(spec, workdir, log, stage):
    """Returns Path of signed APK. workdir is the per-job directory."""
    workdir = Path(workdir)
    src_dir = workdir / "src" / Path(*spec["package"].split("."))
    src_dir.mkdir(parents=True, exist_ok=True)
    (src_dir / "MainActivity.java").write_text(android_gen.java_source(spec), encoding="utf-8")
    (workdir / "AndroidManifest.xml").write_text(android_gen.manifest_xml(spec), encoding="utf-8")
    classes = workdir / "classes"; dex = workdir / "dex"
    classes.mkdir(exist_ok=True); dex.mkdir(exist_ok=True)

    stage("compile")
    log("تجميع Java (javac)…")
    _run([JAVA_HOME / "bin/javac", "-encoding", "UTF-8", "-cp", AJAR,
          "-d", classes, src_dir / "MainActivity.java"], log)
    log("تحويل إلى DEX (d8)…")
    class_files = list(classes.rglob("*.class"))
    _run([BT / "d8", "--lib", AJAR, "--output", dex] + class_files, log)
    log("ربط الموارد (aapt2)…")
    unsigned = workdir / "app-unsigned.apk"
    _run([BT / "aapt2", "link", "-o", unsigned, "-I", AJAR,
          "--manifest", workdir / "AndroidManifest.xml",
          "--min-sdk-version", "21", "--target-sdk-version", "35",
          "--version-code", str(spec["version_code"]),
          "--version-name", spec["version_name"]], log)
    with zipfile.ZipFile(unsigned, "a", zipfile.ZIP_DEFLATED) as z:
        z.write(dex / "classes.dex", "classes.dex")

    stage("sign")
    ks = ensure_keystore(log)
    aligned = workdir / "app-aligned.apk"
    final = workdir / "app.apk"
    _run([BT / "zipalign", "-f", "4", unsigned, aligned], log)
    log("توقيع APK (v1+v2+v3)…")
    _run([BT / "apksigner", "sign", "--ks", ks, "--ks-pass", "pass:" + KS_PASS,
          "--key-pass", "pass:" + KS_PASS,
          "--v1-signing-enabled", "true", "--v2-signing-enabled", "true",
          "--v3-signing-enabled", "true", "--out", final, aligned], log)
    unsigned.unlink(missing_ok=True)
    aligned.unlink(missing_ok=True)
    verify = _run([BT / "apksigner", "verify", "--verbose", final], log)
    for line in verify.splitlines():
        if "Verified using" in line:
            log(line.strip())
    _run([BT / "zipalign", "-c", "4", final], log)
    log("zipalign: OK — APK جاهز (%d بايت)" % final.stat().st_size)
    shutil.rmtree(classes, ignore_errors=True)
    shutil.rmtree(dex, ignore_errors=True)
    return final
