"""Generate a complete native Android (Java) app from a spec.

One robust generic CRUD app parameterized by the spec: add / edit /
delete / toggle state / search / persistent local storage
(SharedPreferences + JSON). Arabic RTL programmatic UI, no permissions.
All spec strings pass through java_escape — user text is data, never code.
"""
import json


def java_escape(s):
    out = []
    for ch in str(s):
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ord(ch) < 0x20:
            out.append("\\u%04x" % ord(ch))
        else:
            out.append(ch)
    return "".join(out)


JAVA_TEMPLATE = r'''
package __PACKAGE__;

import android.app.Activity;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import org.json.JSONArray;
import org.json.JSONObject;
import java.util.ArrayList;

public class MainActivity extends Activity {
    static final String APP_NAME = "__APP_NAME__";
    static final String DESCRIPTION = "__DESCRIPTION__";
    static final String COLOR = "__COLOR__";
    static final String TITLE_LABEL = "__TITLE_LABEL__";
    static final String EXTRA_LABEL = "__EXTRA_LABEL__";
    static final String NOTE_LABEL = "__NOTE_LABEL__";
    static final String DONE_LABEL = "__DONE_LABEL__";
    static final String ADD_LABEL = "__ADD_LABEL__";
    static final String SUMMARY_LABEL = "__SUMMARY_LABEL__";
    static final boolean NUMERIC = __NUMERIC__;
    static final String SEEDS = "__SEEDS__";

    ArrayList<JSONObject> items = new ArrayList<>();
    LinearLayout listBox;
    TextView summary;
    EditText inTitle, inExtra, inNote, inSearch;
    Button addBtn;
    int editing = -1;
    int primary;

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

    EditText field(String hint) {
        EditText e = new EditText(this);
        e.setHint(hint); e.setTextSize(15);
        e.setBackground(bg(0xFFFFFFFF, 10));
        e.setPadding(dp(12), dp(10), dp(12), dp(10));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, dp(4), 0, dp(4)); e.setLayoutParams(lp);
        return e;
    }

    Button btn(String s, int color) {
        Button b = new Button(this);
        b.setText(s); b.setTextColor(0xFFFFFFFF); b.setTextSize(14);
        b.setBackground(bg(color, 10)); b.setAllCaps(false);
        return b;
    }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().getDecorView().setLayoutDirection(View.LAYOUT_DIRECTION_RTL);
        primary = Color.parseColor(COLOR);
        load();

        ScrollView scroll = new ScrollView(this);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(16), dp(16), dp(24));
        root.setBackgroundColor(0xFFF4F6F5);
        scroll.addView(root);

        LinearLayout head = new LinearLayout(this);
        head.setOrientation(LinearLayout.VERTICAL);
        head.setBackground(bg(primary, 16));
        head.setPadding(dp(18), dp(18), dp(18), dp(18));
        head.addView(tv(APP_NAME, 24, 0xFFFFFFFF, true));
        if (DESCRIPTION.length() > 0) head.addView(tv(DESCRIPTION, 14, 0xFFE8F2EF, false));
        head.addView(tv("الإصدار __VERSION__ • بُني بـ KH AppForge", 12, 0xFFD6E8E2, false));
        root.addView(head);

        summary = tv("", 15, primary, true);
        summary.setPadding(0, dp(14), 0, dp(6));
        root.addView(summary);

        inSearch = field("بحث…");
        inSearch.addTextChangedListener(new TextWatcher() {
            public void afterTextChanged(Editable e) { render(); }
            public void beforeTextChanged(CharSequence s, int a, int c, int d) {}
            public void onTextChanged(CharSequence s, int a, int c, int d) {}
        });
        root.addView(inSearch);

        LinearLayout form = new LinearLayout(this);
        form.setOrientation(LinearLayout.VERTICAL);
        form.setBackground(bg(0xFFFFFFFF, 14));
        form.setPadding(dp(14), dp(10), dp(14), dp(14));
        LinearLayout.LayoutParams flp = new LinearLayout.LayoutParams(-1, -2);
        flp.setMargins(0, dp(10), 0, dp(6)); form.setLayoutParams(flp);
        inTitle = field(TITLE_LABEL);
        inExtra = field(EXTRA_LABEL);
        if (NUMERIC) inExtra.setInputType(8194); // number | decimal
        inNote = field(NOTE_LABEL);
        form.addView(inTitle); form.addView(inExtra); form.addView(inNote);
        addBtn = btn(ADD_LABEL, primary);
        addBtn.setOnClickListener(v -> saveItem());
        form.addView(addBtn);
        root.addView(form);

        listBox = new LinearLayout(this);
        listBox.setOrientation(LinearLayout.VERTICAL);
        root.addView(listBox);
        setContentView(scroll);
        render();
    }

    void saveItem() {
        String title = inTitle.getText().toString().trim();
        if (title.isEmpty()) { Toast.makeText(this, "اكتب " + TITLE_LABEL + " أولًا", Toast.LENGTH_SHORT).show(); return; }
        try {
            JSONObject o = editing >= 0 ? items.get(editing) : new JSONObject();
            o.put("t", title);
            o.put("x", inExtra.getText().toString().trim());
            o.put("n", inNote.getText().toString().trim());
            if (editing < 0) { o.put("d", false); items.add(0, o); }
            editing = -1; addBtn.setText(ADD_LABEL);
            inTitle.setText(""); inExtra.setText(""); inNote.setText("");
            persist(); render();
            Toast.makeText(this, "تم الحفظ", Toast.LENGTH_SHORT).show();
        } catch (Exception e) { Toast.makeText(this, "خطأ: " + e.getMessage(), Toast.LENGTH_SHORT).show(); }
    }

    void render() {
        if (listBox == null) return;
        listBox.removeAllViews();
        String q = inSearch == null ? "" : inSearch.getText().toString().trim().toLowerCase();
        int doneCount = 0; double total = 0; int shown = 0;
        for (int i = 0; i < items.size(); i++) {
            JSONObject o = items.get(i);
            String t = o.optString("t"), x = o.optString("x"), n = o.optString("n");
            boolean d = o.optBoolean("d");
            if (d) doneCount++;
            if (NUMERIC) { try { total += Double.parseDouble(x.replace(",", "")); } catch (Exception ignored) {} }
            if (!q.isEmpty() && !(t + " " + x + " " + n).toLowerCase().contains(q)) continue;
            shown++;
            final int idx = i;
            LinearLayout card = new LinearLayout(this);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setBackground(bg(0xFFFFFFFF, 14));
            card.setPadding(dp(14), dp(12), dp(14), dp(12));
            LinearLayout.LayoutParams clp = new LinearLayout.LayoutParams(-1, -2);
            clp.setMargins(0, dp(6), 0, dp(6)); card.setLayoutParams(clp);
            TextView title = tv((d ? "✓ " : "") + t, 17, d ? 0xFF8A9A94 : 0xFF14201C, true);
            card.addView(title);
            if (!x.isEmpty()) card.addView(tv(EXTRA_LABEL + ": " + x, 14, primary, false));
            if (!n.isEmpty()) card.addView(tv(n, 14, 0xFF4A5A54, false));
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setGravity(Gravity.END);
            Button toggle = btn(d ? "إلغاء: " + DONE_LABEL : DONE_LABEL, d ? 0xFF8A9A94 : primary);
            toggle.setOnClickListener(v -> { try { o.put("d", !o.optBoolean("d")); } catch (Exception ignored) {} persist(); render(); });
            Button edit = btn("تعديل", 0xFF546E64);
            edit.setOnClickListener(v -> {
                editing = idx; addBtn.setText("حفظ التعديل");
                inTitle.setText(t); inExtra.setText(x); inNote.setText(n);
                Toast.makeText(this, "عدّل ثم اضغط حفظ التعديل", Toast.LENGTH_SHORT).show();
            });
            Button del = btn("حذف", 0xFFB3261E);
            del.setOnClickListener(v -> { items.remove(idx); if (editing == idx) { editing = -1; addBtn.setText(ADD_LABEL); } persist(); render(); });
            row.addView(toggle); row.addView(edit); row.addView(del);
            card.addView(row);
            listBox.addView(card);
        }
        if (shown == 0) listBox.addView(tv("لا عناصر بعد — أضف أول عنصر من النموذج بالأعلى.", 15, 0xFF4A5A54, false));
        if (NUMERIC) summary.setText(SUMMARY_LABEL + ": " + trimNum(total) + " جنيه • العناصر: " + items.size());
        else summary.setText(SUMMARY_LABEL + ": " + doneCount + " من " + items.size());
    }

    String trimNum(double v) { return v == Math.floor(v) ? String.valueOf((long) v) : String.valueOf(v); }

    void load() {
        SharedPreferences sp = getSharedPreferences("appforge", MODE_PRIVATE);
        String raw = sp.getString("items", null);
        try {
            JSONArray arr = new JSONArray(raw == null ? SEEDS : raw);
            for (int i = 0; i < arr.length(); i++) {
                Object e = arr.get(i);
                if (e instanceof JSONArray) {
                    JSONArray a = (JSONArray) e;
                    JSONObject o = new JSONObject();
                    o.put("t", a.optString(0)); o.put("x", a.optString(1)); o.put("n", a.optString(2)); o.put("d", false);
                    items.add(o);
                } else items.add((JSONObject) e);
            }
        } catch (Exception ignored) {}
    }

    void persist() {
        JSONArray arr = new JSONArray();
        for (JSONObject o : items) arr.put(o);
        getSharedPreferences("appforge", MODE_PRIVATE).edit().putString("items", arr.toString()).apply();
    }
}
'''


