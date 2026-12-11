#!/usr/bin/env python3
"""يبني بيانات قسم «الوقف والابتداء» في الموقع: web/data/waqf.json

المصادر:
- وقوف المصاحف السبعة: علامات الوقف في نص كل رواية كما في صفحات الموقع (web/data/v2/*.json)،
  فهي من ملفات مجمع الملك فهد نفسها، لا من إدخال يدوي.
- كتب الوقف والابتداء: data/waqf/entries.tsv (كل سطر نقل بلفظه مع موضعه في المطبوع)،
  وفهرس الكتب ومصطلحاتها في data/waqf/books.json.

الاستعمال: scripts/build_waqf.py [مجلد web/data]
"""
import json, os, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'web', 'data')
SRC = os.path.join(ROOT, 'data', 'waqf')

# علامات الوقف كما ترمّزها خطوط المجمع. قالون وورش فيهما علامة واحدة (صه) بترميزين مختلفين.
MADINA = {'ۘ': 'م', 'ۙ': 'لا', 'ۚ': 'ج', 'ۖ': 'صلى', 'ۗ': 'قلى', 'ۛ': '∴'}
HABTI = {2: 'ۖ', 5: '࣌'}
RIWAYAT = [1, 6, 3, 4, 7, 2, 5]   # ترتيب العرض: نظام المدينة ثم المغاربة
SYSTEM = {1: 'madina', 6: 'madina', 3: 'madina', 4: 'madina', 7: 'madina', 2: 'habti', 5: 'habti'}
COUNT = {1: 6, 6: 6, 3: 3, 4: 5, 7: 5, 2: 2, 5: 2}   # عدّ كل مصحف، ليُعرف رأس الآية فيه (۝)


def marks(w, rw):
    text = text_of(w, rw)
    if not text:
        return None
    if rw in HABTI:
        m = ['صه'] if HABTI[rw] in text else []
    else:
        m = [v for k, v in MADINA.items() if k in text]
    if w.get('e', {}).get(str(COUNT[rw])):
        m.append('۝')
    return ' '.join(m)


def text_of(w, rw):
    if rw == 1:
        return w.get('h')
    t = w.get('t', {})
    if str(rw) in t:
        return t[str(rw)] or None
    return w.get('h')


def main():
    books = json.load(open(os.path.join(SRC, 'books.json'), encoding='utf-8'))
    bkeys = {b['key']: b for b in books['books']}

    # الكلمات: (السورة، الآية بالعدّ الكوفي، رقم الكلمة في الآية) ← رقم الكلمة في الموقع
    words, pos, first_page = {}, {}, {}
    vdir = os.path.join(WEB, 'v2')
    for f in sorted(os.listdir(vdir), key=lambda x: int(x.split('.')[0])):
        d = json.load(open(os.path.join(vdir, f), encoding='utf-8'))
        for L in d['l']:
            for w in L.get('k', []):
                if 'i' not in w or w['i'] in words:
                    continue
                words[w['i']] = w
                first_page[w['i']] = d['p']
    seq = collections.defaultdict(int)
    for i in sorted(words):
        w = words[i]
        ku = w['a'][5]
        if not w.get('h') or ku is None or (w.get('bas') and w['s'] != 1):
            continue
        seq[(w['s'], ku)] += 1
        pos[(w['s'], ku, seq[(w['s'], ku)])] = i

    # وقوف المصاحف
    stat = {rw: collections.Counter() for rw in RIWAYAT}
    mdiff = []          # مواضع اختلفت فيها مصاحف نظام المدينة الخمسة فيما بينها
    both = 0            # مواضع وقف فيها النظامان معًا
    habti_only = madina_only = 0
    for i in sorted(words):
        w = words[i]
        m = {rw: marks(w, rw) for rw in RIWAYAT}
        for rw, v in m.items():
            for x in (v or '').split():
                stat[rw][x] += 1
        md = {rw: m[rw] for rw in RIWAYAT if SYSTEM[rw] == 'madina' and m[rw] is not None}
        if len({' '.join(x for x in v.split() if x != '۝') for v in md.values()}) > 1:   # رأس الآية وحده خلاف في العدّ لا في الوقف
            mdiff.append([i, w['s'], w['a'][5], first_page[i], w.get('h') or '', {str(k): v for k, v in md.items()}])
        has_m = any(set((v or '').split()) - {'لا', '۝'} for v in md.values())
        has_h = any('صه' in (m[rw] or '') for rw in (2, 5))
        both += has_m and has_h
        habti_only += has_h and not has_m
        madina_only += has_m and not has_h

    # نقول الكتب
    ent = collections.defaultdict(list)
    n = 0
    for ln, line in enumerate(open(os.path.join(SRC, 'entries.tsv'), encoding='utf-8'), 1):
        if line.startswith('#') or not line.strip():
            continue
        f = line.rstrip('\n').split('\t')
        f += [''] * (9 - len(f))
        bk, s, a, k, grade, quote, loc, pid, note = f[:9]
        if bk not in bkeys:
            sys.exit(f'entries.tsv:{ln}: كتاب غير معروف {bk}')
        key = (int(s), int(a), int(k))
        if key not in pos:
            sys.exit(f'entries.tsv:{ln}: لا توجد كلمة في الموضع {key}')
        e = {'b': bk, 'g': grade, 'q': quote, 'l': loc}
        if note:
            e['n'] = note
        ent[pos[key]].append(e)
        n += 1
    order = {b['key']: j for j, b in enumerate(books['books'])}
    for v in ent.values():
        v.sort(key=lambda e: order[e['b']])

    out = {
        'terms': books['terms'],
        'books': books['books'],
        'mushafs': books['mushafs'],
        'stats': {str(rw): dict(stat[rw]) for rw in RIWAYAT},
        'overlap': {'both': both, 'habti_only': habti_only, 'madina_only': madina_only},
        'mdiff': mdiff,
        'w': {str(k): v for k, v in sorted(ent.items())},
        'ctx': {str(i): [words[i]['s'], words[i]['a'][5], first_page[i], words[i].get('h') or ''] for i in sorted(ent)},
    }
    p = os.path.join(WEB, 'waqf.json')
    with open(p, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(',', ':'))
    print(f'{p}: {n} نقلًا على {len(ent)} كلمة، و{len(mdiff)} موضعًا اختلفت فيه مصاحف نظام المدينة، '
          f'{os.path.getsize(p) // 1024} ك.ب')
    for rw in RIWAYAT:
        print(rw, dict(stat[rw]))
    print(out['overlap'])


if __name__ == '__main__':
    main()
