"""يبني web/data/shawahid.json: شواهد الخلاف من المتون لكل كلمة فيها خلاف في العدّ أو الرسم، ولمسائل الضبط.

- العدّ: من «ناظمة الزهر» للشاطبي و«الفرائد الحسان» لعبد الفتاح القاضي. تُحصر الأبيات في باب السورة،
  ثم يُختار منها ما ذكر الكلمة (أو التي قبلها). فإن لم يُذكر لفظها والباب قصير عُرض الباب كله مطويًّا.
- الرسم: من «عقيلة أتراب القصائد» للشاطبي. يُبحث أولًا في باب السور الذي يشمل السورة، ثم في الأبواب
  الموضوعية بشرط تطابق هيكل الكلمة تمامًا (أربعة أحرف فأكثر).
- الضبط: من «ذيل مورد الظمآن» للخراز، بربط يدوي بين مسائل الحسنين وأبيات الذيل (DABT أدناه).

الاستعمال: python3 scripts/build_shawahid.py
"""
import json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, 'web', 'data')
import importlib.util
spec = importlib.util.spec_from_file_location('bm', os.path.join(ROOT, 'scripts', 'build_mutun.py'))
bm = importlib.util.module_from_spec(spec); spec.loader.exec_module(bm)

def R(a, b): return list(range(a, b + 1))

# أبواب ناظمة الزهر (برقم الباب) والسور التي تشملها
NAZIMA_SECS = {i + 2: [s] for i, s in enumerate(range(1, 26))}   # الأبواب 2..26 = الفاتحة..الفرقان
NAZIMA_SECS.update({27: [26, 27, 28], 28: [29], 29: [30], 30: R(31, 34), 31: [35], 32: [36, 37], 33: [38],
                    34: [39, 40], 35: [41], 36: [42], 37: [43], 38: R(44, 47), 39: R(48, 54), 40: R(54, 57),
                    41: R(57, 66), 42: [67], 43: [68, 69], 44: [70, 71, 72], 45: [73, 74], 46: R(75, 102), 47: R(103, 114)})
# أبواب العقيلة المرتبة على السور
AQILA_FARSH = {1: R(2, 7), 2: R(7, 19), 3: R(19, 38), 4: R(38, 114)}

# أبيات العقيلة المقبولة شاهدًا لكل سورة بعد مراجعة المطابقة الآلية يدويًّا (ما سواها يُترك حتى يُراجع)
AQILA_OK = {2: [54, 55], 3: [61, 139], 5: [64], 6: [58, 67, 139], 7: [69, 131], 9: [78], 10: [178], 12: [83],
            17: [87], 18: [90], 19: [139], 21: [93, 139], 23: [95, 96, 131, 139], 25: [98, 131], 26: [99],
            27: [101], 28: [101], 36: [105], 39: [118], 40: [107, 131], 42: [110], 43: [111, 131], 46: [112],
            55: [125], 72: [117], 78: [116], 81: [120], 89: [118], 91: [120]}

