"""يستخرج علامات التحزيب (۞) من ملفات المجمع ويدخلها في جدول divisions لكل مصحف.

- مصاحف حفص وشعبة والبزي: علامة ۞ عند بداية كل ربع حزب (199 علامة، وهي متطابقة في الثلاثة).
  الأرباع التي تبدأ بها سورة لا تُرسم عليها العلامة، وهي 41 ربعًا تُكمَّل من بيانات تنزيل
  (hizbQuarters)، فتصير 240 ربعًا، ومنها تُستخرج الأحزاب الستون والأجزاء الثلاثون.
- مصاحف قالون وورش والدوري والسوسي: علامة ۞ عند بداية كل ثمن حزب على طريقة المغاربة.
  الأثمان التي تبدأ بها السور غير معلَّمة كذلك، ولا مصدر لها بعد، فتُدخل العلامات كما في المصحف
  مرقّمة بترتيبها، لا بأرقام الأثمان.

الاستعمال (بعد بناء القاعدة):
  python3 import_divisions.py <مجلد ملفات JSON الناتجة من parse_kfgqpc.py> <قاعدة البيانات>
"""
import csv, io, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_import import is_word

ED = {'hafs': 1, 'qalun': 2, 'bazzi': 3, 'duri': 4, 'warsh': 5, 'shubah': 6, 'susi': 7}
# السور التي يبدأ بها ربع حزب في مصحف المدينة (من hizbQuarters في بيانات تنزيل)، ولا تُرسم عليها ۞
RUB_AT_SURAH_START = [1, 4, 5, 7, 8, 9, 15, 16, 17, 20, 21, 22, 23, 24, 25, 26, 27, 29, 30, 33, 40, 46, 49,
                      55, 56, 58, 62, 65, 66, 67, 68, 69, 72, 75, 78, 80, 82, 84, 87, 90, 94]
# أوائل الأجزاء (العدّ الكوفي)، للتحقق من الناتج
JUZ = [(1, 1), (2, 142), (2, 253), (3, 93), (4, 24), (4, 148), (5, 82), (6, 111), (7, 88), (8, 41),
       (9, 93), (11, 6), (12, 53), (15, 1), (17, 1), (18, 75), (21, 1), (23, 1), (25, 21), (27, 56),
       (29, 46), (33, 31), (36, 28), (39, 32), (41, 47), (46, 1), (51, 31), (58, 1), (67, 1), (78, 1)]
MAGHRIBI = [  # اسم نظام التقسيم، والروايات التي تتبعه (علاماتها متطابقة)
    ('أثمان مصحف المجمع لرواية قالون', ['qalun']),
    ('أثمان مصحف المجمع لرواية ورش', ['warsh']),
    ('أثمان مصحف المجمع لروايتي الدوري والسوسي', ['duri', 'susi']),
]


def q(db, sql):
    out = subprocess.run(['psql', db, '-X', '-q', '-c', f"SET search_path=quran; COPY ({sql}) TO STDOUT WITH CSV"],
                         check=True, capture_output=True, text=True).stdout
    return list(csv.reader(io.StringIO(out)))


def marks(path):
    """مواضع ۞ في ملف الرواية: (السورة، عدد الكلمات قبلها في السورة)."""
    out = []
    for si, s in enumerate(json.load(open(path, encoding='utf8'))):
        n = len(s['basmala']) if si == 0 and s['basmala'] else 0
        for ayah in s['ayat']:
            for t in ayah:
                if '۞' in t: out.append((si + 1, n))
                if is_word(t): n += 1
    return out


def word_ids(db, ed):
    by = {}
    for s, i in q(db, f"SELECT w.surah_no, w.id FROM words w JOIN word_text t ON t.word_id = w.id AND t.edition_id = {ed} "
                      "ORDER BY w.surah_no, w.slot"):
        by.setdefault(int(s), []).append(int(i))
    return by


