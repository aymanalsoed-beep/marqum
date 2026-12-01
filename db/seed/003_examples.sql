-- أمثلة تُحمَّل بعد الاستيراد: قراءتا مالك/ملك وأثر الرسم فيهما، وطبعة مصحف المدينة المطبوعة
SET search_path = quran, public;

WITH w AS (SELECT id FROM words WHERE surah_no = 1 AND slot = 11),
v1 AS (INSERT INTO qiraat_variants (word_id, reading, kind) SELECT id, 'مَٰلِكِ', 'farsh' FROM w RETURNING id),
v2 AS (INSERT INTO qiraat_variants (word_id, reading, kind) SELECT id, 'مَلِكِ', 'farsh' FROM w RETURNING id),
r1 AS (INSERT INTO qiraat_variant_readers (variant_id, reader_id)
       SELECT v1.id, r.id FROM v1, readers r WHERE r.role='qari' AND r.name IN ('عاصم','الكسائي','يعقوب','خلف العاشر')),
r2 AS (INSERT INTO qiraat_variant_readers (variant_id, reader_id)
       SELECT v2.id, r.id FROM v2, readers r WHERE r.role='qari' AND r.name IN ('نافع','ابن كثير','أبو عمرو','ابن عامر','حمزة','أبو جعفر')),
e AS (INSERT INTO rasm_effects (word_id, effect, explanation)
      SELECT id, 'ihtimal', 'رُسمت «ملك» بحذف الألف في جميع المصاحف، فاحتمل الرسم قراءة المد تقديرًا وقراءة القصر تحقيقًا' FROM w RETURNING id)
INSERT INTO rasm_effect_variants (effect_id, variant_id)
SELECT e.id, v1.id FROM e, v1 UNION ALL SELECT e.id, v2.id FROM e, v2;

INSERT INTO editions (title, kind, publisher, place, year_hijri, rawi_id, count_system_id, dabt_system_id, division_scheme_id,
                      rasm_preference, pages, lines_per_page, notes)
SELECT 'مصحف المدينة النبوية', 'print', 'مجمع الملك فهد لطباعة المصحف الشريف', 'المدينة المنورة', 1405,
       (SELECT id FROM readers WHERE name='حفص'), (SELECT id FROM count_systems WHERE name='الكوفي'),
       (SELECT id FROM dabt_systems WHERE name='ضبط المشارقة'),
       (SELECT id FROM division_schemes WHERE name LIKE 'أجزاء%'),
       'على ما رواه الشيخان الداني وأبو داود، مع ترجيح أبي داود عند الاختلاف غالبًا', 604, 15,
       'سنة أول طبعة. تُضاف بقية الطبعات وتفاصيلها من محادثة المصادر';
