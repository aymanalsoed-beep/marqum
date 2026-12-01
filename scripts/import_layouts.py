"""يربط كلمات حفص في قاعدة البيانات بصفحات مصحف المدينة وأسطره من تخطيطات QUL.

تخطيط QUL يعدّ الكلمات بأرقام تشمل أرقام الآي، فنحذف أرقام الآي ونطابق الباقي بالترتيب
على كلمات حفص (77432 كلمة في الجهتين)، ونتحقق من تطابق النص.

الاستعمال:
  python3 import_layouts.py <مجلد mushaf-data> <مجلد الاستيراد الذي فيه words.tsv وword_text.tsv>
"""
import json, os, re, sqlite3, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_import import align

LAYOUTS = [
    # مجلد التخطيط، ملف رموز الكلمات، عنوان الطبعة، سنة الطبعة
    ('qpc-v1-15-lines', 'qpc-v1-glyph-codes-wbw.json', 'مصحف المدينة النبوية (طبعة 1405هـ)', 1405),
    ('qpc-v2-15-lines', 'qpc-v2-wbw.json',             'مصحف المدينة النبوية (طبعة 1421هـ)', 1421),
]
NUM = re.compile(r'^[٠-٩]+$')
FIRST_ID = 101  # أرقام طبعات التخطيط تبدأ من هنا حتى لا تتعارض مع الطبعات الرقمية

def main(data, imp):
    # كلمات حفص بترتيبها في قاعدة البيانات
    words = {}
    for r in open(os.path.join(imp, 'words.tsv'), encoding='utf8'):
        i, s, sl, *_ = r.rstrip('\n').split('\t'); words[int(i)] = (int(s), float(sl))
    hafs = {}
    for r in open(os.path.join(imp, 'word_text.tsv'), encoding='utf8'):
        w, e, t, _ = r.rstrip('\n').split('\t')
        if e == '1': hafs[int(w)] = t
    # كلمات حفص مجموعة بالآية (العدّ الكوفي)
    by_ayah, cur = {}, []
    ends = {}
    for r in open(os.path.join(imp, 'ayah_ends.tsv'), encoding='utf8'):
        ed, w, sn, a = r.rstrip('\n').split('\t')
        if ed == 'hafs': ends[int(w)] = (int(sn), int(a))
    for w in sorted(hafs, key=lambda w: words[w]):
        cur.append(w)
        if w in ends:
            by_ayah[ends[w]] = cur; cur = []
    qtext = json.load(open(os.path.join(data, 'qul/text-word/qpc-hafs-wbw.json'), encoding='utf8'))
    q_by_ayah = {}
    for x in sorted(qtext.values(), key=lambda x: x['id']):
        if not NUM.match(x['text']):
            q_by_ayah.setdefault((int(x['surah']), int(x['ayah'])), []).append(x)
    # كل كلمة عندنا ← رقم كلمة QUL أو أكثر (إن فصلت QUL ما وصله المجمع، مثل «لو ما»)
    word2q = {}
    differ = []
    for key, ours in by_ayah.items():
        qs = q_by_ayah[key]
        if len(qs) == len(ours):
            pairs = list(zip(qs, ours))
        else:
            al = align([hafs[w] for w in ours], [x['text'] for x in qs])
            pairs, last = [], 0
            for x, (tag, i) in zip(qs, al):
                i = i if tag == 'm' else max(i, 0)
                pairs.append((x, ours[i]))
            differ.append(f"{key[0]}:{key[1]}")
        for x, w in pairs:
            word2q.setdefault(w, []).append(x['id'])
    missing = [w for w in hafs if w not in word2q]
    print(f'آيات اختلف فيها تقسيم الكلمات بين QUL والمجمع: {len(differ)} ({" ".join(differ[:12])})')
    print(f'كلمات بلا موضع في التخطيط: {len(missing)}')
    q2word = {q: w for w, qs in word2q.items() for q in qs}

    lines_rows, layout_rows, ed_sql = [], [], []
    for n, (folder, glyph_file, title, year) in enumerate(LAYOUTS):
        eid = FIRST_ID + n
        dbf = [f for f in os.listdir(os.path.join(data, 'qul/layouts', folder)) if f.endswith('.db')][0]
        db = sqlite3.connect(os.path.join(data, 'qul/layouts', folder, dbf))
        name, pages, lpp, font = db.execute('SELECT name, number_of_pages, lines_per_page, font_name FROM info').fetchone()
        glyphs = {x['id']: x['text'] for x in json.load(open(os.path.join(data, 'qul/text-word', glyph_file), encoding='utf8')).values()}
        ed_sql.append(f"INSERT INTO editions (id, title, kind, publisher, place, year_hijri, rawi_id, count_system_id, dabt_system_id, "
                      f"division_scheme_id, pages, lines_per_page, version_note, notes) VALUES ({eid}, '{title}', 'print', "
                      f"'مجمع الملك فهد لطباعة المصحف الشريف', 'المدينة المنورة', {year}, "
                      f"(SELECT id FROM readers WHERE name='حفص'), (SELECT id FROM count_systems WHERE name='الكوفي'), "
                      f"(SELECT id FROM dabt_systems WHERE name='ضبط المشارقة'), (SELECT id FROM division_schemes WHERE name LIKE 'أجزاء%'), "
                      f"{pages}, {lpp}, 'تخطيط QUL: {name}، خط {font}', "
                      f"'نص الكلمات من مصحف المجمع الرقمي لحفص، والصفحات والأسطر من تخطيط هذه الطبعة');")
        qpos = {}
        for page, line, ltype, centered, fw, lw, sn in db.execute(
                'SELECT page_number, line_number, line_type, is_centered, first_word_id, last_word_id, surah_number FROM pages ORDER BY 1, 2'):
            ltype = {'basmallah': 'basmala'}.get(ltype, ltype)
            lines_rows.append((eid, page, line, ltype, 'true' if centered else 'false', sn if sn not in ('', None) else '\\N'))
            if ltype == 'ayah' and fw not in ('', None):
                for q in range(int(fw), int(lw) + 1):
                    qpos[q] = (page, line)
        placed, prev = 0, None
        for w in sorted(hafs, key=lambda w: words[w]):
            qs = word2q.get(w)
            if qs:
                page, line = qpos[qs[0]]; glyph = ' '.join(glyphs[q] for q in qs)
            else:  # وصلت QUL هذه الكلمة بما قبلها (مثل «إل ياسين»): نفس السطر، والرمز مع الكلمة السابقة
                page, line = prev; glyph = '\\N'
            prev = (page, line)
            layout_rows.append((eid, w, page, line, glyph))
            placed += 1
        print(f'{title}: {placed} كلمة على {pages} صفحة')

    def tsv(name, rows):
        with open(os.path.join(imp, name), 'w', encoding='utf8') as f:
            for r in rows: f.write('\t'.join(str(x) for x in r) + '\n')
    tsv('edition_lines.tsv', lines_rows)
    tsv('edition_layout.tsv', layout_rows)
    open(os.path.join(imp, 'load_layouts.sql'), 'w', encoding='utf8').write(f"""SET search_path = quran, public;
BEGIN;
{chr(10).join(ed_sql)}
\\copy edition_lines (edition_id, page, line, line_type, is_centered, surah_no) FROM 'edition_lines.tsv'
\\copy edition_layout (edition_id, word_id, page, line, glyph) FROM 'edition_layout.tsv'
COMMIT;
""")

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
