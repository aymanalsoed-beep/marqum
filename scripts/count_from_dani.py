"""يبني رؤوس الآي للأعداد التي ليس لها مصحف رقمي (المدني الأول، الدمشقي، البصري)
من مواضع الخلاف المنقولة من «البيان» للداني (data/count/dani_disputes.tsv)، على كلمات حفص.

الطريقة: نبدأ من رؤوس الآي في العدّ الكوفي (من مصحف حفص)، ثم لكل موضع خلاف:
إن عدّه العدّ المطلوب والكوفي لا يعدّه أضفناه، وإن عدّه الكوفي والمطلوب لا يعدّه حذفناه.
ثم يُطبَّق على الشامي ما خالف فيه مصحفُ هشام الداني (data/count/damascene_overrides.tsv) فيكون هو الدمشقي.

ويتحقق من أمرين:
1. أن ما نص عليه الداني للكوفي والمدني الأخير والمكي يوافق مصاحف المجمع (حفص، قالون، البزي)،
   إلا ما سُجّل في data/count/known_differences.tsv.
2. أن مجموع كل سورة في كل عدّ يوافق ما نص عليه الداني (data/count/dani_totals.tsv)،
   وأن مجموع الدمشقي يوافق مصحف هشام (data/count/shami_mushaf_totals.tsv).

الاستعمال: python3 count_from_dani.py <مجلد الاستيراد> [--check]
ويكتب في مجلد الاستيراد ayah_ends_dani.tsv (رمز العدّ، الكلمة، السورة، رقم الآية) وload_dani.sql،
ويخرج برمز 1 إن وجد مشكلة.
"""
import os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_import import norm

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SYSTEMS = ['M1', 'M2', 'MK', 'SH', 'KF', 'BS']
FROM_EDITION = {'KF': 'hafs', 'M2': 'qalun', 'MK': 'bazzi'}
BUILD = ['M1', 'SH', 'BS']  # تُبنى من الداني
NAMES = {'M1': 'المدني الأول', 'SH': 'الدمشقي', 'BS': 'البصري'}  # كما في db/seed/001_reference.sql

def skel(s):
    """صورة مجردة للمطابقة بين إملاء الكتاب ورسم المصحف: بلا ألف ولا همز."""
    s = norm(s)
    return s.replace('ا', '').replace('ء', '').replace('يي', 'ي')

def rows(path):
    for line in open(path, encoding='utf8'):
        if line.startswith('#') or not line.strip():
            continue
        yield line.rstrip('\n').split('\t')