def manifest_xml(spec):
    label = java_escape(spec["app_name"]).replace("&", "&amp;").replace("<", "&lt;")
    return f'''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{spec['package']}">
    <application android:label="{label}" android:icon="@mipmap/ic_launcher"
        android:roundIcon="@mipmap/ic_launcher" android:supportsRtl="true"
        android:theme="@android:style/Theme.Material.Light.NoActionBar">
        <activity android:name=".MainActivity" android:exported="true"
            android:configChanges="orientation|screenSize|keyboardHidden">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
'''


def java_source(spec):
    seeds_json = json.dumps(spec["seeds"], ensure_ascii=False)
    src = JAVA_TEMPLATE
    repl = {
        "__PACKAGE__": spec["package"],
        "__APP_NAME__": java_escape(spec["app_name"]),
        "__DESCRIPTION__": java_escape(spec["description"]),
        "__COLOR__": spec["color"],
        "__TITLE_LABEL__": java_escape(spec["title_label"]),
        "__EXTRA_LABEL__": java_escape(spec["extra_label"]),
        "__NOTE_LABEL__": java_escape(spec["note_label"]),
        "__DONE_LABEL__": java_escape(spec["done_label"]),
        "__ADD_LABEL__": java_escape(spec["add_label"]),
        "__SUMMARY_LABEL__": java_escape(spec["summary_label"]),
        "__NUMERIC__": "true" if spec["numeric"] else "false",
        "__VERSION__": spec["version_name"],
        "__SEEDS__": java_escape(seeds_json),
    }
    for k, v in repl.items():
        src = src.replace(k, v)
    return src
