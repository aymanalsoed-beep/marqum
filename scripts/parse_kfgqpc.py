"""يقرأ ملفات Word من مجمع الملك فهد ويخرج لكل رواية: [سورة][آية] = قائمة كلمات.
الاستعمال: python3 parse_kfgqpc.py document.xml out.json"""
import re, html, json, sys

DIGITS = '٠١٢٣٤٥٦٧٨٩'
NUM = re.compile(r'^۝?[٠-٩]+$')

def paragraphs(xml):
    for p in re.findall(r'<w:p[ >].*?</w:p>', xml, flags=re.S):
        t = ''.join(re.findall(r'<w:t(?: [^>]*)?>([^<]*)</w:t>', p))
        t = html.unescape(t).strip()
        if t:
            yield t

# أخطاء مطبعية ظاهرة في الملفات (سقوط مسافة بين كلمتين)، تُصحَّح قبل التقسيم
FIXES = {
    'قَتَرٞوَلَا': 'قَتَرٞ وَلَا',                 # الدوري V20، يونس 26
    'كَانُواْيَعۡمَلُونَ': 'كَانُواْ يَعۡمَلُونَ',   # الدوري V20، هود 78
}

def parse(xml):
    text = '\n'.join(paragraphs(xml))
    for a, b in FIXES.items():
        text = text.replace(a, b)
    # عنوان السورة قد يأتي ملتصقًا بآخر آية في السطر نفسه
    # رقم آية ملتصق بالكلمة بعده (يقع في ملف الدوري)
    text = re.sub(r'([٠-٩]+)(?=[^\s٠-٩])', r'\1 ', text)
    text = re.sub(r'\s*(سُورَةُ[^\n]*)', r'\n@@\1\n', text)
    surahs, cur, words, pending_basmala = [], None, [], False
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue
        if line.startswith('@@'):
            if cur is not None and words:
                cur['ayat'].append(words)  # آخر آية بلا رقم (لا يحدث عادة)
            cur = {'name': line[2:].split(None, 1)[1], 'ayat': [], 'basmala': None}
            surahs.append(cur); words = []; pending_basmala = True
            continue
        for tok in line.split():
            if NUM.match(tok):
                cur['ayat'].append(words); words = []
            else:
                words.append(tok)
        # سطر البسملة غير المرقمة في أول السورة
        if pending_basmala and words and not cur['ayat'] and len(words) == 4 and 'بِسْمِ' in strip(words[0]) + 'بِسْمِ':
            if strip(words[0]) == 'بسم':
                cur['basmala'] = words; words = []
        pending_basmala = False
    return surahs

MARKS = re.compile(r'[^ء-غف-يٱ]')
def strip(w):
    return MARKS.sub('', w)

if __name__ == '__main__':
    s = parse(open(sys.argv[1], encoding='utf8').read())
    json.dump(s, open(sys.argv[2], 'w'), ensure_ascii=False)
    print(len(s), 'سورة', sum(len(x['ayat']) for x in s), 'آية',
          sum(len(a) for x in s for a in x['ayat']), 'كلمة',
          sum(1 for x in s if x['basmala']), 'بسملة مستقلة')
