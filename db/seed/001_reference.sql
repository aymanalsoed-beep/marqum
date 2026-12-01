-- بيانات مرجعية ثابتة: القراء والرواة، الأعداد، أنظمة الضبط والتقسيم، المصاحف العثمانية
SET search_path = quran, public;

-- القراء العشرة ورواتهم
WITH q(name, ord, r1, r2) AS (VALUES
  ('نافع',       1, 'قالون',     'ورش'),
  ('ابن كثير',   2, 'البزي',     'قنبل'),
  ('أبو عمرو',   3, 'الدوري',    'السوسي'),
  ('ابن عامر',   4, 'هشام',      'ابن ذكوان'),
  ('عاصم',       5, 'شعبة',      'حفص'),
  ('حمزة',       6, 'خلف',       'خلاد'),
  ('الكسائي',    7, 'أبو الحارث', 'الدوري'),
  ('أبو جعفر',   8, 'ابن وردان', 'ابن جماز'),
  ('يعقوب',      9, 'رويس',      'روح'),
  ('خلف العاشر', 10, 'إسحاق',     'إدريس')
), ins AS (
  INSERT INTO readers (name, role, sort_order)
  SELECT name, 'qari', ord FROM q RETURNING id, name
)
INSERT INTO readers (name, role, parent_id, sort_order)
SELECT r.name, 'rawi', ins.id, q.ord * 10 + r.n
FROM q JOIN ins ON ins.name = q.name
CROSS JOIN LATERAL (VALUES (q.r1, 1), (q.r2, 2)) AS r(name, n);

INSERT INTO count_systems (name) VALUES
 ('المدني الأول'), ('المدني الأخير'), ('المكي'), ('الشامي'), ('البصري'), ('الكوفي'), ('الحمصي');

INSERT INTO amsar_masahif (name) VALUES
 ('المدني'), ('المكي'), ('الشامي'), ('البصري'), ('الكوفي'), ('الإمام');

INSERT INTO rasm_authorities (name) VALUES ('أبو عمرو الداني'), ('أبو داود سليمان بن نجاح');

INSERT INTO rasm_phenomena (name) VALUES
 ('الحذف'), ('الزيادة'), ('الهمز'), ('البدل'), ('الفصل والوصل'), ('ما فيه قراءتان فكتب على إحداهما');

INSERT INTO dabt_systems (name, notes) VALUES
 ('ضبط المشارقة', 'على طريقة الخليل، وهو المعمول به في مصاحف المشرق'),
 ('ضبط المغاربة', 'على ما في المحكم للداني وأصول الضبط لأبي داود، وهو المعمول به في مصاحف المغرب');

INSERT INTO division_schemes (name, notes) VALUES
 ('أجزاء وأحزاب وأرباع (المشارقة)', '30 جزءًا، 60 حزبًا، 240 ربعًا'),
 ('أحزاب وأثمان (المغاربة)', '60 حزبًا، في كل حزب ثمانية أثمان');

INSERT INTO surahs (no, name_ar, revelation, has_basmala) VALUES (1, 'الفاتحة', 'makki', true);
