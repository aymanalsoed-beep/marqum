"""يبني فهرس البحث النصي لموقع مرقوم: web/data/search.json.

لكل آية (على العدّ الكوفي، عدّ ملفات QUL): نصها بالرسم العثماني للعرض، ونصّاها مجرَّدين من الشكل
بالرسم العثماني والإملائي للمطابقة، وصفحتها في طبعتي مصحف المدينة.
والتجريد هنا يطابق دالة norm في web/app.js، فإن غُيِّرت إحداهما غُيِّرت الأخرى.

الاستعمال: python3 scripts/build_search.py
"""
import glob, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUL = os.path.join(ROOT, 'data', 'mushaf-data', 'qul', 'text-ayah')
WEB = os.path.join(ROOT, 'web', 'data')
KUFI = 6

MARKS = re.compile('[ؐ-ًؚ-ٰٟۖ-ۭـࣰ-ࣳ۞۩0-9٠-٩]')
SUBS = str.maketrans({'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا', 'ى': 'ي', 'ة': 'ه'})


def norm(s):
    return re.sub(r'\s+', ' ', MARKS.sub('', s).translate(SUBS)).strip()


def pages(tag, ki):
    """أول صفحة تظهر فيها كل آية في طبعة."""
    out = {}
    for f in glob.glob(os.path.join(WEB, tag, '*.json')):
        d = json.load(open(f, encoding='utf8'))
        for L in d['l']:
            for w in L.get('k', []):
                if 'i' not in w or w.get('bas'): continue
                a = w['a'][ki]
                if a is None: continue
                k = (w['s'], a)
                if k not in out or d['p'] < out[k]: out[k] = d['p']
    return out


def main():
    meta = json.load(open(os.path.join(WEB, 'meta.json'), encoding='utf8'))
    ki = [c['id'] for c in meta['count_systems']].index(KUFI)
    p2, p1 = pages('v2', ki), pages('v1', ki)
    load = lambda n: json.load(open(os.path.join(QUL, n), encoding='utf8'))
    show, uth, iml = load('qpc-hafs.json'), load('uthmani-simple.json'), load('imlaei-simple.json')
    rows = []
    for k, v in show.items():
        s, a = v['surah'], v['ayah']
        t = re.sub(r'\s*[٠-٩]+$', '', v['text'])
        # البسملة في الفاتحة آية في الكوفي ولا تحمل رقمًا في بيانات الصفحات: صفحتها صفحة الآية التالية
        pg = lambda m: m.get((s, a)) or m.get((s, a + 1))
        u, i = norm(uth[k]['text']), norm(iml[k]['text'])
        rows.append([s, a, pg(p2), pg(p1), t, u, 0 if i == u else i])
    rows.sort(key=lambda r: (r[0], r[1]))
    missing = [r[:2] for r in rows if r[2] is None or r[3] is None]
    json.dump(rows, open(os.path.join(WEB, 'search.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    # صفحة كل آية (العدّ الكوفي) في الطبعتين، لشريط التنقل السفلي: ayat[طبعة][سورة-1][آية-1]
    ayat = {'v2': [], 'v1': []}
    for r in rows:
        for tag, i in (('v2', 2), ('v1', 3)):
            if r[1] == 1: ayat[tag].append([])
            ayat[tag][-1].append(r[i])
    json.dump(ayat, open(os.path.join(WEB, 'ayat.json'), 'w', encoding='utf8'), separators=(',', ':'))
    print(len(rows), 'آية', 'بلا صفحة:', missing[:5])


if __name__ == '__main__':
    main()
