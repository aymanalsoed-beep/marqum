"""يبني بيانات الاستيراد من ملفات المجمع المحللة (ناتج parse_kfgqpc.py).

الفكرة: نص حفص هو الأساس، فكل كلمة منه تأخذ موضعًا (slot) 1، 2، 3... في سورتها.
ثم تُطابَق كلمات كل رواية أخرى على كلمات حفص. ما زادته رواية يأخذ موضعًا عشريًا
بين كلمتين (مثل 12.01)، وما نقص منها لا يُسجَّل لها.

الاستعمال:
  python3 build_import.py <مجلد ملفات json المحللة> <مجلد الإخراج>
ويُخرج ملفات TSV وملف load.sql يحمّلها بعد schema.sql و001_reference.sql.
"""
import json, sys, os, re
from difflib import SequenceMatcher

EDITIONS = [
    # key, file, title, rawi, count system, version
    ('hafs',   'hafs.json',   'مصحف المجمع الرقمي: رواية حفص عن عاصم',      'حفص',    'الكوفي',        'V30'),
    ('qalun',  'qalun.json',  'مصحف المجمع الرقمي: رواية قالون عن نافع',     'قالون',  'المدني الأخير', 'V30'),
    ('bazzi',  'bazzi.json',  'مصحف المجمع الرقمي: رواية البزي عن ابن كثير',  'البزي',  'المكي',         'V30'),
    ('duri',   'duri.json',   'مصحف المجمع الرقمي: رواية الدوري عن أبي عمرو', 'الدوري', 'عدّ مصحف الدوري (المجمع V20)', 'V20'),
    ('warsh',  'warsh.json',  'مصحف المجمع الرقمي: رواية ورش عن نافع',       'ورش',    'المدني الأخير', 'V30'),
    ('shubah', 'shubah.json', 'مصحف المجمع الرقمي: رواية شعبة عن عاصم',      'شعبة',   'الكوفي',        'V30'),
    ('susi',   'susi.json',   'مصحف المجمع الرقمي: رواية السوسي عن أبي عمرو', 'السوسي', 'عدّ مصحف السوسي (المجمع V30)', 'V30'),
]
DURI_PARENT = 'أبو عمرو'

ALEFS = set('أإآٱ') | {chr(c) for c in range(0x0870, 0x0883)}
LETTERS = re.compile(r'[ء-غف-ي]')

def rasm(w):
    """هيكل الكلمة بلا ضبط: تُحذف الحركات والعلامات وتوحَّد صور الألف."""
    out = []
    for ch in w:
        if ch in ALEFS:
            out.append('ا')
        elif ch in 'ےۑ':
            out.append('ى')
        elif ch == 'ٮ':
            out.append('ب')
        elif ch == 'ؤ':
            out.append('و')
        elif ch == 'ئ':
            out.append('ى')
        elif ch == 'ء':
            continue
        elif LETTERS.match(ch):
            out.append(ch)
    return ''.join(out)

def norm(w):
    """صورة أشد توحيدًا للمطابقة والبحث."""
    return rasm(w).replace('ى', 'ي').replace('ة', 'ه')

def is_word(tok):
    return bool(LETTERS.search(tok) or any(c in ALEFS for c in tok))

def sim(a, b):
    return SequenceMatcher(None, a, b, autojunk=False).ratio()

def align_block(A, B):
    """محاذاة كتلة صغيرة بالبرمجة الديناميكية. تعيد أزواجًا (i أو None، j أو None)."""
    n, m = len(A), len(B)
    GAP = -0.4
    S = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1): S[i][0] = i * GAP
    for j in range(1, m + 1): S[0][j] = j * GAP
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = sim(A[i-1], B[j-1])
            S[i][j] = max(S[i-1][j-1] + (s if s >= 0.5 else -1.0), S[i-1][j] + GAP, S[i][j-1] + GAP)
    i, j, out = n, m, []
    while i or j:
        if i and j:
            s = sim(A[i-1], B[j-1])
            if abs(S[i][j] - (S[i-1][j-1] + (s if s >= 0.5 else -1.0))) < 1e-9 and s >= 0.5:
                out.append((i-1, j-1)); i -= 1; j -= 1; continue
        if i and abs(S[i][j] - (S[i-1][j] + GAP)) < 1e-9:
            out.append((i-1, None)); i -= 1; continue
        if j and (not i or abs(S[i][j] - (S[i][j-1] + GAP)) < 1e-9):
            out.append((None, j-1)); j -= 1; continue
        # تطابق ضعيف اضطراري
        out.append((i-1, None)); i -= 1
    return out[::-1]

