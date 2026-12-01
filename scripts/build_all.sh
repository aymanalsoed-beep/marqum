#!/usr/bin/env bash
# يبني قاعدة البيانات كاملة من ملفات المجمع.
# الاستعمال: scripts/build_all.sh <مجلد ملفات المجمع kfgqpc> <اسم قاعدة البيانات>
set -euo pipefail
SRC=${1:?مجلد kfgqpc}; DB=${2:-marqum}
ROOT=$(cd "$(dirname "$0")/.." && pwd); WORK=$(mktemp -d)
declare -A FILES=([hafs]="hafs/KFGQPC Hafs V30.docx" [qalun]="qalun/KFGQPC Qalun V30.docx" \
                  [bazzi]="bazzi/KFGQPC Bazzi V30.docx" [duri]="duri/UthmanicDouri V20.docx")
for r in "${!FILES[@]}"; do
  unzip -p "$SRC/${FILES[$r]}" word/document.xml > "$WORK/$r.xml"
  python3 -I "$ROOT/scripts/parse_kfgqpc.py" "$WORK/$r.xml" "$WORK/$r.json"
done
python3 -I "$ROOT/scripts/build_import.py" "$WORK" "$WORK/import"
psql -v ON_ERROR_STOP=1 -q -d "$DB" -f "$ROOT/db/schema.sql"
psql -v ON_ERROR_STOP=1 -q -d "$DB" -f "$ROOT/db/seed/001_reference.sql"
(cd "$WORK/import" && psql -v ON_ERROR_STOP=1 -q -d "$DB" -f load.sql)
psql -v ON_ERROR_STOP=1 -q -d "$DB" -f "$ROOT/db/seed/003_examples.sql"
echo "تم. الملفات الوسيطة في $WORK"
