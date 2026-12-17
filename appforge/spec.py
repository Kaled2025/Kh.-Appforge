"""KH AppForge — spec analysis: description -> structured app spec.

Templates only. The description is data, never code: it is stored as a
subtitle string and used for keyword template detection. Nothing from the
user input is interpolated into generated source except through strict
string escaping in the generators.
"""
import re

VERSION = "1.1"
VERSION_CODE = 2

TEMPLATES = {
    "tasks": {
        "label": "مهام وقوائم",
        "keywords": ["مهام", "مهمة", "قائمة", "قوائم", "todo", "task", "checklist", "تنظيم يوم"],
        "title_label": "المهمة", "extra_label": "الأولوية / الموعد", "note_label": "ملاحظات",
        "done_label": "أنجزت", "add_label": "إضافة مهمة", "numeric": False,
        "summary_label": "مهام منجزة",
        "seeds": [["مراجعة خطة اليوم", "عالية", ""], ["الاتصال بالعميل", "متوسطة", ""], ["تجهيز تقرير الأسبوع", "منخفضة", ""]],
    },
    "notes": {
        "label": "ملاحظات",
        "keywords": ["ملاحظات", "ملاحظة", "مذكرات", "أفكار", "notes", "note", "diary", "يوميات"],
        "title_label": "العنوان", "extra_label": "التصنيف", "note_label": "نص الملاحظة",
        "done_label": "مثبتة", "add_label": "إضافة ملاحظة", "numeric": False,
        "summary_label": "ملاحظات مثبتة",
        "seeds": [["فكرة مشروع", "أفكار", "اكتب التفاصيل هنا"], ["قائمة قراءة", "شخصي", ""], ["ملخص اجتماع", "عمل", ""]],
    },
    "expenses": {
        "label": "مصروفات وحسابات",
        "keywords": ["مصروفات", "مصروف", "حسابات", "ميزانية", "فلوس", "expense", "budget", "money", "فاتورة"],
        "title_label": "البند", "extra_label": "المبلغ (جنيه)", "note_label": "ملاحظات",
        "done_label": "مدفوع", "add_label": "إضافة مصروف", "numeric": True,
        "summary_label": "إجمالي المصروفات",
        "seeds": [["مواصلات", "150", ""], ["أدوات مكتبية", "320", ""], ["اشتراك إنترنت", "450", "شهري"]],
    },
    "habits": {
        "label": "عادات وتتبع يومي",
        "keywords": ["عادات", "عادة", "تتبع", "يومي", "habit", "tracker", "رياضة", "صلاة", "قراءة"],
        "title_label": "العادة", "extra_label": "الهدف اليومي", "note_label": "ملاحظات",
        "done_label": "تمت اليوم", "add_label": "إضافة عادة", "numeric": False,
        "summary_label": "عادات اكتملت اليوم",
        "seeds": [["قراءة ٢٠ دقيقة", "يوميًا", ""], ["مشي ٣٠ دقيقة", "يوميًا", ""], ["شرب الماء", "٨ أكواب", ""]],
    },
    "catalog": {
        "label": "كتالوج / متجر بسيط",
        "keywords": ["متجر", "كتالوج", "منتجات", "منتج", "بيع", "shop", "store", "catalog", "قائمة أسعار"],
        "title_label": "اسم المنتج", "extra_label": "السعر (جنيه)", "note_label": "الوصف",
        "done_label": "متاح", "add_label": "إضافة منتج", "numeric": True,
        "summary_label": "قيمة المنتجات المتاحة",
        "seeds": [["منتج تجريبي ١", "199", "وصف قصير"], ["منتج تجريبي ٢", "349", "وصف قصير"], ["منتج تجريبي ٣", "99", "وصف قصير"]],
    },
    "booking": {
        "label": "حجز ومواعيد",
        "keywords": ["حجز", "مواعيد", "موعد", "عيادة", "كشف", "booking", "appointment", "clinic", "استشارة"],
        "title_label": "اسم العميل / الحالة", "extra_label": "التاريخ والوقت", "note_label": "ملاحظات",
        "done_label": "مؤكد", "add_label": "إضافة حجز", "numeric": False,
        "summary_label": "حجوزات مؤكدة",
        "seeds": [["حجز تجريبي ١", "السبت ٤ عصرًا", ""], ["حجز تجريبي ٢", "الأحد ٥ عصرًا", ""], ["متابعة", "الثلاثاء ٦ عصرًا", ""]],
    },
}

COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
DEFAULT_COLOR = "#0E7C66"


def clean_text(value, limit):
    if not isinstance(value, str):
        return ""
    value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value).strip()
    return value[:limit]


def detect_template(description):
    text = description.lower()
    best, best_score = "tasks", 0
    for key, tpl in TEMPLATES.items():
        score = sum(1 for kw in tpl["keywords"] if kw.lower() in text)
        if score > best_score:
            best, best_score = key, score
    return best