# مسائل الحسنين ← أبيات الذيل (ما لم يُعرف له بيت صريح تُرك)
DABT = {
    'الضمة': R(6, 7), 'موضع الضمة': R(6, 7), 'الفتحة والكسرة': R(6, 7),
    'علامة السكون': [29], 'مواضع علامة السكون': [29], 'علامة التشديد': R(29, 34), 'ما يخلو من علامة السكون': [45],
    'هيئة تنوين الضم': [8], 'موضع تنوين الفتح مع الألف': R(9, 12), 'التنوين عند حروف الإظهار': [14],
    'التنوين المتتابع المنصوب عند الإدغام والإخفاء': R(14, 15), 'التنوين عند الباء (الإقلاب)': [19],
    'التنوين عند حروف الإخفاء': [14, 17, 18], 'موضع تنوين الكسر': R(7, 8), 'التنوين عند حروف «لم نر»': [15],
    'التنوين عند الواو والياء': R(16, 17),
    'الإدغام الناقص في الواو والياء': R(23, 24), 'الإقلاب': R(21, 22), 'النون الساكنة عند حروف الإظهار': [20],
    'الإدغام الكامل في حروف «لم نر»': R(21, 22), 'الإخفاء': [21],
    'علامة المد وإلحاق حروف المد': R(35, 40),
    'الإدغام الناقص بين الحروف (بسطت، فرطت)': R(46, 48), 'الحرف المظهر': R(43, 44), 'الإدغام الكامل بين الحروف': [45],
    'موضع الهمزة المضمومة على الألف': R(58, 59), 'ضبط الهمزة المنقولة (ورش)': R(85, 87),
    'الهمزتان المجتمعتان في كلمة': R(64, 68), 'ألف الإدخال بين الهمزتين': R(72, 76), '«ءالذكرين» ونحوها': R(77, 78),
    'الهمزة المفردة المسهلة بين بين': R(49, 51), 'الهمزة المفردة المبدلة حرفا متحركا': R(52, 53),
    'الثانية المسهلة من همزتي الكلمة': R(67, 70),
    'الأولى المسهلة من همزتين متفقتين في كلمتين (قالون والبزي)': R(54, 56),
    'الثانية المسهلة من همزتين متفقتين في كلمتين (ورش وقنبل)': R(54, 56),
    'الثانية المسهلة من همزتين مختلفتين في كلمتين': R(54, 56), 'الهمزة الساكنة المبدلة حرف مد': R(51, 52),
    'علامة همزة الوصل': R(80, 82), 'علامة الابتداء بهمزة الوصل': R(83, 84),
    'النون المحذوفة في «نُۨجي»': [103], 'الياء المحذوفة من نحو «النبيين»': R(89, 90), 'الياء في «إيلافهم»': [102],
    'الألف المحذوفة لوجود عوضها (الواو والياء)': R(97, 98),
    'الياء الزائدة بعد الهمزة في نحو «من تلقاءِي نفسي»': [113, 115], 'الياء الزائدة في «بأييد»': R(114, 116),
    'الحركة المختلسة': [25], 'الفتحة الممالة': [26],
    'أي طرفي اللام ألف هو الهمزة': R(117, 118), 'موضع علامة المد على اللام ألف': [119],
    'الهمزة بين اللام والألف المعانقة': [121, 122], 'إلحاق الألف المعانقة المحذوفة': R(99, 100),
    'الهمزة بعد اللام ألف': [122], 'اللام ألف غير المضفرة': [120], 'النقل في اللام ألف (ورش)': R(85, 87),
}

HARAKAT = re.compile('[ؐ-ًؚ-ٰٟۖ-ۭـ]')
def norm(s):
    s = HARAKAT.sub('', s)
    s = re.sub('[أإآٱ]', 'ا', s).replace('ة', 'ه').replace('ى', 'ي').replace('ؤ', 'و').replace('ئ', 'ي')
    return re.sub('[^ء-ي ]', ' ', s)
def strip(tok):
    t = tok
    if len(t) > 3 and t[0] in 'وف': t = t[1:]
    if len(t) > 4 and t.startswith('ال'): t = t[2:]
    return t.replace('ا', '').replace('ء', '')
def skel(tok):
    """هيكل الكلمة دون حروف المد والهمز وبلا سوابق الواو والفاء وأل. والقصير يُقابل بصورته كاملة."""
    t = strip(tok); k = re.sub('[وي]', '', t)
    return k if len(k) >= 3 else '=' + t
def toks(s): return [skel(t) for t in norm(s).split() if t]
def hit(word_sk, verse_sks, exact=False):
    if word_sk.startswith('=') or exact: return word_sk in verse_sks
    return any(v == word_sk or (not v.startswith('=') and len(v) >= 3 and abs(len(word_sk) - len(v)) <= 1
               and (word_sk.startswith(v) or v.startswith(word_sk))) for v in verse_sks)


def load(mid):
    m = bm.parse(os.path.join(ROOT, 'data', 'mutun', mid + '.txt'))
    verses = {}
    for si, s in enumerate(m['secs']):
        for n, a, b in s['v']: verses[n] = {'n': n, 'a': a, 'b': b, 'sec': si, 'loc': s['loc'], 'sk': toks(a + ' ' + b)}
    return m, verses


