# شرح المخطط

```mermaid
erDiagram
    surahs ||--o{ words : "تحتوي"
    words ||--o{ word_text : "نصها ورسمها في كل طبعة"
    editions ||--o{ word_text : ""
    words ||--o{ amsar_variants : "اختلاف المصاحف العثمانية"
    words ||--o{ rasm_opinions : "قول الداني وأبي داود"
    words ||--o{ ayah_ends : "رأس آية في عدّ"
    words ||--o| count_disputes : "موضع خلاف في العد"
    words ||--o{ divisions : "بداية جزء أو حزب"
    words ||--o{ edition_layout : "صفحتها وسطرها في طبعة"
    words ||--o{ qiraat_variants : "أوجه قراءتها"
    count_systems ||--o{ ayah_ends : ""
    count_disputes ||--o{ count_dispute_positions : "من عدّ ومن ترك"
    count_disputes ||--o{ count_effects : "أثر العد في القراءة"
    qiraat_variants ||--o{ qiraat_variant_readers : "من قرأ بها"
    readers ||--o{ readers : "القارئ ثم الراوي ثم الطريق"
    rasm_effects }o--o{ qiraat_variants : "أثر الرسم في القراءة"
    editions ||--o{ edition_layout : ""
    editions ||--o{ edition_lines : "أسطر الصفحات"
    editions }o--|| readers : "الرواية"
    editions }o--|| count_systems : "العدّ المعتمد"
    editions }o--|| dabt_systems : "نظام الضبط"
    editions }o--|| division_schemes : "التحزيب"
    sources ||--o{ poem_verses : "أبيات المنظومة"
    sources ||--o{ citations : "النقول"
    shawahid }o--|| poem_verses : ""
    shawahid }o--|| citations : ""
```

## المجموعات

**السور والكلمات.** `surahs` و`words`. الكلمة تحمل سورتها وموضعها (`slot`) وصورتها الإملائية للبحث فقط. البسملة تُسجَّل كلمات في الفاتحة وحدها لأنها موضع الخلاف في العد؛ أما البسملة في أول بقية السور فتُعرض في الواجهة ولا تُعدّ.

**القراء.** `readers` جدول واحد متدرج: القارئ (`qari`) تحته راوياه (`rawi`) تحتهما الطرق (`tariq`). أوجه القراءة تُنسب إلى أي مستوى منها.

**الرسم.** ثلاث طبقات:
1. `word_text.rasm`: هيكل الكلمة بلا ضبط في كل طبعة. إذا لم يوجد صف لطبعة فالكلمة ليست في مصحفها.
2. `amsar_variants`: ما اختلفت فيه المصاحف العثمانية.
3. `rasm_opinions`: ما نقله كل إمام من أئمة الرسم، مصنفًا على ظواهر الرسم الست (`rasm_phenomena`).

**الضبط.** `dabt_systems` (المشارقة والمغاربة)، و`dabt_marks` فهرس العلامات في كل نظام، و`word_text.text` الكلمة مضبوطة كاملة كما في الطبعة، و`word_dabt_marks` العلامات الخاصة على الكلمة لشرحها في المصحف التفاعلي.

**العدّ.** `count_systems` الأعداد، و`ayah_ends` رؤوس الآي في كل عدّ، و`count_disputes` مع `count_dispute_positions` مواضع الخلاف ومن عدّ كلًّا منها ومن تركه. الواجهتان `word_ayah` و`surah_ayah_counts` تستخرجان رقم آية كل كلمة وعدد آي كل سورة في كل عدّ.

**التحزيب والتجزئة.** `division_schemes` و`divisions`: بداية كل وحدة بالكلمة.

**الطبعات.** `editions` منهج الطبعة (الرواية، العدّ، الضبط، التحزيب، الترجيح في الرسم، عدد الصفحات والأسطر)، و`edition_lines` أسطر كل صفحة ونوع كل سطر، و`edition_layout` موضع كل كلمة في صفحات الطبعة وأسطرها ورمزها في خط الصفحة.

**القراءات وأثر الرسم والعدّ.** `qiraat_variants` و`qiraat_variant_readers`، ثم `rasm_effects` (احتمال الرسم، موافقة مصحف المصر، الزيادة والنقص) مربوطًا بالأوجه، و`count_effects` (مثل إمالة رؤوس الآي عند من يميلها).

**الشواهد.** `sources` الكتب والمنظومات، و`poem_verses` أبيات المنظومات، و`citations` النقول من الكتب، و`shawahid` يربط الشاهد بالمسألة عبر `subject_type` و`subject_id`.
