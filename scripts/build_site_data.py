"""يستخرج بيانات موقع مرقوم من قاعدة البيانات إلى ملفات JSON ثابتة في web/data/.

لكل صفحة من صفحات مصحف المدينة (طبعتي 1405 و1421) ملف فيه أسطرها، وفي كل سطر كلماته
برموز خط الصفحة، ومعها نص الكلمة في الروايات السبع، ورقم آيتها في كل عدّ، وموضعها في الطبعة الأخرى.
وأرقام الآي (رؤوسها) تُؤخذ رموزها من ملفات QUL لأن القاعدة لا تخزن إلا الكلمات.

الاستعمال:
  python3 scripts/build_site_data.py <قاعدة البيانات> <مجلد mushaf-data> <مجلد الإخراج>
مثال:
  python3 scripts/build_site_data.py marqum data/mushaf-data web/data
"""
import csv, io, json, os, re, sqlite3, subprocess, sys
from collections import defaultdict

# الروايات بالترتيب الذي تظهر به في الموقع: رقم الطبعة، الاسم المختصر، ملف الخط
RIWAYAT = [
    (1, 'حفص', 'hafs'), (6, 'شعبة', 'shubah'), (2, 'قالون', 'qalun'), (5, 'ورش', 'warsh'),
    (3, 'البزي', 'bazzi'), (4, 'الدوري', 'duri'), (7, 'السوسي', 'susi'),
]
LAYOUTS = {101: ('qpc-v1-15-lines', 'qpc-v1-glyph-codes-wbw.json', 'v1'),
           102: ('qpc-v2-15-lines', 'qpc-v2-wbw.json', 'v2')}
KUFI = 6
# بداية الأجزاء الثلاثين (سورة، آية) في العدّ الكوفي
JUZ = [(1, 1), (2, 142), (2, 253), (3, 93), (4, 24), (4, 148), (5, 82), (6, 111), (7, 88), (8, 41),
       (9, 93), (11, 6), (12, 53), (15, 1), (17, 1), (18, 75), (21, 1), (23, 1), (25, 21), (27, 56),
       (29, 46), (33, 31), (36, 28), (39, 32), (41, 47), (46, 1), (51, 31), (58, 1), (67, 1), (78, 1)]
NUM = re.compile(r'^[٠-٩]+$')
# هيكل الرسم بلا نقط: الحروف التي لا يفرق بينها إلا النقط تُوحَّد
SKEL = str.maketrans({'ب': 'ٮ', 'ت': 'ٮ', 'ث': 'ٮ', 'ن': 'ٮ', 'ي': 'ٮ', 'ى': 'ٮ', 'ئ': 'ٮ', 'ج': 'ح', 'خ': 'ح', 'ذ': 'د',
                      'ز': 'ر', 'ش': 'س', 'ض': 'ص', 'ظ': 'ط', 'غ': 'ع', 'ق': 'ف', 'ة': 'ه'})
# الياء المتطرفة تُكتب بنقط وبلا نقط بحسب عادة المصحف، فلا يُعدّ ذلك اختلافًا
DOTS = str.maketrans({'ى': 'ي'})


def q(db, sql):
    out = subprocess.run(['psql', db, '-X', '-q', '-c', f"SET search_path=quran; COPY ({sql}) TO STDOUT WITH CSV"],
                         check=True, capture_output=True, text=True).stdout
    return list(csv.reader(io.StringIO(out)))


