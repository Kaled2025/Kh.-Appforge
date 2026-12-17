"""Optional AI code generation hook (OpenAI-compatible).

Reads key/endpoint/model ONLY from environment variables:
  APPFORGE_AI_KEY, APPFORGE_AI_BASE (default https://api.openai.com/v1),
  APPFORGE_AI_MODEL (default gpt-4o-mini)
No key is ever read from files or embedded. Without a key the system runs
in honest "smart templates" mode. AI output is validated and, on any
failure, generation falls back to templates. AI-generated code is only
placed in the Flutter source package / built inside the isolated Flutter
worker container — it is never executed on this host.
"""
import json
import os
import urllib.request


def ai_enabled():
    return bool(os.environ.get("APPFORGE_AI_KEY", "").strip())


def mode_label():
    return "AI كامل" if ai_enabled() else "قوالب ذكية"


def validate_dart(code):
    if not code or not (800 < len(code) < 120000):
        return False, "حجم الكود خارج الحدود"
    for needle in ("MaterialApp", "void main", "class "):
        if needle not in code:
            return False, "ينقصه " + needle
    for banned in ("dart:io", "Process.", "Process.run", "Socket", "HttpServer"):
        if banned in code:
            return False, "يحتوي عنصرًا محظورًا: " + banned
    if code.count("{") != code.count("}"):
        return False, "أقواس غير متوازنة"
    return True, "ok"


def generate_dart(spec, log):
    """Return (dart_code, source_label). Falls back to (None, reason)."""
    key = os.environ.get("APPFORGE_AI_KEY", "").strip()
    if not key:
        return None, "لا مفتاح AI في البيئة — قوالب ذكية"
    base = os.environ.get("APPFORGE_AI_BASE", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("APPFORGE_AI_MODEL", "gpt-4o-mini")
    prompt = (
        "Write a complete single-file Flutter app in Dart (lib/main.dart) for: "
        f"{spec['description'] or spec['app_name']}. App name: {spec['app_name']}. "
        f"Primary color {spec['color']}. Arabic RTL UI. Features: add/edit/delete items, "
        "toggle done state, search, persist with shared_preferences package only. "
        f"No dart:io, no network. Show version {spec['version_name']} on the home screen. "
        "Reply with Dart code only, no markdown fences."
    )
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
    }).encode("utf-8")
    req = urllib.request.Request(
        base + "/chat/completions", data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
    )
    try:
        log(f"طلب توليد كود Dart من نموذج {model} …")
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        code = data["choices"][0]["message"]["content"].strip()
        if code.startswith("```"):
            code = code.strip("`")
            code = code[code.find("\n") + 1:] if "\n" in code else code
        ok, why = validate_dart(code)
        if not ok:
            log("فشل تحقق كود AI (" + why + ") — رجوع للقوالب")
            return None, "فشل تحقق كود AI: " + why
        log("كود AI اجتاز التحقق الأساسي")
        return code, "AI كامل (" + model + ")"
    except Exception as exc:  # network, auth, shape — all fall back
        log("تعذّر توليد AI (" + type(exc).__name__ + ") — رجوع للقوالب")
        return None, "تعذّر توليد AI: " + type(exc).__name__