WORD_MAP = {
    "مهام": "tasks", "مهمة": "task", "قائمة": "list", "قوائم": "lists",
    "عيادة": "clinic", "نسل": "nasl", "حجز": "booking", "حجوزات": "bookings",
    "مواعيد": "appointments", "موعد": "appointment", "كشف": "checkup",
    "استشارة": "consult", "مرضى": "patients", "مريض": "patient",
    "حالات": "cases", "حالة": "case", "متابعة": "followup",
    "ملاحظات": "notes", "ملاحظة": "note", "مذكرات": "diary", "يوميات": "diary",
    "أفكار": "ideas", "فكرة": "idea",
    "مصروفات": "expenses", "مصروفاتي": "expenses", "مصروف": "expense",
    "حسابات": "accounts", "ميزانية": "budget", "فلوس": "money",
    "فواتير": "invoices", "فاتورة": "invoice", "ديون": "debts",
    "ادخار": "savings", "استثمار": "investment", "مبيعات": "sales",
    "عادات": "habits", "عادة": "habit", "تتبع": "tracker", "يومي": "daily",
    "يومية": "daily", "رياضة": "sport", "قراءة": "reading", "صلاة": "prayer",
    "متجر": "store", "كتالوج": "catalog", "منتجات": "products", "منتج": "product",
    "بيع": "sales", "أسعار": "prices", "مخزون": "inventory",
    "تطبيق": "app", "إدارة": "management", "تنظيم": "organizer",
    "خالد": "khaled", "صحة": "health", "خصوبة": "fertility", "حقن": "icsi",
    "حمل": "pregnancy", "ولادة": "birth", "نساء": "women", "رجال": "men",
    "أطفال": "kids", "أسرة": "family", "بيت": "home", "عمل": "work",
    "مكتب": "office", "مدرسة": "school", "جامعة": "university",
    "تعليم": "education", "لغة": "language", "ألماني": "german",
    "إنجليزي": "english", "شطرنج": "chess", "سفر": "travel", "أكل": "food",
    "وزن": "weight", "دايت": "diet", "دواء": "medicine", "أدوية": "medicine",
    "تحاليل": "labs", "أشعة": "scan", "عميل": "client", "عملاء": "clients",
    "جمال": "beauty", "شعر": "hair", "بشرة": "skin", "نوم": "sleep",
    "ماء": "water", "قرآن": "quran", "أذكار": "adhkar", "تطبيقي": "my_app",
}

LETTER_MAP = {
    "ا": "a", "أ": "a", "إ": "i", "آ": "a", "ب": "b", "ت": "t", "ث": "th",
    "ج": "j", "ح": "h", "خ": "kh", "د": "d", "ذ": "z", "ر": "r", "ز": "z",
    "س": "s", "ش": "sh", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "a",
    "غ": "gh", "ف": "f", "ق": "q", "ك": "k", "ل": "l", "م": "m", "ن": "n",
    "ه": "h", "و": "w", "ي": "y", "ة": "a", "ى": "a", "ؤ": "w", "ئ": "y",
    "ء": "", "ؤ": "w",
}
DIACRITICS = re.compile(r"[\u064b-\u0652\u0640]")
RESERVED = {"class", "int", "double", "void", "final", "const", "new", "super",
            "this", "true", "false", "null", "async", "await", "yield",
            "switch", "case", "default", "enum", "extends", "import", "export"}


def _word_slug(word):
    word = DIACRITICS.sub("", word)
    if word in WORD_MAP:
        return WORD_MAP[word]
    if word.startswith("ال") and word[2:] in WORD_MAP:
        return WORD_MAP[word[2:]]
    if word.endswith("ي") and word[:-1] in WORD_MAP:
        return WORD_MAP[word[:-1]]
    if word in ("دكتور", "الدكتور"):
        return "doctor"
    if re.fullmatch(r"[A-Za-z0-9]+", word):
        return word.lower()
    out = []
    for ch in word:
        if ch in LETTER_MAP:
            out.append(LETTER_MAP[ch])
        elif ch.isascii() and ch.isalnum():
            out.append(ch.lower())
    return "".join(out)


def app_slug(app_name):
    """Readable Dart/Android-safe slug, e.g. مهام عيادة نسل -> nasl_clinic_tasks.

    Word order is reversed for Arabic names so the distinctive noun leads
    (Arabic construct order puts the generic word first). English names
    keep their order.
    """
    words = re.findall(r"[^\s\-_/.]+", app_name or "")
    parts = [p for p in (_word_slug(w) for w in words) if p]
    if any(re.search(r"[\u0600-\u06ff]", w) for w in words):
        parts.reverse()
    slug = "_".join(parts)
    slug = re.sub(r"_+", "_", slug).strip("_")[:40].strip("_")
    if not slug:
        slug = "my_app"
    if slug[0].isdigit():
        slug = "app_" + slug
    if slug in RESERVED:
        slug += "_app"
    return slug


def slug_package(app_name, description=""):
    return "com.kh." + app_slug(app_name)


def analyze(name, description, template="auto", color=""):
    name = clean_text(name, 60) or "تطبيقي"
    description = clean_text(description, 600)
    if template not in TEMPLATES:
        template = detect_template(description + " " + name)
    if not COLOR_RE.match(color or ""):
        color = DEFAULT_COLOR
    tpl = TEMPLATES[template]
    return {
        "app_name": name,
        "description": description,
        "template": template,
        "template_label": tpl["label"],
        "color": color.upper(),
        "slug": app_slug(name),
        "package": slug_package(name, description),
        "version_name": VERSION,
        "version_code": VERSION_CODE,
        "title_label": tpl["title_label"],
        "extra_label": tpl["extra_label"],
        "note_label": tpl["note_label"],
        "done_label": tpl["done_label"],
        "add_label": tpl["add_label"],
        "summary_label": tpl["summary_label"],
        "numeric": tpl["numeric"],
        "seeds": tpl["seeds"],
    }