def align(base, other):
    """يعيد قائمة بطول other: لكل كلمة إما ('m', فهرس في base) أو ('i', فهرس آخر كلمة قبلها في base أو -1)."""
    A = [norm(w) for w in base]; B = [norm(w) for w in other]
    res = [None] * len(B)
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if tag == 'equal':
            for k in range(i2 - i1):
                res[j1 + k] = ('m', i1 + k)
        elif tag == 'insert':
            for j in range(j1, j2):
                res[j] = ('i', i1 - 1)
        elif tag in ('replace',):
            last = i1 - 1
            for a, b in align_block(A[i1:i2], B[j1:j2]):
                if a is not None and b is not None:
                    res[j1 + b] = ('m', i1 + a); last = i1 + a
                elif b is not None:
                    res[j1 + b] = ('i', last)
                else:
                    last = i1 + a
    # كلمة مطابقة يجب أن تتقدم دائمًا
    return res

def flatten(surah, idx):
    """كلمات السورة متتابعة مع حدود الآي (فهارس آخر كلمة في كل آية)."""
    words, ends = [], []
    if idx == 1 and surah['basmala']:
        words.extend(surah['basmala'])  # بسملة الفاتحة غير المعدودة في هذه الرواية
    for ayah in surah['ayat']:
        ws = [w for w in ayah if is_word(w)]
        words.extend(ws)
        ends.append(len(words) - 1)
    return words, ends

