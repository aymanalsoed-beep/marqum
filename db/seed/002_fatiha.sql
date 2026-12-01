-- الفاتحة مثالًا كاملًا: الكلمات، والرسم، ونص حفص، والعدّ، وقراءة مالك/ملك
SET search_path = quran, public;

INSERT INTO words (surah_no, slot, is_basmala, imlai) VALUES
 (1, 1, true, 'بسم'),
 (1, 2, true, 'الله'),
 (1, 3, true, 'الرحمن'),
 (1, 4, true, 'الرحيم'),
 (1, 5, false, 'الحمد'),
 (1, 6, false, 'لله'),
 (1, 7, false, 'رب'),
 (1, 8, false, 'العالمين'),
 (1, 9, false, 'الرحمن'),
 (1, 10, false, 'الرحيم'),
 (1, 11, false, 'مالك'),
 (1, 12, false, 'يوم'),
 (1, 13, false, 'الدين'),
 (1, 14, false, 'إياك'),
 (1, 15, false, 'نعبد'),
 (1, 16, false, 'وإياك'),
 (1, 17, false, 'نستعين'),
 (1, 18, false, 'اهدنا'),
 (1, 19, false, 'الصراط'),
 (1, 20, false, 'المستقيم'),
 (1, 21, false, 'صراط'),
 (1, 22, false, 'الذين'),
 (1, 23, false, 'أنعمت'),
 (1, 24, false, 'عليهم'),
 (1, 25, false, 'غير'),
 (1, 26, false, 'المغضوب'),
 (1, 27, false, 'عليهم'),
 (1, 28, false, 'ولا'),
 (1, 29, false, 'الضالين');

-- الرسم واحد في الفاتحة لكل الرواة، فنسجله لحفص هنا، ويُنسخ لغيره عند الاستيراد
INSERT INTO word_rasm (word_id, rawi_id, rasm)
SELECT w.id, (SELECT id FROM readers WHERE name='حفص'), v.rasm
FROM (VALUES
  (1, 'بسم'),
  (2, 'الله'),
  (3, 'الرحمن'),
  (4, 'الرحيم'),
  (5, 'الحمد'),
  (6, 'لله'),
  (7, 'رب'),
  (8, 'العلمين'),
  (9, 'الرحمن'),
  (10, 'الرحيم'),
  (11, 'ملك'),
  (12, 'يوم'),
  (13, 'الدين'),
  (14, 'اياك'),
  (15, 'نعبد'),
  (16, 'واياك'),
  (17, 'نستعين'),
  (18, 'اهدنا'),
  (19, 'الصرط'),
  (20, 'المستقيم'),
  (21, 'صرط'),
  (22, 'الذين'),
  (23, 'انعمت'),
  (24, 'عليهم'),
  (25, 'غير'),
  (26, 'المغضوب'),
  (27, 'عليهم'),
  (28, 'ولا'),
  (29, 'الضالين')
) AS v(slot, rasm) JOIN words w ON w.surah_no=1 AND w.slot=v.slot;

INSERT INTO word_text (word_id, rawi_id, system_id, text)
SELECT w.id, (SELECT id FROM readers WHERE name='حفص'), (SELECT id FROM dabt_systems WHERE name='ضبط المشارقة'), v.t
FROM (VALUES
  (1, 'بِسْمِ'),
  (2, 'ٱللَّهِ'),
  (3, 'ٱلرَّحْمَٰنِ'),
  (4, 'ٱلرَّحِيمِ'),
  (5, 'ٱلْحَمْدُ'),
  (6, 'لِلَّهِ'),
  (7, 'رَبِّ'),
  (8, 'ٱلْعَٰلَمِينَ'),
  (9, 'ٱلرَّحْمَٰنِ'),
  (10, 'ٱلرَّحِيمِ'),
  (11, 'مَٰلِكِ'),
  (12, 'يَوْمِ'),
  (13, 'ٱلدِّينِ'),
  (14, 'إِيَّاكَ'),
  (15, 'نَعْبُدُ'),
  (16, 'وَإِيَّاكَ'),
  (17, 'نَسْتَعِينُ'),
  (18, 'ٱهْدِنَا'),
  (19, 'ٱلصِّرَٰطَ'),
  (20, 'ٱلْمُسْتَقِيمَ'),
  (21, 'صِرَٰطَ'),
  (22, 'ٱلَّذِينَ'),
  (23, 'أَنْعَمْتَ'),
  (24, 'عَلَيْهِمْ'),
  (25, 'غَيْرِ'),
  (26, 'ٱلْمَغْضُوبِ'),
  (27, 'عَلَيْهِمْ'),
  (28, 'وَلَا'),
  (29, 'ٱلضَّآلِّينَ')
) AS v(slot, t) JOIN words w ON w.surah_no=1 AND w.slot=v.slot;

-- العدّ: المكي والكوفي يعدّان البسملة ولا يعدّان «أنعمت عليهم»، والباقون بالعكس
INSERT INTO ayah_ends (count_system_id, word_id, surah_no, ayah_no)
SELECT cs.id, w.id, 1, e.ayah
FROM count_systems cs
CROSS JOIN LATERAL (
  SELECT * FROM (VALUES (4,1),(8,2),(10,3),(13,4),(17,5),(20,6),(29,7)) v(slot, ayah)
   WHERE cs.name IN ('المكي','الكوفي')
  UNION ALL
  SELECT * FROM (VALUES (8,1),(10,2),(13,3),(17,4),(20,5),(24,6),(29,7)) v(slot, ayah)
   WHERE cs.name NOT IN ('المكي','الكوفي')
) e
JOIN words w ON w.surah_no = 1 AND w.slot = e.slot;

-- موضعا الخلاف
INSERT INTO count_disputes (word_id, notes)
SELECT id, n FROM (VALUES
  (4,  'البسملة: عدّها المكي والكوفي آية من الفاتحة'),
  (24, '«أنعمت عليهم»: عدّها المدنيان والشامي والبصري والحمصي')
) v(slot, n) JOIN words w ON w.surah_no = 1 AND w.slot = v.slot;

INSERT INTO count_dispute_positions (dispute_id, count_system_id, counted)
SELECT d.id, cs.id,
       CASE WHEN w.slot = 4 THEN cs.name IN ('المكي','الكوفي')
            ELSE cs.name NOT IN ('المكي','الكوفي') END
FROM count_disputes d JOIN words w ON w.id = d.word_id CROSS JOIN count_systems cs;

-- مالك/ملك، وأثر الرسم: كُتبت بلا ألف فاحتملت القراءتين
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

INSERT INTO editions (title, publisher, place, year_hijri, rawi_id, count_system_id, dabt_system_id, division_scheme_id,
                      rasm_preference, pages, lines_per_page, notes)
SELECT 'مصحف المدينة النبوية', 'مجمع الملك فهد لطباعة المصحف الشريف', 'المدينة المنورة', 1405,
       (SELECT id FROM readers WHERE name='حفص'), (SELECT id FROM count_systems WHERE name='الكوفي'),
       (SELECT id FROM dabt_systems WHERE name='ضبط المشارقة'),
       (SELECT id FROM division_schemes WHERE name LIKE 'أجزاء%'),
       'على ما رواه الشيخان الداني وأبو داود، مع ترجيح أبي داود عند الاختلاف غالبًا', 604, 15,
       'سنة أول طبعة. تُضاف بقية الطبعات وتفاصيلها من محادثة المصادر';
