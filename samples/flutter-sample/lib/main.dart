
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

const appName = "مهام عيادة نسل";
const description = "تطبيق مهام لعيادة لتنظيم حجوزات ومواعيد المرضى ومتابعة الحالات اليومية";
const primary = Color(0xFF0E7C66);
const titleLabel = "اسم العميل / الحالة";
const extraLabel = "التاريخ والوقت";
const noteLabel = "ملاحظات";
const doneLabel = "مؤكد";
const addLabel = "إضافة حجز";
const summaryLabel = "حجوزات مؤكدة";
const numeric = false;
const seeds = [["حجز تجريبي ١", "السبت ٤ عصرًا", ""], ["حجز تجريبي ٢", "الأحد ٥ عصرًا", ""], ["متابعة", "الثلاثاء ٦ عصرًا", ""]];

void main() => runApp(const AppForgeApp());

class AppForgeApp extends StatelessWidget {
  const AppForgeApp({super.key});
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: appName,
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorSchemeSeed: primary, useMaterial3: true),
      home: const Directionality(
        textDirection: TextDirection.rtl,
        child: HomePage(),
      ),
    );
  }
}

class Item {
  String t, x, n;
  bool d;
  Item(this.t, this.x, this.n, this.d);
  Map<String, dynamic> toJson() => {'t': t, 'x': x, 'n': n, 'd': d};
  factory Item.fromJson(Map<String, dynamic> j) =>
      Item(j['t'] ?? '', j['x'] ?? '', j['n'] ?? '', j['d'] ?? false);
}

class HomePage extends StatefulWidget {
  const HomePage({super.key});
  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  List<Item> items = [];
  final titleC = TextEditingController();
  final extraC = TextEditingController();
  final noteC = TextEditingController();
  String query = '';
  int editing = -1;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final sp = await SharedPreferences.getInstance();
    final raw = sp.getString('items');
    setState(() {
      if (raw == null) {
        items = seeds.map((s) => Item(s[0], s[1], s[2], false)).toList();
      } else {
        items = (jsonDecode(raw) as List)
            .map((e) => Item.fromJson(e as Map<String, dynamic>))
            .toList();
      }
    });
  }

  Future<void> _persist() async {
    final sp = await SharedPreferences.getInstance();
    await sp.setString('items', jsonEncode(items.map((e) => e.toJson()).toList()));
  }

  void _save() {
    final t = titleC.text.trim();
    if (t.isEmpty) {
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text('اكتب $titleLabel أولًا')));
      return;
    }
    setState(() {
      if (editing >= 0) {
        items[editing]
          ..t = t
          ..x = extraC.text.trim()
          ..n = noteC.text.trim();
        editing = -1;
      } else {
        items.insert(0, Item(t, extraC.text.trim(), noteC.text.trim(), false));
      }
      titleC.clear();
      extraC.clear();
      noteC.clear();
    });
    _persist();
  }

  String get summary {
    if (numeric) {
      final total = items.fold<double>(
          0, (s, e) => s + (double.tryParse(e.x.replaceAll(',', '')) ?? 0));
      final txt = total == total.roundToDouble()
          ? total.toInt().toString()
          : total.toString();
      return '$summaryLabel: $txt جنيه • العناصر: ${items.length}';
    }
    final done = items.where((e) => e.d).length;
    return '$summaryLabel: $done من ${items.length}';
  }

  @override
  Widget build(BuildContext context) {
    final shown = items
        .where((e) =>
            query.isEmpty ||
            '${e.t} ${e.x} ${e.n}'.toLowerCase().contains(query.toLowerCase()))
        .toList();
    return Scaffold(
      appBar: AppBar(title: Text(appName), backgroundColor: primary, foregroundColor: Colors.white),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (description.isNotEmpty) Text(description),
          const Text('الإصدار 1.0 • بُني بـ KH AppForge (Flutter)',
              style: TextStyle(color: Colors.grey, fontSize: 12)),
          const SizedBox(height: 12),
          Text(summary,
              style: TextStyle(
                  color: primary, fontWeight: FontWeight.bold, fontSize: 16)),
          const SizedBox(height: 8),
          TextField(
            decoration: const InputDecoration(
                hintText: 'بحث…', border: OutlineInputBorder()),
            onChanged: (v) => setState(() => query = v),
          ),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Column(children: [
                TextField(controller: titleC, decoration: InputDecoration(labelText: titleLabel)),
                TextField(
                  controller: extraC,
                  keyboardType: numeric
                      ? const TextInputType.numberWithOptions(decimal: true)
                      : TextInputType.text,
                  decoration: InputDecoration(labelText: extraLabel),
                ),
                TextField(controller: noteC, decoration: InputDecoration(labelText: noteLabel)),
                const SizedBox(height: 10),
                FilledButton(
                  onPressed: _save,
                  child: Text(editing >= 0 ? 'حفظ التعديل' : addLabel),
                ),
              ]),
            ),
          ),
          const SizedBox(height: 8),
          if (shown.isEmpty)
            const Padding(
              padding: EdgeInsets.all(16),
              child: Text('لا عناصر بعد — أضف أول عنصر من النموذج بالأعلى.'),
            ),
          ...shown.map((e) {
            final idx = items.indexOf(e);
            return Card(
              child: ListTile(
                leading: IconButton(
                  icon: Icon(e.d ? Icons.check_circle : Icons.circle_outlined,
                      color: e.d ? Colors.grey : primary),
                  tooltip: doneLabel,
                  onPressed: () {
                    setState(() => e.d = !e.d);
                    _persist();
                  },
                ),
                title: Text(e.t,
                    style: TextStyle(
                        fontWeight: FontWeight.bold,
                        color: e.d ? Colors.grey : null)),
                subtitle: Text([
                  if (e.x.isNotEmpty) '$extraLabel: ${e.x}',
                  if (e.n.isNotEmpty) e.n,
                ].join('\n')),
                trailing: Row(mainAxisSize: MainAxisSize.min, children: [
                  IconButton(
                    icon: const Icon(Icons.edit),
                    tooltip: 'تعديل',
                    onPressed: () => setState(() {
                      editing = idx;
                      titleC.text = e.t;
                      extraC.text = e.x;
                      noteC.text = e.n;
                    }),
                  ),
                  IconButton(
                    icon: const Icon(Icons.delete, color: Colors.red),
                    tooltip: 'حذف',
                    onPressed: () {
                      setState(() => items.removeAt(idx));
                      _persist();
                    },
                  ),
                ]),
              ),
            );
          }),
        ],
      ),
    );
  }
}
