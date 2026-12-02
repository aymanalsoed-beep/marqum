#!/usr/bin/env bash
# يجمع الموقع في مجلد واحد جاهز للنشر: صفحات web/ وبياناتها، مع الخطوط من data/mushaf-data.
# الاستعمال: scripts/assemble_site.sh [مجلد الإخراج، افتراضيًا _site]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$ROOT/_site}"
F="$ROOT/data/mushaf-data"
rm -rf "$OUT"; mkdir -p "$OUT/fonts/pages/v1" "$OUT/fonts/pages/v2" "$OUT/fonts/riwayat"
cp -r "$ROOT/web/." "$OUT/"
# خطوط صفحات مصحف المدينة: v1 لطبعة 1405 (مضغوطة)، وv2 لطبعة 1421
unzip -q -o "$F/qul/fonts/page-fonts/qpc-v1-1405-604-pages.zip" -d "$OUT/fonts/pages/v1"
cp "$F"/qul/fonts/page-fonts/qpc-v2-1421-604-pages/p*.ttf "$OUT/fonts/pages/v2/"
# خطوط الروايات من مجمع الملك فهد
for r in hafs shubah qalun warsh bazzi duri susi; do
  cp "$(ls "$F/kfgqpc/$r/"*.ttf | head -1)" "$OUT/fonts/riwayat/$r.ttf"
done
# ترويسة السورة والبسملة واسم السورة
cp "$F/qul/fonts/other/quran-common.ttf" "$OUT/fonts/quran-common.ttf"
cp "$F/qul/fonts/surah-names/surah-name-v2.ttf" "$OUT/fonts/surah-name-v2.ttf"
touch "$OUT/.nojekyll"
echo "الموقع جاهز في $OUT ($(du -sh "$OUT" | cut -f1))"
