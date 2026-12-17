#!/usr/bin/env python3
"""KH AppForge v1.1 — web server (Python stdlib only).

Run:  python3 server.py            (http://127.0.0.1:8765)
Env:  HOST, PORT, APPFORGE_AI_KEY / APPFORGE_AI_BASE / APPFORGE_AI_MODEL,
      APPFORGE_RELEASE_KS_PASS, APPFORGE_JAVA_HOME, APPFORGE_ANDROID_SDK
Engines: "instant" = native Java APK built here now; "flutter" = Flutter
source zip for a Flutter worker/server; "both" = both artifacts.
One build at a time (queue), per-build timeout in the builder.
"""
import json
import os
import queue
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import base64

from appforge import ai_client, builder, flutter_pkg, icon, spec as spec_mod

ROOT = Path(__file__).resolve().parent
BUILDS = ROOT / "data" / "builds"
BUILDS.mkdir(parents=True, exist_ok=True)
JOBS_FILE = ROOT / "data" / "jobs.json"

jobs = {}
jobs_lock = threading.Lock()
work_q = queue.Queue()

STAGES = {
    "queued": "في الانتظار", "planning": "تخطيط", "generating": "توليد كود",
    "compile": "تجميع", "sign": "توقيع", "done": "تم", "failed": "فشل",
}


def save_jobs():
    with jobs_lock:
        JOBS_FILE.write_text(json.dumps(list(jobs.values()), ensure_ascii=False), encoding="utf-8")


def load_jobs():
    if JOBS_FILE.exists():
        try:
            for j in json.loads(JOBS_FILE.read_text(encoding="utf-8")):
                if j["stage"] not in ("done", "failed"):
                    j["stage"] = "failed"
                    j["log"].append("توقفت المهمة بسبب إعادة تشغيل الخادم")
                jobs[j["id"]] = j
        except Exception:
            pass


def run_job(job):
    jid = job["id"]
    workdir = BUILDS / jid
    workdir.mkdir(parents=True, exist_ok=True)

    def log(msg):
        job["log"].append(str(msg))
        save_jobs()

    def stage(s):
        job["stage"] = s
        log("— " + STAGES.get(s, s))
        save_jobs()

    try:
        stage("planning")
        sp = spec_mod.analyze(job["name"], job["description"], job["template"], job["color"])
        job["spec"] = {k: sp[k] for k in ("app_name", "template", "template_label",
                                          "color", "slug", "package", "version_name")}
        job["spec"]["icon"] = ("data:image/png;base64,"
                               + base64.b64encode(icon.preview_png(sp, 96)).decode())
        log(f"الهوية: «{sp['app_name']}» • {sp['package']} • القالب: {sp['template_label']} "
            f"• أيقونة مولّدة بلون {sp['color']} • الوضع: {ai_client.mode_label()}")
        stage("generating")
        if job["engine"] in ("flutter", "both"):
            zip_bytes, source = flutter_pkg.make_flutter_zip(sp, log)
            (workdir / "flutter-source.zip").write_bytes(zip_bytes)
            job["flutter_zip"] = True
            job["code_source"] = source
        if job["engine"] in ("instant", "both"):
            log("محرك APK الفوري (أصلي Java) — بناء حقيقي الآن…")
            apk = builder.build_apk(sp, workdir, log, stage)
            job["apk"] = True
            job["apk_size"] = apk.stat().st_size
        else:
            log("محرك Flutter: الحزمة جاهزة للبناء على خادم Flutter (10–20 دقيقة لأول بناء). "
                "لم يُبنَ APK Flutter على هذا الخادم.")
        job["stage"] = "done"
        job["finished"] = time.time()
        log("— تم ✓")
    except Exception as exc:
        job["stage"] = "failed"
        job["error"] = str(exc)[:2000]
        log("فشل: " + str(exc)[:2000])
    save_jobs()


def worker():
    while True:
        job = work_q.get()
        try:
            run_job(job)
        finally:
            work_q.task_done()