def main(imp, check_only=False):
    words = {}
    for r in open(os.path.join(imp, 'words.tsv'), encoding='utf8'):
        i, s, sl, b, t = r.rstrip('\n').split('\t'); words[int(i)] = (int(s), float(sl), b == 'true')
    hafs = {}
    for r in open(os.path.join(imp, 'word_text.tsv'), encoding='utf8'):
        w, e, t, ra = r.rstrip('\n').split('\t')
        if e == '1': hafs[int(w)] = ra
    by_surah = defaultdict(list)
    for w in sorted(hafs, key=lambda w: words[w][:2]):
        by_surah[words[w][0]].append(w)
    # رؤوس الآي من المصاحف
    ed_ends = defaultdict(set)
    for r in open(os.path.join(imp, 'ayah_ends.tsv'), encoding='utf8'):
        ed, w, sn, a = r.rstrip('\n').split('\t'); ed_ends[ed].add(int(w))
    ends = {s: set(ed_ends[e]) for s, e in FROM_EDITION.items()}

    problems, notes = [], []

    def find(surah, phrase, occ):
        """آخر كلمة من ورود العبارة رقم occ في السورة، أو None."""
        target = ''.join(skel(x) for x in phrase.split())
        ws = by_surah[surah]; sk = [skel(hafs[w]) for w in ws]
        hits = []
        for i in range(len(ws)):  # تطابق متصل يبدأ ببداية كلمة وينتهي بنهاية كلمة (يأولي = يا أولي)
            acc, j = '', i
            while j < len(ws) and len(acc) < len(target):
                acc += sk[j]; j += 1
            if acc == target:
                hits.append(j - 1)
        if len(hits) < occ:
            problems.append(f'لم أجد «{phrase}» (الورود {occ}) في السورة {surah}، وُجد {len(hits)}')
            return None
        return ws[hits[occ - 1]]

    known = {}
    for surah, phrase, occ, system, note in rows(os.path.join(ROOT, 'data/count/known_differences.tsv')):
        w = find(int(surah), phrase, int(occ))
        if w: known[(w, system)] = (int(surah), phrase, note)

    disputes = []
    for surah, phrase, occ, counted, page in rows(os.path.join(ROOT, 'data/count/dani_disputes.tsv')):
        surah, occ = int(surah), int(occ)
        counted = set(c for c in counted.split(',') if c)
        w = find(surah, phrase, occ)
        if w is None:
            continue
        disputes.append((surah, phrase, w, counted, page))
        for s, e in ends.items():
            if (s in counted) != (w in e):
                msg = f'السورة {surah} «{phrase}»: الداني {"يعدّها" if s in counted else "لا يعدّها"} لـ{s} ومصحف {FROM_EDITION[s]} بخلافه'
                (notes if (w, s) in known else problems).append(msg)

    for s in BUILD:
        e = set(ends['KF'])
        for surah, phrase, w, counted, page in disputes:
            if s in counted: e.add(w)
            else: e.discard(w)
        ends[s] = e

    totals = {int(r[0]): dict(zip(SYSTEMS, map(int, r[1:7]))) for r in rows(os.path.join(ROOT, 'data/count/dani_totals.tsv'))}
    for (w, s), (surah, phrase, note) in known.items():  # المصحف يخالف الداني هنا، فيتغير المجموع المتوقع
        dani = next((s in c for (_, _, ww, c, _) in disputes if ww == w), False)
        totals[surah][s] += (w in ends[s]) - dani
        notes.append(f'السورة {surah} «{phrase}» ({s}): {note}')
    for surah, t in sorted(totals.items()):
        sws = set(by_surah[surah])
        for s in SYSTEMS:
            n = len(ends[s] & sws)
            if n != t[s]:
                problems.append(f'السورة {surah}: مجموع {s} عندنا {n} والداني {t[s]}')

    # الدمشقي: الشامي عند الداني مع ما خالفه فيه مصحف هشام
    for surah, phrase, occ, counted, source in rows(os.path.join(ROOT, 'data/count/damascene_overrides.tsv')):
        w = find(int(surah), phrase, int(occ))
        if w is None:
            continue
        (ends['SH'].add if counted == '1' else ends['SH'].discard)(w)
        notes.append(f'الدمشقي، السورة {surah} «{phrase}»: {"يُعدّ" if counted == "1" else "لا يُعدّ"} ({source})')
    for surah, total, page in rows(os.path.join(ROOT, 'data/count/shami_mushaf_totals.tsv')):
        n = len(ends['SH'] & set(by_surah[int(surah)]))
        if n != int(total):
            notes.append(f'الدمشقي، السورة {surah}: مجموعه عندنا {n} ومصحف هشام (ص{page}) {total}')
    covered = sorted(totals)
    print(f'السور المنقولة: {len(covered)} (حتى {covered[-1] if covered else 0})، ومواضع الخلاف: {len(disputes)}')
    print('المجاميع:', '، '.join(f'{s} {len(ends[s])}' for s in SYSTEMS))
    if notes:
        print('ملاحظات:')
        for p in notes: print(' -', p)
    print('مشكلات:' if problems else 'لا مشكلات.')
    for p in problems: print(' -', p)
    if check_only or problems:
        return 1 if problems else 0
    with open(os.path.join(imp, 'ayah_ends_dani.tsv'), 'w', encoding='utf8') as f:
        for s in BUILD:
            for surah in range(1, 115):
                n = 0
                for w in by_surah[surah]:
                    if w in ends[s]:
                        n += 1; f.write(f'{s}\t{w}\t{surah}\t{n}\n')
    with open(os.path.join(imp, 'load_dani.sql'), 'w', encoding='utf8') as f:
        f.write(LOAD.replace('{cases}', ' '.join(f"WHEN '{c}' THEN '{n}'" for c, n in NAMES.items())))
    return 0

LOAD = """-- يُحمَّل بعد load.sql من مجلد الإخراج نفسه: psql -d marqum -f load_dani.sql
SET search_path = quran, public;
BEGIN;
CREATE TEMP TABLE _dani (code text, word_id bigint, surah_no smallint, ayah_no smallint);
\\copy _dani FROM 'ayah_ends_dani.tsv'
INSERT INTO ayah_ends (count_system_id, word_id, surah_no, ayah_no)
SELECT cs.id, d.word_id, d.surah_no, d.ayah_no
FROM _dani d JOIN count_systems cs ON cs.name = CASE d.code {cases} END;

-- مواضع الخلاف في العدّ: كلمة هي رأس آية في بعض الأعداد دون بعض
INSERT INTO count_disputes (word_id)
SELECT word_id FROM ayah_ends GROUP BY word_id
HAVING count(*) < (SELECT count(DISTINCT count_system_id) FROM ayah_ends);
INSERT INTO count_dispute_positions (dispute_id, count_system_id, counted)
SELECT d.id, cs.id, EXISTS (SELECT 1 FROM ayah_ends ae WHERE ae.word_id = d.word_id AND ae.count_system_id = cs.id)
FROM count_disputes d CROSS JOIN (SELECT DISTINCT count_system_id AS id FROM ayah_ends) cs;
COMMIT;
"""

if __name__ == '__main__':
    sys.exit(main(sys.argv[1], '--check' in sys.argv))