def main(db, data, out):
    surahs = {int(n): name for n, name in q(db, 'SELECT no, name_ar FROM surahs')}
    words = {}  # id -> [surah, slot, basmala]
    for i, s, sl, b in q(db, 'SELECT id, surah_no, slot, is_basmala FROM words'):
        words[int(i)] = (int(s), float(sl), b == 't')
    order = sorted(words, key=lambda w: words[w][:2])
    text = defaultdict(dict)  # word -> {edition: (text, rasm)}
    for w, e, t, r in q(db, 'SELECT word_id, edition_id, text, rasm FROM word_text'):
        text[int(w)][int(e)] = (t, r)
    cs = {int(i): (n, p == 't') for i, n, p in q(db, 'SELECT id, name, provisional FROM count_systems')}
    ends = defaultdict(dict)  # word -> {count_system: ayah}
    for c, w, a in q(db, 'SELECT count_system_id, word_id, ayah_no FROM ayah_ends'):
        ends[int(w)][int(c)] = int(a)
    used_cs = sorted({c for e in ends.values() for c in e})
    # رقم الآية لكل كلمة في كل عدّ: رقم أول رأس آية بعدها في سورتها
    ayah = defaultdict(dict)
    for c in used_cs:
        pending, cur_s = [], None
        for w in order:
            s = words[w][0]
            if s != cur_s:
                for p in pending: ayah[p][c] = None
                pending, cur_s = [], s
            pending.append(w)
            if c in ends[w]:
                # البسملة التي لا يعدّها هذا العدّ لا رقم لها
                bas_end = words[w][2]
                for p in pending: ayah[p][c] = ends[w][c] if (bas_end or not words[p][2]) else None
                pending = []
        for p in pending: ayah[p][c] = None
    disputes = defaultdict(dict)
    for w, c, counted in q(db, 'SELECT d.word_id, p.count_system_id, p.counted FROM count_disputes d '
                               'JOIN count_dispute_positions p ON p.dispute_id = d.id'):
        disputes[int(w)][int(c)] = counted == 't'
    qiraat = defaultdict(list)
    for w, reading, names in q(db, "SELECT v.word_id, v.reading, string_agg(r.name, '، ' ORDER BY r.id) FROM qiraat_variants v "
                                   "LEFT JOIN qiraat_variant_readers vr ON vr.variant_id = v.id LEFT JOIN readers r ON r.id = vr.reader_id "
                                   "GROUP BY v.id, v.word_id, v.reading ORDER BY v.id"):
        qiraat[int(w)].append([reading, names])
    # التحزيب: لكل كلمة يبدأ بها قسم {رقم النظام: رقم الربع أو العلامة}
    schemes = [(int(i), n) for i, n in q(db, 'SELECT id, name FROM division_schemes WHERE id IN (SELECT scheme_id FROM divisions) ORDER BY id')]
    divs = defaultdict(dict)
    for sid, unit, num, w in q(db, "SELECT scheme_id, unit, number, start_word_id FROM divisions WHERE unit IN ('rub', 'thumn')"):
        divs[int(w)][int(sid)] = int(num)
    ed_scheme = {int(e): int(s) for e, s in q(db, 'SELECT id, division_scheme_id FROM editions WHERE division_scheme_id IS NOT NULL')}
    MASH = schemes[0][0]
    layout = defaultdict(dict)  # edition -> word -> (page, line, glyph)
    for e, w, p, l, g in q(db, 'SELECT edition_id, word_id, page, line, glyph FROM edition_layout'):
        layout[int(e)][int(w)] = (int(p), int(l), g or None)
    lines = defaultdict(dict)
    for e, p, l, t, c, s in q(db, 'SELECT edition_id, page, line, line_type, is_centered, surah_no FROM edition_lines'):
        lines[int(e)][(int(p), int(l))] = (t, c == 't', int(s) if s else None)

    # كلمات ليست في مصحف حفص (مثل «من» في التوبة 100 عند البزي): تتبع الكلمة التي قبلها في الصفحة والسطر
    for e in LAYOUTS:
        prev = None
        for w in order:
            if w in layout[e]: prev = layout[e][w]
            elif prev: layout[e][w] = (prev[0], prev[1], None)

    hafs_text = json.load(open(os.path.join(data, 'qul/text-word/qpc-hafs-wbw.json'), encoding='utf8'))
    marker_loc = {k for k, x in hafs_text.items() if NUM.match(x['text'])}
    # آخر كلمة في كل آية بالعدّ الكوفي
    kufi_end = {(words[w][0], a[KUFI]): w for w, a in ends.items() if KUFI in a}

    os.makedirs(out, exist_ok=True)
    meta_layouts = {}
    for e, (folder, gfile, tag) in LAYOUTS.items():
        glyphs = json.load(open(os.path.join(data, 'qul/text-word', gfile), encoding='utf8'))
        dbf = [f for f in os.listdir(os.path.join(data, 'qul/layouts', folder)) if f.endswith('.db')][0]
        sq = sqlite3.connect(os.path.join(data, 'qul/layouts', folder, dbf))
        qpos = {}
        for page, line, ltype, fw, lw in sq.execute('SELECT page_number, line_number, line_type, first_word_id, last_word_id FROM pages'):
            if ltype == 'ayah' and fw not in ('', None):
                for x in range(int(fw), int(lw) + 1): qpos[x] = (page, line)
        markers = defaultdict(list)  # (page, line) -> [(sort key, token)]
        for k in marker_loc:
            g = glyphs[k]; s, a = int(g['surah']), int(g['ayah'])
            w = kufi_end[(s, a)]
            markers[qpos[g['id']]].append(((s, words[w][1] + 0.0001), {'m': a, 'g': g['text']}))
        other = [x for x in LAYOUTS if x != e][0]
        by_line = defaultdict(list)
        for w, (p, l, g) in layout[e].items():
            by_line[(p, l)].append(w)
        pages = max(p for p, _ in lines[e])
        dirn = os.path.join(out, tag); os.makedirs(dirn, exist_ok=True)
        surah_start, juz_start = {}, {1: 1}
        rub_now, page_rub, hizb_start = 1, {}, {}
        for page in range(1, pages + 1):
            plines = []
            for line in range(1, 16):
                lt = lines[e].get((page, line))
                if not lt: continue
                t, centered, s = lt
                if t == 'surah_name':
                    plines.append({'t': 's', 's': s}); surah_start.setdefault(s, page); continue
                if t == 'basmala':
                    plines.append({'t': 'b'}); continue
                toks = []
                for w in by_line[(page, line)]:
                    s, sl, bas = words[w]
                    tok = {'i': w, 's': s, 'g': layout[e][w][2]}
                    h = text[w].get(1)
                    tok['h'] = h[0] if h else None
                    # نص الرواية إن خالف حفصًا، و0 إن لم تكن الكلمة في مصحفها
                    diff = {}
                    for ed, _, _ in RIWAYAT[1:]:
                        tr = text[w].get(ed)
                        if tr is None: diff[ed] = 0
                        elif not h or tr[0] != h[0]: diff[ed] = tr[0]
                    if diff: tok['t'] = diff
                    rasm = {ed: text[w][ed][1] for ed, _, _ in RIWAYAT if ed in text[w]}
                    # r: اختلاف في هيكل الرسم (زيادة حرف أو نقصه أو إبداله)
                    # n: الهيكل واحد والنقط مختلف (مثل يعملون/تعملون)، أي قراءتان يحتملهما الرسم
                    if len({x.translate(SKEL) for x in rasm.values()}) > 1: tok['r'] = rasm
                    elif len({x.translate(DOTS) for x in rasm.values()}) > 1: tok['n'] = rasm
                    tok['a'] = [ayah[w].get(c) for c in used_cs]
                    if ends.get(w): tok['e'] = ends[w]
                    if disputes.get(w): tok['d'] = disputes[w]
                    if qiraat.get(w): tok['q'] = qiraat[w]
                    if bas: tok['bas'] = 1
                    if divs.get(w): tok['v'] = divs[w]
                    o = layout[other].get(w)
                    if o: tok['x'] = [o[0], o[1]]
                    toks.append(((s, sl), tok))
                    if (s, tok['a'][used_cs.index(KUFI)]) in JUZ and not bas:
                        juz_start.setdefault(JUZ.index((s, tok['a'][used_cs.index(KUFI)])) + 1, page)
                for _, t in toks:
                    if 'v' in t and MASH in t['v']:
                        k = t['v'][MASH]
                        if k % 4 == 1: hizb_start.setdefault((k - 1) // 4 + 1, page)
                toks += markers.get((page, line), [])
                toks.sort(key=lambda x: x[0])
                plines.append({'t': 'a', 'c': 1 if centered else 0, 'k': [x[1] for x in toks]})
            page_rub[page] = rub_now
            for L in plines:
                for t in L.get('k', []):
                    if 'v' in t and MASH in t['v']: rub_now = t['v'][MASH]
            json.dump({'p': page, 'r': page_rub[page], 'l': plines}, open(os.path.join(dirn, f'{page}.json'), 'w', encoding='utf8'),
                      ensure_ascii=False, separators=(',', ':'))
        meta_layouts[tag] = {'edition': e, 'pages': pages, 'surah_start': surah_start, 'juz_start': juz_start, 'hizb_start': hizb_start}
        print(tag, pages, 'صفحة', 'أجزاء:', [juz_start.get(j) for j in range(1, 31)])

    counts = defaultdict(dict)
    for w, a in ends.items():
        for c, n in a.items():
            s = words[w][0]; counts[s][c] = max(counts[s].get(c, 0), n)
    eds = {int(i): (t, int(c)) for i, t, c in q(db, 'SELECT id, title, count_system_id FROM editions')}
    meta = {
        'surahs': [{'n': n, 'name': surahs[n], 'ayat': {c: counts[n].get(c) for c in used_cs}} for n in sorted(surahs)],
        'count_systems': [{'id': c, 'name': cs[c][0], 'provisional': cs[c][1]} for c in used_cs],
        'riwayat': [{'id': e, 'name': n, 'font': f, 'title': eds[e][0], 'count': eds[e][1], 'scheme': ed_scheme.get(e)} for e, n, f in RIWAYAT],
        'schemes': [{'id': i, 'name': n, 'mash': i == MASH, 'riwayat': [e for e, *_ in RIWAYAT if ed_scheme.get(e) == i]} for i, n in schemes],
        'layouts': meta_layouts,
        'juz': JUZ,
    }
    json.dump(meta, open(os.path.join(out, 'meta.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main(*sys.argv[1:4])