def main(work, db):
    order = [int(i) for (i,) in q(db, 'SELECT id FROM words ORDER BY surah_no, slot')]
    pos = {w: i for i, w in enumerate(order)}
    first = {int(s): int(i) for s, i in q(db, 'SELECT DISTINCT ON (surah_no) surah_no, id FROM words WHERE NOT is_basmala ORDER BY surah_no, slot')}
    first[1] = int(q(db, 'SELECT id FROM words WHERE surah_no = 1 ORDER BY slot LIMIT 1')[0][0])
    kufi = {}
    for w, s, a in q(db, "SELECT ae.word_id, ae.surah_no, ae.ayah_no FROM ayah_ends ae JOIN count_systems c ON c.id = ae.count_system_id WHERE c.name = 'الكوفي'"):
        kufi[int(w)] = (int(s), int(a))
    found = {}
    for r, ed in ED.items():
        by = word_ids(db, ed)
        found[r] = sorted({by[s][n] for s, n in marks(os.path.join(work, f'{r}.json'))}, key=pos.get)
        print(f'{r}: {len(found[r])} علامة')
    assert found['hafs'] == found['shubah'] == found['bazzi'], 'علامات حفص وشعبة والبزي مختلفة'
    assert found['duri'] == found['susi'], 'علامات الدوري والسوسي مختلفة'

    rubs = sorted(set(found['hafs']) | {first[s] for s in RUB_AT_SURAH_START}, key=pos.get)
    assert len(rubs) == 240, len(rubs)
    # أول كلمة في كل آية بالعدّ الكوفي، للتحقق من أوائل الأجزاء
    start_of, prev_end = {}, None
    for w in order:
        if prev_end is not None: start_of.setdefault(w, prev_end)
        prev_end = None
        if w in kufi: prev_end = (kufi[w][0], kufi[w][1] + 1)
    for j, (s, a) in enumerate(JUZ):
        w = rubs[j * 8]
        assert w == first[s] if a == 1 else start_of.get(w) == (s, a), f'الجزء {j + 1} لا يبدأ عند {s}:{a}'

    sql = ["SET search_path = quran, public;", "BEGIN;",
           "DELETE FROM divisions;",
           "INSERT INTO sources (title, author, kind, science, url, notes) SELECT 'بيانات القرآن من تنزيل (quran-data)', 'مشروع تنزيل', 'dataset', 'tajzi2a', "
           "'https://tanzil.net/docs/quran_metadata', 'منها أوائل أرباع الأحزاب التي تبدأ بها السور، لأنها لا تُعلَّم بـ۞ في المصحف' "
           "WHERE NOT EXISTS (SELECT 1 FROM sources WHERE title = 'بيانات القرآن من تنزيل (quran-data)');"]
    mash = "(SELECT id FROM division_schemes WHERE name = 'أجزاء وأحزاب وأرباع (المشارقة)')"
    rows = []
    for k, w in enumerate(rubs, 1):
        rows.append(f"({mash}, 'rub', {k}, {w}, NULL)")
        if k % 4 == 1: rows.append(f"({mash}, 'hizb', {(k - 1) // 4 + 1}, {w}, NULL)")
        if k % 8 == 1: rows.append(f"({mash}, 'juz', {(k - 1) // 8 + 1}, {w}, NULL)")
    sql.append("INSERT INTO divisions (scheme_id, unit, number, start_word_id, label) VALUES\n" + ',\n'.join(rows) + ';')
    sql.append(f"UPDATE editions SET division_scheme_id = {mash} WHERE id IN (1, 3, 6, 101, 102);")
    for name, rs in MAGHRIBI:
        sql.append(f"INSERT INTO division_schemes (name, notes) SELECT '{name}', 'علامات ۞ كما في ملف المجمع ({len(found[rs[0]])} علامة). "
                   "الأثمان التي تبدأ بها السور غير معلَّمة في الملف ولم تُدخل بعد، فالأرقام ترتيب العلامات لا أرقام الأثمان' "
                   f"WHERE NOT EXISTS (SELECT 1 FROM division_schemes WHERE name = '{name}');")
        sid = f"(SELECT id FROM division_schemes WHERE name = '{name}')"
        sql.append("INSERT INTO divisions (scheme_id, unit, number, start_word_id, label) VALUES\n" +
                   ',\n'.join(f"({sid}, 'thumn', {k}, {w}, 'علامة ۞')" for k, w in enumerate(found[rs[0]], 1)) + ';')
        sql.append(f"UPDATE editions SET division_scheme_id = {sid} WHERE id IN ({', '.join(str(ED[r]) for r in rs)});")
    sql.append("COMMIT;")
    subprocess.run(['psql', db, '-X', '-q', '-v', 'ON_ERROR_STOP=1'], input='\n'.join(sql), text=True, check=True)
    print('أُدخلت الأقسام: 240 ربعًا للمشارقة، وعلامات الأثمان لثلاثة مصاحف مغربية')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
