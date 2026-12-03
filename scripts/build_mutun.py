"""يبني بيانات قسم المتون في الموقع من data/mutun/*.txt وشروحها data/mutun/sharh/*.json.

صيغة المتن: سطر «# العنوان»، وأسطر «@ مفتاح: قيمة»، وعناوين الأبواب «## الباب|الموضع»،
والأبيات «رقم|الصدر|العجز». والشرح JSON فيه items، لكل عنصر from وto (أرقام الأبيات) وloc وtext
وbayan وnote اختياريان.

الاستعمال: python3 scripts/build_mutun.py
"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, OUT = os.path.join(ROOT, 'data', 'mutun'), os.path.join(ROOT, 'web', 'data', 'mutun')
ORDER = [('aqila', 'رسم'), ('dhayl', 'ضبط'), ('nazima', 'عدّ'), ('faraid', 'عدّ')]


def parse(path):
    m = {'meta': {}, 'secs': []}
    for line in open(path, encoding='utf8'):
        line = line.rstrip('\n')
        if not line.strip(): continue
        if line.startswith('## '):
            t, _, loc = line[3:].partition('|')
            m['secs'].append({'t': t.strip(), 'loc': loc.strip(), 'v': []})
        elif line.startswith('# '): m['title'] = line[2:].strip()
        elif line.startswith('@ '):
            k, _, v = line[2:].partition(':'); m['meta'][k.strip()] = v.strip()
        else:
            n, a, b = line.split('|')
            m['secs'][-1]['v'].append([int(n), a.strip(), b.strip()])
    return m


def main():
    os.makedirs(OUT, exist_ok=True)
    index = []
    for mid, fann in ORDER:
        m = parse(os.path.join(SRC, mid + '.txt'))
        nums = [v[0] for s in m['secs'] for v in s['v']]
        assert nums == list(range(nums[0], nums[0] + len(nums))), f'{mid}: ترقيم الأبيات غير متتابع'
        sp = os.path.join(SRC, 'sharh', mid + '.json')
        sh = json.load(open(sp, encoding='utf8')) if os.path.exists(sp) else None
        if sh:
            for it in sh['items']: assert it['from'] in nums and it['to'] in nums, (mid, it['from'])
        m['id'], m['fann'], m['sharh'] = mid, fann, sh
        json.dump(m, open(os.path.join(OUT, mid + '.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
        covered = sum(it['to'] - it['from'] + 1 for it in sh['items']) if sh else 0
        index.append({'id': mid, 'title': m['title'], 'fann': fann, 'nazim': m['meta'].get('الناظم', ''),
                      'count': len(nums), 'partial': m['meta'].get('المنقول', ''), 'sharh': sh and {'book': sh['book'], 'author': sh['author']}, 'covered': covered})
        print(f'{mid}: {len(nums)} بيتًا، مشروح منها {covered}')
    json.dump(index, open(os.path.join(OUT, 'index.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
