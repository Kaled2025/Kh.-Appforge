"""Instant APK engine: spec -> signed APK via the proven manual chain
javac -> d8 -> aapt2 compile/link (with generated mipmap icons) ->
zip classes.dex -> zipalign -> apksigner (v1+v2+v3). No Gradle.
Paths default to this VM's toolchain and can be overridden by env:
APPFORGE_JAVA_HOME, APPFORGE_ANDROID_SDK.

Production signing (v1.1): generated apps are signed with the release
keystore signing/appforge-release.keystore (alias "appforge"). It is
created once with a strong random password; credentials are stored in
signing/release-credentials.txt and a base64 copy in
signing/keystore-base64.txt (both 0600) for GitHub Secrets setup.
Nothing under signing/ is ever uploaded. Password override:
APPFORGE_RELEASE_KS_PASS.
"""
import base64
import os
import secrets as _secrets
import shutil
import string
import subprocess
import zipfile
from pathlib import Path

from . import android_gen, icon

PROJECT = Path(__file__).resolve().parent.parent
JAVA_HOME = Path(os.environ.get("APPFORGE_JAVA_HOME", Path.home() / "workspace/tools/jdk-21"))
SDK = Path(os.environ.get("APPFORGE_ANDROID_SDK", Path.home() / "workspace/tools/android-sdk"))
BT = SDK / "build-tools" / "35.0.0"
AJAR = SDK / "platforms" / "android-35" / "android.jar"
TIMEOUT = 300
RELEASE_ALIAS = "appforge"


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


def _read_credentials(path):
    creds = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                creds[k.strip()] = v.strip()
    return creds


def ensure_release_keystore(log):
    """Returns (keystore_path, password, alias). Creates the production
    release keystore once; credentials stay local under signing/ (0600)."""
    ks_dir = PROJECT / "signing"
    ks_dir.mkdir(exist_ok=True)
    ks = ks_dir / "appforge-release.keystore"
    cred_file = ks_dir / "release-credentials.txt"
    b64_file = ks_dir / "keystore-base64.txt"
    env_pass = os.environ.get("APPFORGE_RELEASE_KS_PASS", "")
    if ks.exists():
        creds = _read_credentials(cred_file)
        password = env_pass or creds.get("KEYSTORE_PASSWORD", "")
        if not password:
            raise RuntimeError(
                "مفتاح الإصدار موجود لكن كلمة مروره غير معروفة: ضعها في "
                "signing/release-credentials.txt أو APPFORGE_RELEASE_KS_PASS")
        return ks, password, creds.get("KEY_ALIAS", RELEASE_ALIAS)
    password = env_pass or "".join(
        _secrets.choice(string.ascii_letters + string.digits) for _ in range(32))
    log("إنشاء مفتاح توقيع إنتاج AppForge (يبقى محليًا ولا يُرفع أبدًا)")
    _run([JAVA_HOME / "bin/keytool", "-genkeypair", "-keystore", ks,
          "-storepass", password, "-keypass", password, "-alias", RELEASE_ALIAS,
          "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000",
          "-dname", "CN=KH AppForge,O=KH,C=EG"], log)
    ks.chmod(0o600)
    cred_file.write_text(
        "# KH AppForge production signing credentials — keep private, never commit.\n"
        "# GitHub: repo Settings -> Secrets and variables -> Actions -> add these 4 secrets.\n"
        "# KEYSTORE_BASE64 value is in keystore-base64.txt (same folder).\n"
        f"KEYSTORE_PASSWORD={password}\n"
        f"KEY_ALIAS={RELEASE_ALIAS}\n"
        f"KEY_PASSWORD={password}\n", encoding="utf-8")
    cred_file.chmod(0o600)
    b64_file.write_text(base64.b64encode(ks.read_bytes()).decode() + "\n", encoding="utf-8")
    b64_file.chmod(0o600)
    log("بيانات اعتماد التوقيع محفوظة محليًا في signing/ (صلاحيات 600)")
    return ks, password, RELEASE_ALIAS


def build_apk(spec, workdir, log, stage):
    """Returns Path of signed APK. workdir is the per-job directory."""
    workdir = Path(workdir)
    src_dir = workdir / "src" / Path(*spec["package"].split("."))
    src_dir.mkdir(parents=True, exist_ok=True)
    (src_dir / "MainActivity.java").write_text(android_gen.java_source(spec), encoding="utf-8")
    (workdir / "AndroidManifest.xml").write_text(android_gen.manifest_xml(spec), encoding="utf-8")
    # Generated launcher icons at every mipmap density.
    res_dir = workdir / "res"
    for density, png in icon.icon_pngs(spec).items():
        d = res_dir / f"mipmap-{density}"
        d.mkdir(parents=True, exist_ok=True)
        (d / "ic_launcher.png").write_bytes(png)
    log(f"أيقونة مولّدة للقالب «{spec['template_label']}» بلون {spec['color']} (5 كثافات)")
    classes = workdir / "classes"; dex = workdir / "dex"
    classes.mkdir(exist_ok=True); dex.mkdir(exist_ok=True)

    stage("compile")
    log("تجميع Java (javac)…")
    _run([JAVA_HOME / "bin/javac", "-encoding", "UTF-8", "-cp", AJAR,
          "-d", classes, src_dir / "MainActivity.java"], log)
    log("تحويل إلى DEX (d8)…")
    class_files = list(classes.rglob("*.class"))
    _run([BT / "d8", "--lib", AJAR, "--output", dex] + class_files, log)
    log("تجميع الموارد والأيقونات (aapt2 compile)…")
    compiled = workdir / "compiled-res"
    compiled.mkdir(exist_ok=True)
    _run([BT / "aapt2", "compile", "--dir", res_dir, "-o", compiled], log)
    flat_files = sorted(compiled.glob("*.flat"))
    if not flat_files:
        raise RuntimeError("aapt2 compile لم ينتج موارد مجمعة")
    log("ربط الموارد (aapt2 link)…")
    unsigned = workdir / "app-unsigned.apk"
    _run([BT / "aapt2", "link", "-o", unsigned, "-I", AJAR,
          "--manifest", workdir / "AndroidManifest.xml",
          "--min-sdk-version", "21", "--target-sdk-version", "35",
          "--version-code", str(spec["version_code"]),
          "--version-name", spec["version_name"]] + flat_files, log)
    with zipfile.ZipFile(unsigned, "a", zipfile.ZIP_DEFLATED) as z:
        z.write(dex / "classes.dex", "classes.dex")

    stage("sign")
    ks, ks_pass, ks_alias = ensure_release_keystore(log)
    aligned = workdir / "app-aligned.apk"
    final = workdir / "app.apk"
    _run([BT / "zipalign", "-f", "4", unsigned, aligned], log)
    log(f"توقيع إنتاج APK (v1+v2+v3، alias={ks_alias})…")
    _run([BT / "apksigner", "sign", "--ks", ks, "--ks-key-alias", ks_alias,
          "--ks-pass", "pass:" + ks_pass,
          "--key-pass", "pass:" + ks_pass,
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
