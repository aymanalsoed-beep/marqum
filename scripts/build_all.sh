#!/usr/bin/env bash
# يبني قاعدة البيانات كاملة من ملفات المجمع.
# الاستعمال: scripts/build_all.sh <مجلد mushaf-data (فيه kfgqpc وqul)> <اسم قاعدة البيانات>
set -euo pipefail
DATA=${1:?مجلد mushaf-data}; SRC="$DATA/kfgqpc"; DB=${2:-marqum}
ROOT=$(cd "$(dirname "$0")/.." && pwd); WORK=$(mktemp -d)
declare -A FILES=([hafs]="hafs/KFGQPC Hafs V30.docx" [qalun]="qalun/KFGQPC Qalun V30.docx" \
                  [bazzi]="bazzi/KFGQPC Bazzi V30.docx" [duri]="duri/UthmanicDouri V20.docx" \
                  [warsh]="warsh/KFGQPC Warsh V30.docx" [shubah]="shubah/KFGQPC Shubah V30.docx" [susi]="susi/KFGQPC Susi V30.docx")
for r in "${!FILES[@]}"; do
  unzip -p "$SRC/${FILES[$r]}" word/document.xml > "$WORK/$r.xml"
  python3 -I "$ROOT/scripts/parse_kfgqpc.py" "$WORK/$r.xml" "$WORK/$r.json"
done
python3 -I "$ROOT/scripts/build_import.py" "$WORK" "$WORK/import"
python3 -I "$ROOT/scripts/count_from_dani.py" "$WORK/import"
python3 -I "$ROOT/scripts/import_layouts.py" "$DATA" "$WORK/import"
psql -v ON_ERROR_STOP=1 -q -d "$DB" -f "$ROOT/db/schema.sql"
psql -v ON_ERROR_STOP=1 -q -d "$DB" -f "$ROOT/db/seed/001_reference.sql"
(cd "$WORK/import" && psql -v ON_ERROR_STOP=1 -q -d "$DB" -f load.sql && psql -v ON_ERROR_STOP=1 -q -d "$DB" -f load_dani.sql && psql -v ON_ERROR_STOP=1 -q -d "$DB" -f load_layouts.sql)
psql -v ON_ERROR_STOP=1 -q -d "$DB" -f "$ROOT/db/seed/003_examples.sql"
python3 -I "$ROOT/scripts/import_divisions.py" "$WORK" "$DB"
echo "تم. الملفات الوسيطة في $WORK"
