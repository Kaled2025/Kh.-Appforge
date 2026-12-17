package com.kh.appforge;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.view.View;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.TextView;
import android.widget.Toast;
import org.json.JSONObject;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

/** KH AppForge client v1.0 — sends a build job to an AppForge server,
 *  follows its stages, and downloads the resulting signed APK.
 *  The build itself runs on the server; a valid server address is required. */
public class MainActivity extends Activity {
    static final int PRIMARY = 0xFF0E7C66;
    EditText serverIn, nameIn, descIn;
    Spinner templateSp;
    TextView status;
    Button downloadBtn;
    String jobId = null;
    volatile boolean polling = false;
    final String[] tplKeys = {"auto", "tasks", "notes", "expenses", "habits", "catalog", "booking"};
    final String[] tplLabels = {"تلقائي من الوصف", "مهام وقوائم", "ملاحظات", "مصروفات وحسابات",
            "عادات وتتبع يومي", "كتالوج / متجر بسيط", "حجز ومواعيد"};

    int dp(int v) { return (int) (v * getResources().getDisplayMetrics().density); }

    GradientDrawable bg(int color, int radius) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color); g.setCornerRadius(dp(radius));
        return g;
    }

    TextView tv(String s, int size, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s); t.setTextSize(size); t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }

    EditText field(String hint, boolean multi) {
        EditText e = new EditText(this);
        e.setHint(hint); e.setTextSize(15);
        e.setBackground(bg(0xFFFFFFFF, 10));
        e.setPadding(dp(12), dp(10), dp(12), dp(10));
        if (multi) e.setMinLines(3);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, dp(4), 0, dp(8)); e.setLayoutParams(lp);
        return e;
    }

    Button btn(String s, int color) {
        Button b = new Button(this);
        b.setText(s); b.setTextColor(0xFFFFFFFF); b.setTextSize(15);
        b.setBackground(bg(color, 10)); b.setAllCaps(false);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, dp(6), 0, dp(6)); b.setLayoutParams(lp);
        return b;
    }

    String server() {
        String s = serverIn.getText().toString().trim();
        while (s.endsWith("/")) s = s.substring(0, s.length() - 1);
        return s;
    }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().getDecorView().setLayoutDirection(View.LAYOUT_DIRECTION_RTL);
        SharedPreferences sp = getSharedPreferences("appforge", MODE_PRIVATE);

        ScrollView scroll = new ScrollView(this);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(16), dp(16), dp(24));
        root.setBackgroundColor(0xFFF4F6F5);
        scroll.addView(root);

        LinearLayout head = new LinearLayout(this);
        head.setOrientation(LinearLayout.VERTICAL);
        head.setBackground(bg(PRIMARY, 16));
        head.setPadding(dp(18), dp(18), dp(18), dp(18));
        head.addView(tv("KH AppForge — مصنع التطبيقات", 22, 0xFFFFFFFF, true));
        head.addView(tv("اكتب فكرة تطبيقك، والخادم يولّد الكود ويبنيه ويسلّمك APK موقّعًا تثبّته وتشاركه.",
                14, 0xFFE8F2EF, false));
        head.addView(tv("الإصدار 1.0 • البناء يتم على الخادم — يلزم عنوان خادم AppForge صالح",
                12, 0xFFD6E8E2, false));
        root.addView(head);

        root.addView(tv("عنوان الخادم (مثال http://192.168.1.10:8877)", 14, 0xFF14201C, true));
        serverIn = field("http://…:8877", false);
        serverIn.setText(sp.getString("server", ""));
        root.addView(serverIn);

        Button testBtn = btn("اختبار الاتصال بالخادم", 0xFF546E64);
        testBtn.setOnClickListener(v -> testServer());
        root.addView(testBtn);

        root.addView(tv("اسم التطبيق", 14, 0xFF14201C, true));
        nameIn = field("مثال: مهام عيادة نسل", false);
        root.addView(nameIn);
        root.addView(tv("وصف الفكرة", 14, 0xFF14201C, true));
        descIn = field("مثال: تطبيق مهام لتنظيم مواعيد وحجوزات العيادة", true);
        root.addView(descIn);
        root.addView(tv("النوع", 14, 0xFF14201C, true));
        templateSp = new Spinner(this);
        templateSp.setAdapter(new ArrayAdapter<>(this,
                android.R.layout.simple_spinner_dropdown_item, tplLabels));
        root.addView(templateSp);

        Button buildBtn = btn("ابنِ التطبيق الآن", PRIMARY);
        buildBtn.setOnClickListener(v -> submit());
        root.addView(buildBtn);

        status = tv("الحالة: بانتظار طلبك.", 15, 0xFF14201C, false);
        status.setPadding(0, dp(12), 0, dp(6));
        root.addView(status);

        downloadBtn = btn("⬇ تحميل الـ APK الناتج", 0xFF14201C);
        downloadBtn.setEnabled(false);
        downloadBtn.setAlpha(0.4f);
        downloadBtn.setOnClickListener(v -> {
            if (jobId == null) return;
            startActivity(new Intent(Intent.ACTION_VIEW,
                    Uri.parse(server() + "/api/builds/" + jobId + "/apk")));
        });
        root.addView(downloadBtn);

        root.addView(tv("المحرك الفوري يبني APK أصليًا على الخادم خلال ثوانٍ. "
                + "بناء Flutter الكامل يتم على عامل Flutter ويأخذ ١٠–٢٠ دقيقة لأول مرة.",
                13, 0xFF5A6B64, false));
        setContentView(scroll);
    }

    void setStatus(String s) { runOnUiThread(() -> status.setText("الحالة: " + s)); }

    String http(String method, String url, String json) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(10000); c.setReadTimeout(30000);
        c.setRequestMethod(method);
        if (json != null) {
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            try (OutputStream os = c.getOutputStream()) {
                os.write(json.getBytes(StandardCharsets.UTF_8));
            }
        }
        BufferedReader r = new BufferedReader(new InputStreamReader(
                c.getResponseCode() < 400 ? c.getInputStream() : c.getErrorStream(),
                StandardCharsets.UTF_8));
        StringBuilder sb = new StringBuilder(); String line;
        while ((line = r.readLine()) != null) sb.append(line);
        if (c.getResponseCode() >= 400) throw new Exception("HTTP " + c.getResponseCode() + ": " + sb);
        return sb.toString();
    }

    void saveServer() {
        getSharedPreferences("appforge", MODE_PRIVATE).edit()
                .putString("server", server()).apply();
    }

    void testServer() {
        if (server().isEmpty()) { toast("اكتب عنوان الخادم أولًا"); return; }
        saveServer();
        setStatus("جارٍ اختبار الاتصال…");
        new Thread(() -> {
            try {
                JSONObject h = new JSONObject(http("GET", server() + "/api/health", null));
                setStatus("الخادم يعمل ✓ الإصدار " + h.optString("version")
                        + " • الوضع: " + h.optString("mode"));
            } catch (Exception e) {
                setStatus("تعذّر الاتصال: " + e.getMessage());
            }
        }).start();
    }

    void submit() {
        if (server().isEmpty()) { toast("اكتب عنوان الخادم أولًا — البناء يتم على الخادم"); return; }
        if (nameIn.getText().toString().trim().isEmpty()
                && descIn.getText().toString().trim().isEmpty()) {
            toast("اكتب اسم التطبيق أو وصفه"); return;
        }
        saveServer();
        downloadBtn.setEnabled(false); downloadBtn.setAlpha(0.4f);
        setStatus("جارٍ إرسال طلب البناء…");
        new Thread(() -> {
            try {
                JSONObject body = new JSONObject();
                body.put("name", nameIn.getText().toString().trim());
                body.put("description", descIn.getText().toString().trim());
                body.put("template", tplKeys[templateSp.getSelectedItemPosition()]);
                body.put("color", "#0e7c66");
                body.put("engine", "both");
                JSONObject resp = new JSONObject(http("POST", server() + "/api/builds", body.toString()));
                jobId = resp.getString("id");
                poll();
            } catch (Exception e) {
                setStatus("فشل الإرسال: " + e.getMessage());
            }
        }).start();
    }

    void poll() {
        if (polling) return;
        polling = true;
        new Thread(() -> {
            try {
                for (int i = 0; i < 240; i++) {
                    JSONObject j = new JSONObject(http("GET", server() + "/api/builds/" + jobId, null));
                    String stage = j.optString("stage");
                    String label;
                    switch (stage) {
                        case "queued": label = "في الانتظار"; break;
                        case "planning": label = "تخطيط"; break;
                        case "generating": label = "توليد كود"; break;
                        case "compile": label = "تجميع"; break;
                        case "sign": label = "توقيع"; break;
                        case "done": label = "تم ✓ الـ APK جاهز للتحميل"; break;
                        case "failed": label = "فشل — راجع سجل البناء في واجهة الويب"; break;
                        default: label = stage;
                    }
                    setStatus(label);
                    if ("done".equals(stage)) {
                        runOnUiThread(() -> {
                            downloadBtn.setEnabled(true); downloadBtn.setAlpha(1f);
                            toast("تم البناء ✓ اضغط تحميل الـ APK");
                        });
                        break;
                    }
                    if ("failed".equals(stage)) break;
                    Thread.sleep(2500);
                }
            } catch (Exception e) {
                setStatus("تعذّرت متابعة الحالة: " + e.getMessage());
            } finally { polling = false; }
        }).start();
    }

    void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_SHORT).show(); }
}