def main():
    nz_m, NZ = load('nazima'); fr_m, FR = load('faraid'); aq_m, AQ = load('aqila'); dh_m, DH = load('dhayl')
    # سور كل باب
    nz_sur, fr_sur = {}, {}
    for si, ss in NAZIMA_SECS.items():
        for s in ss: nz_sur.setdefault(s, []).append(si)
    for si, sec in enumerate(fr_m['secs']):
        for s in sec['loc'].split(','):
            if s.strip() and s.strip() != '0': fr_sur.setdefault(int(s), []).append(si)
    aq_sur = {}
    for si, ss in AQILA_FARSH.items():
        for s in ss: aq_sur.setdefault(s, []).append(si)

    def pick(V, secs, sks, exact=False):
        pool = [v for v in V.values() if v['sec'] in secs]
        got = [v['n'] for v in pool if any(hit(k, v['sk'], exact) for k in sks)]
        return got, [v['n'] for v in pool]

    words = []
    for f in sorted(os.listdir(os.path.join(WEB, 'v2')), key=lambda x: int(x.split('.')[0]) if x[0].isdigit() else 0):
        if not f[0].isdigit(): continue
        P = json.load(open(os.path.join(WEB, 'v2', f), encoding='utf8'))
        for L in P['l']:
            for w in L.get('k', []):
                if 'i' in w: words.append(w)
    words.sort(key=lambda w: w['i'])
    seen, count, rasm = set(), {}, {}
    st = {'c': 0, 'c_nz': 0, 'c_fr': 0, 'r': 0, 'r_hit': 0}
    for j, w in enumerate(words):
        if w['i'] in seen: continue
        seen.add(w['i'])
        if not w.get('h'): continue
        s = w['s']; sk = toks(w['h'])
        if w.get('d'):
            st['c'] += 1
            prev = words[j - 1] if j and words[j - 1]['s'] == s and words[j - 1].get('h') else None
            keys = sk + (toks(prev['h']) if prev else [])
            e = {}
            for key, V, secmap in (('nz', NZ, nz_sur), ('fr', FR, fr_sur)):
                secs = secmap.get(s, [])
                got, pool = pick(V, secs, sk)
                if not got and prev: got, pool = pick(V, secs, [k for k in toks(prev['h']) if not k.startswith('=')])
                if got: e[key] = got; st['c_' + key] += 1
                elif pool and len(pool) <= 12: e[key + 'a'] = [pool[0], pool[-1]]   # الباب كله مطويًّا
            if e: count[w['i']] = e
        if w.get('r'):
            st['r'] += 1
            forms = set(sk)
            for v in w['r'].values(): forms.update(toks(v))
            got, _ = pick(AQ, aq_sur.get(s, []), forms)
            if not got:
                got, _ = pick(AQ, set(range(5, 31)), {k for k in forms if len(k) >= 4 and not k.startswith('=')}, True)
            got = [n for n in got if n in AQILA_OK.get(s, ())]
            if got: rasm[w['i']] = got[:3]; st['r_hit'] += 1
    used = {'nz': set(), 'fr': set(), 'aq': set(), 'dh': set()}
    for e in count.values():
        for k, v in e.items():
            if k.endswith('a'): used[k[:2]].update(range(v[0], v[1] + 1))
            else: used[k].update(v)
    for v in rasm.values(): used['aq'].update(v)
    H = json.load(open(os.path.join(WEB, 'dabt_hasanin.json'), encoding='utf8'))
    names = {m['name'] for m in H['items']}
    for k, v in DABT.items():
        assert k in names, k
        used['dh'].update(v)

    def pack(V, ns, m): return {n: [V[n]['a'], V[n]['b'], m['secs'][V[n]['sec']]['t']] for n in sorted(ns)}
    out = {
        'src': {
            'nz': {'t': nz_m['title'], 'by': nz_m['meta']['الناظم'], 'ref': 'خزانة المعارف 1300149'},
            'fr': {'t': fr_m['title'], 'by': fr_m['meta']['الناظم'], 'ref': 'خزانة المعارف 8649، ص5–18'},
            'aq': {'t': aq_m['title'], 'by': aq_m['meta']['الناظم'], 'ref': 'خزانة المعارف 802987'},
            'dh': {'t': dh_m['title'], 'by': dh_m['meta']['الناظم'], 'ref': 'دليل الحيران للمارغني، خزانة المعارف 1484'},
        },
        'v': {'nz': pack(NZ, used['nz'], nz_m), 'fr': pack(FR, used['fr'], fr_m), 'aq': pack(AQ, used['aq'], aq_m), 'dh': pack(DH, used['dh'], dh_m)},
        'count': count, 'rasm': rasm, 'dabt': DABT,
    }
    json.dump(out, open(os.path.join(WEB, 'shawahid.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print(st, 'count entries', len(count), 'rasm entries', len(rasm), 'dabt', len(DABT))


if __name__ == '__main__':
    main()