UI = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>KH AppForge — مصنع التطبيقات</title>
<style>
body{font-family:system-ui,'Segoe UI',Tahoma,sans-serif;background:#f2f5f4;color:#14201c;margin:0}
.wrap{max-width:860px;margin:0 auto;padding:20px 16px 60px}
.hero{background:linear-gradient(135deg,#0e7c66,#0a5c4c);color:#fff;border-radius:18px;padding:26px}
.hero h1{margin:0 0 6px;font-size:30px}.hero p{margin:4px 0;opacity:.92}
.badge{display:inline-block;background:rgba(255,255,255,.18);border-radius:99px;padding:3px 12px;font-size:13px;margin-inline-end:6px}
.card{background:#fff;border-radius:16px;padding:20px;margin-top:16px;box-shadow:0 2px 10px rgba(0,0,0,.06)}
label{display:block;font-weight:700;margin:12px 0 5px}
input,textarea,select{width:100%;box-sizing:border-box;padding:11px;border:1px solid #cfdad5;border-radius:10px;font-size:15px;font-family:inherit}
.row{display:flex;gap:12px}.row>div{flex:1}
button{background:#0e7c66;color:#fff;border:0;border-radius:11px;padding:13px 22px;font-size:16px;font-weight:700;cursor:pointer;margin-top:16px}
button:disabled{opacity:.5;cursor:wait}
a.dl{display:inline-block;background:#14201c;color:#fff;text-decoration:none;border-radius:10px;padding:9px 16px;margin:6px 0 0 8px;font-weight:700}
.job{border:1px solid #e2eae6;border-radius:12px;padding:14px;margin-top:12px}
.stage{font-weight:800;color:#0e7c66}.stage.failed{color:#b3261e}
pre{background:#0f1a16;color:#c9e8dc;border-radius:10px;padding:12px;overflow:auto;max-height:240px;font-size:12.5px;direction:ltr;text-align:left;white-space:pre-wrap}
.small{color:#5a6b64;font-size:13px}
</style></head><body><div class="wrap">
<div class="hero">
<h1>KH AppForge — مصنع التطبيقات</h1>
<p>اكتب فكرة تطبيقك، فيولّد النظام الكود ويبنيه بناءً حقيقيًا ويسلّمك ملف APK موقّع تثبّته وتشاركه — لا صفحة ويب.</p>
<span class="badge">الإصدار v1.1</span><span class="badge" id="mode">…</span>
<span class="badge">APK فوري: بناء هنا الآن</span><span class="badge">Flutter: مصدر + عامل خادم</span>
<span class="badge">اسم وحزمة وأيقونة لكل تطبيق</span><span class="badge">توقيع إنتاج</span>
</div>

<div class="card">
<h2>ابنِ تطبيقك</h2>
<label>اسم التطبيق</label><input id="name" maxlength="60" placeholder="مثال: مهام عيادة نسل">
<label>وصف الفكرة</label><textarea id="desc" rows="3" maxlength="600" placeholder="مثال: تطبيق مهام لعيادة لتنظيم حجوزات ومواعيد المرضى ومتابعة الحالات"></textarea>
<div class="row">
<div><label>النوع</label><select id="template">
<option value="auto">تلقائي من الوصف</option>
<option value="tasks">مهام وقوائم</option><option value="notes">ملاحظات</option>
<option value="expenses">مصروفات وحسابات</option><option value="habits">عادات وتتبع يومي</option>
<option value="catalog">كتالوج / متجر بسيط</option><option value="booking">حجز ومواعيد</option>
</select></div>
<div><label>لون التطبيق</label><input id="color" type="color" value="#0e7c66"></div>
<div><label>المحرك</label><select id="engine">
<option value="both">APK فوري + مصدر Flutter</option>
<option value="instant">APK فوري فقط (أصلي)</option>
<option value="flutter">مصدر Flutter فقط (لبناء خادم ١٠–٢٠ د)</option>
</select></div>
</div>
<button id="go" onclick="submitBuild()">ابنِ التطبيق الآن</button>
<p class="small">المحرك الفوري يبني APK أصليًا (Java) هنا خلال ثوانٍ. محرك Flutter يسلّم حزمة مصدر كاملة تُبنى على خادم Flutter — أول بناء ١٠–٢٠ دقيقة. الوضع الحالي يظهر بالأعلى بصدق: «قوالب ذكية» أو «AI كامل» حسب توفر مفتاح AI في بيئة الخادم.</p>
</div>

<div class="card"><h2>البناءات</h2><div id="jobs"><p class="small">لا بناءات بعد.</p></div></div>
</div>
<script>
const STAGES={queued:'في الانتظار',planning:'تخطيط',generating:'توليد كود',compile:'تجميع',sign:'توقيع',done:'تم ✓',failed:'فشل'};
async function refresh(){
  const h=await (await fetch('/api/health')).json();
  document.getElementById('mode').textContent='الوضع: '+h.mode+' • v'+h.version;
  const list=await (await fetch('/api/builds')).json();
  const box=document.getElementById('jobs');
  if(!list.length){box.innerHTML='<p class="small">لا بناءات بعد.</p>';return;}
  box.innerHTML=list.map(j=>`
   <div class="job">
    <div style="display:flex;gap:12px;align-items:center">
    ${j.spec&&j.spec.icon?`<img src="${j.spec.icon}" width="52" height="52" style="border-radius:12px" alt="أيقونة التطبيق">`:''}
    <div><b>${esc(j.spec?j.spec.app_name:j.name)}</b> — <span class="stage ${j.stage}">${STAGES[j.stage]||j.stage}</span>
    <div class="small" dir="ltr" style="text-align:right">${j.spec?esc(j.spec.package):''}</div>
    <div class="small">${j.spec?('قالب: '+esc(j.spec.template_label)+' • لون: '+esc(j.spec.color)+' • إصدار التطبيق v'+esc(j.spec.version_name)):''}</div></div></div>
    ${j.apk?`<a class="dl" href="/api/builds/${j.id}/apk">⬇ تحميل APK (${Math.round(j.apk_size/1024)} KB)</a>`:''}
    ${j.flutter_zip?`<a class="dl" href="/api/builds/${j.id}/flutter.zip">⬇ مصدر Flutter (zip)</a>`:''}
    ${j.code_source?`<div class="small">مصدر الكود: ${esc(j.code_source)}</div>`:''}
    <pre>${esc(j.log.join('\n'))}</pre>
   </div>`).join('');
}
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
async function submitBuild(){
  const btn=document.getElementById('go');btn.disabled=true;btn.textContent='جارٍ الإرسال…';
  try{
    const r=await fetch('/api/builds',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
      name:document.getElementById('name').value,
      description:document.getElementById('desc').value,
      template:document.getElementById('template').value,
      color:document.getElementById('color').value,
      engine:document.getElementById('engine').value})});
    if(!r.ok) alert('خطأ: '+(await r.text()));
  }finally{btn.disabled=false;btn.textContent='ابنِ التطبيق الآن';refresh();}
}
refresh();setInterval(refresh,2500);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path, ctype, filename):
        data = Path(path).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parts = [p for p in self.path.split("/") if p]
        if self.path in ("/", "/index.html"):
            body = UI.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/health":
            self.send_json({"ok": True, "version": spec_mod.VERSION,
                            "mode": ai_client.mode_label(), "ai": ai_client.ai_enabled()})
        elif self.path == "/api/templates":
            self.send_json({k: v["label"] for k, v in spec_mod.TEMPLATES.items()})
        elif self.path == "/api/builds":
            with jobs_lock:
                lst = sorted(jobs.values(), key=lambda j: -j["created"])
            self.send_json(lst)
        elif len(parts) == 3 and parts[:2] == ["api", "builds"]:
            job = jobs.get(parts[2])
            self.send_json(job or {"error": "not found"}, 200 if job else 404)
        elif len(parts) == 4 and parts[:2] == ["api", "builds"] and parts[3] in ("apk", "flutter.zip"):
            job = jobs.get(parts[2])
            fname = "app.apk" if parts[3] == "apk" else "flutter-source.zip"
            path = BUILDS / parts[2] / fname
            if job and path.exists():
                ctype = "application/vnd.android.package-archive" if parts[3] == "apk" else "application/zip"
                self.send_file(path, ctype, fname)
            else:
                self.send_json({"error": "not ready"}, 404)
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        if self.path != "/api/builds":
            return self.send_json({"error": "not found"}, 404)
        length = int(self.headers.get("Content-Length", 0))
        if length > 20000:
            return self.send_json({"error": "طلب كبير"}, 413)
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return self.send_json({"error": "JSON غير صالح"}, 400)
        name = spec_mod.clean_text(data.get("name", ""), 60)
        desc = spec_mod.clean_text(data.get("description", ""), 600)
        if not name and not desc:
            return self.send_json({"error": "اكتب اسم التطبيق أو وصفه"}, 400)
        engine = data.get("engine", "both")
        if engine not in ("instant", "flutter", "both"):
            engine = "both"
        job = {
            "id": uuid.uuid4().hex[:12], "name": name or "تطبيقي",
            "description": desc, "template": data.get("template", "auto"),
            "color": data.get("color", ""), "engine": engine,
            "stage": "queued", "log": ["استُلم الطلب — في الانتظار"],
            "apk": False, "flutter_zip": False, "created": time.time(),
        }
        with jobs_lock:
            jobs[job["id"]] = job
        save_jobs()
        work_q.put(job)
        self.send_json({"id": job["id"], "stage": "queued"}, 201)


if __name__ == "__main__":
    load_jobs()
    threading.Thread(target=worker, daemon=True).start()
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8765"))
    print(f"KH AppForge v{spec_mod.VERSION} — http://{host}:{port} — الوضع: {ai_client.mode_label()}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