def main(src, out):
    os.makedirs(out, exist_ok=True)
    data = {k: json.load(open(os.path.join(src, f))) for k, f, *_ in EDITIONS}
    words_rows, text_rows, end_rows = [], [], []
    surah_rows = []
    wid = 0
    stats = {k: {'matched': 0, 'inserted': 0, 'missing': 0} for k, *_ in EDITIONS}
    for s in range(114):
        sn = s + 1
        hw, hends = flatten(data['hafs'][s], sn)
        surah_rows.append((sn, data['hafs'][s]['name'], 'false' if sn == 9 else 'true'))
        # المواضع الأساسية من حفص
        slots = {('b', i): (i + 1) for i in range(len(hw))}
        placed = {}   # (rawi, index) -> slot key
        inserts = {}  # gap -> list of (norm, key)
        for k, *_ in EDITIONS:
            ow, _ = flatten(data[k][s], sn)
            if k == 'hafs':
                for i in range(len(ow)): placed[(k, i)] = ('b', i)
                continue
            al = align(hw, ow)
            seen = set()
            gap_counter = {}
            for j, (tag, i) in enumerate(al):
                if tag == 'm':
                    placed[(k, j)] = ('b', i); seen.add(i); stats[k]['matched'] += 1
                else:
                    pos = gap_counter.get(i, 0); gap_counter[i] = pos + 1
                    lst = inserts.setdefault(i, [])
                    # إن زادت رواية أخرى الكلمة نفسها في الموضع نفسه فهي كلمة واحدة
                    key = None
                    for (n2, key2, pos2) in lst:
                        if n2 == norm(ow[j]) and pos2 == pos:
                            key = key2; break
                    if key is None:
                        key = ('x', i, len(lst)); lst.append((norm(ow[j]), key, pos))
                        slots[key] = None
                    placed[(k, j)] = key; stats[k]['inserted'] += 1
            stats[k]['missing'] += len(hw) - len(seen)
        for g, lst in inserts.items():
            for n, (nm, key, pos) in enumerate(lst):
                slots[key] = (g + 1) + (n + 1) / 100.0
        # أرقام الكلمات
        ids = {}
        first_form = {}
        for k, *_ in EDITIONS:
            ow, _ = flatten(data[k][s], sn)
            for j, w in enumerate(ow):
                first_form.setdefault(placed[(k, j)], w)
        for key in sorted(slots, key=lambda x: slots[x]):
            wid += 1; ids[key] = wid
            is_b = 'true' if (sn == 1 and key[0] == 'b' and key[1] < 4) else 'false'
            words_rows.append((wid, sn, f'{slots[key]:.3f}', is_b, norm(first_form[key])))
        for e, (k, *_rest) in enumerate(EDITIONS, start=1):
            ow, ends = flatten(data[k][s], sn)
            for j, w in enumerate(ow):
                text_rows.append((ids[placed[(k, j)]], e, w, rasm(w)))
            for a, j in enumerate(ends):
                end_rows.append((k, ids[placed[(k, j)]], sn, a + 1))

    def tsv(name, rows):
        with open(os.path.join(out, name), 'w', encoding='utf8') as f:
            for r in rows:
                f.write('\t'.join(str(x) for x in r) + '\n')
    tsv('surahs.tsv', surah_rows)
    tsv('words.tsv', words_rows)
    tsv('word_text.tsv', text_rows)
    tsv('ayah_ends.tsv', end_rows)

    ed_sql = []
    for e, (k, f, title, rawi, cs, ver) in enumerate(EDITIONS, start=1):
        parent = f" AND parent_id = (SELECT id FROM readers WHERE name = '{DURI_PARENT}' AND role = 'qari')" if rawi == 'الدوري' else ''
        ed_sql.append(
            f"INSERT INTO editions (id, title, kind, publisher, rawi_id, count_system_id, version_note) VALUES ("
            f"{e}, '{title}', 'digital', 'مجمع الملك فهد لطباعة المصحف الشريف', "
            f"(SELECT id FROM readers WHERE name = '{rawi}' AND role = 'rawi'{parent}), "
            f"(SELECT id FROM count_systems WHERE name = '{cs}'), '{ver}');")
    load = f"""-- يُحمَّل من مجلد الإخراج نفسه: psql -d marqum -f load.sql
SET search_path = quran, public;
BEGIN;
INSERT INTO count_systems (name, provisional, notes) VALUES
 ('عدّ مصحف الدوري (المجمع V20)', true, 'مجموعه 6217 آية، ولم يُتحقق بعد من نسبته'),
 ('عدّ مصحف السوسي (المجمع V30)', true, 'مجموعه 6218 آية، ويخالف مصحف الدوري في الملك وحدها');
{chr(10).join(ed_sql)}
SELECT setval('editions_id_seq', (SELECT max(id) FROM editions));

\\copy surahs (no, name_ar, has_basmala) FROM 'surahs.tsv'
\\copy words (id, surah_no, slot, is_basmala, search_text) FROM 'words.tsv'
SELECT setval('words_id_seq', (SELECT max(id) FROM words));
\\copy word_text (word_id, edition_id, text, rasm) FROM 'word_text.tsv'

CREATE TEMP TABLE _ends (ed text, word_id bigint, surah_no smallint, ayah_no smallint);
\\copy _ends FROM 'ayah_ends.tsv'
-- طبعتان على عدّ واحد (حفص وشعبة، قالون وورش): تؤخذ رؤوس الآي من الأولى
INSERT INTO ayah_ends (count_system_id, word_id, surah_no, ayah_no)
SELECT DISTINCT ON (e.count_system_id, x.word_id) e.count_system_id, x.word_id, x.surah_no, x.ayah_no
FROM _ends x JOIN editions e ON e.id = CASE x.ed {' '.join(f"WHEN '{k}' THEN {i}" for i, (k, *_) in enumerate(EDITIONS, 1))} END
ORDER BY e.count_system_id, x.word_id, e.id;

-- مواضع الخلاف في العدّ: كلمة هي رأس آية في بعض الأعداد المتوفرة دون بعض
INSERT INTO count_disputes (word_id)
SELECT word_id FROM ayah_ends GROUP BY word_id
HAVING count(*) < (SELECT count(DISTINCT count_system_id) FROM ayah_ends);
INSERT INTO count_dispute_positions (dispute_id, count_system_id, counted)
SELECT d.id, cs.id, EXISTS (SELECT 1 FROM ayah_ends ae WHERE ae.word_id = d.word_id AND ae.count_system_id = cs.id)
FROM count_disputes d CROSS JOIN (SELECT DISTINCT count_system_id AS id FROM ayah_ends) cs;
COMMIT;
"""
    open(os.path.join(out, 'load.sql'), 'w', encoding='utf8').write(load)
    # هل تتفق الطبعات التي على عدّ واحد؟
    by_cs = {}
    for k, f, t, rawi, cs, v in EDITIONS:
        by_cs.setdefault(cs, []).append(k)
    for cs, ks in by_cs.items():
        sets = {k: {(w, sn, a) for (kk, w, sn, a) in end_rows if kk == k} for k in ks}
        for k in ks[1:]:
            d = sets[ks[0]] ^ sets[k]
            print(f'العدّ {cs}: {ks[0]} و{k}', 'متفقان' if not d else f'يختلفان في {len(d)} موضعًا: {sorted(d)[:6]}')
    print('words', len(words_rows), 'word_text', len(text_rows), 'ayah_ends', len(end_rows))
    print(json.dumps(stats, ensure_ascii=False))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
