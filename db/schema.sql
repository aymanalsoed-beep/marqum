-- =====================================================================
-- مرقوم: مخطط قاعدة بيانات النص القرآني (PostgreSQL 15+)
-- الوحدة الأساسية: الكلمة. كل ما سواها (الآية، الحزب، الصفحة، الخلاف)
-- يُعلَّق على الكلمة، حتى لا يرتبط النص بعدٍّ واحد أو طبعة واحدة.
-- =====================================================================

BEGIN;

CREATE SCHEMA IF NOT EXISTS quran;
SET search_path = quran, public;

-- ---------------------------------------------------------------------
-- 1. المراجع: الكتب والمنظومات والشواهد
-- ---------------------------------------------------------------------

CREATE TABLE sources (
    id           serial PRIMARY KEY,
    title        text NOT NULL,
    author       text,
    author_death_hijri int,
    kind         text NOT NULL CHECK (kind IN ('prose','poem','commentary','study','mushaf','dataset')),
    science      text CHECK (science IN ('rasm','dabt','add','qiraat','tajzi2a','general')),
    url          text,
    notes        text
);
COMMENT ON TABLE sources IS 'كتب الرسم والضبط والعد والقراءات، والمنظومات، ومصادر البيانات الرقمية';

CREATE TABLE poem_verses (
    id         serial PRIMARY KEY,
    source_id  int NOT NULL REFERENCES sources(id),
    verse_no   int NOT NULL,
    sadr       text NOT NULL,
    ajuz       text NOT NULL,
    UNIQUE (source_id, verse_no)
);
COMMENT ON TABLE poem_verses IS 'أبيات المنظومات (العقيلة، المورد، ناظمة الزهر...) بيتًا بيتًا';

CREATE TABLE citations (
    id         serial PRIMARY KEY,
    source_id  int NOT NULL REFERENCES sources(id),
    volume     text,
    page       text,
    quote      text NOT NULL,
    notes      text
);
COMMENT ON TABLE citations IS 'نصوص منقولة من الكتب المنثورة مع الجزء والصفحة';

-- ---------------------------------------------------------------------
-- 2. القراء والرواة والطرق
-- ---------------------------------------------------------------------

CREATE TABLE readers (
    id         serial PRIMARY KEY,
    name       text NOT NULL,
    role       text NOT NULL CHECK (role IN ('qari','rawi','tariq')),
    parent_id  int REFERENCES readers(id),
    death_hijri int,
    sort_order int,
    UNIQUE (name, role, parent_id)
);
COMMENT ON TABLE readers IS 'القراء العشرة، ورواتهم، والطرق تحت الرواة';

-- ---------------------------------------------------------------------
-- 3. السور والكلمات (العمود الفقري)
-- ---------------------------------------------------------------------

CREATE TABLE surahs (
    no            smallint PRIMARY KEY CHECK (no BETWEEN 1 AND 114),
    name_ar       text NOT NULL,
    revelation    text CHECK (revelation IN ('makki','madani')),
    has_basmala   boolean NOT NULL DEFAULT true
);

CREATE TABLE words (
    id          bigserial PRIMARY KEY,
    surah_no    smallint NOT NULL REFERENCES surahs(no),
    slot        numeric(10,3) NOT NULL,
    is_basmala  boolean NOT NULL DEFAULT false,
    search_text text NOT NULL,
    UNIQUE (surah_no, slot)
);
COMMENT ON TABLE words IS
  'موضع كل كلمة في السورة. الترقيم مستقل عن العد، فالآية تُستخرج من جدول ayah_ends. '
  'slot رقم عشري ليمكن إدراج كلمة توجد في بعض المصاحف دون بعض (مثل «من» في التوبة 100 في المصحف المكي)';
COMMENT ON COLUMN words.search_text IS 'حروف الكلمة بلا ضبط ولا همز، موحّدة الألفات، للبحث والمطابقة';

-- ---------------------------------------------------------------------
-- 4. الرسم: المصاحف العثمانية، واختلاف الشيخين، ونص الرسم لكل رواية
-- ---------------------------------------------------------------------

CREATE TABLE amsar_masahif (
    id    serial PRIMARY KEY,
    name  text NOT NULL UNIQUE
);
COMMENT ON TABLE amsar_masahif IS 'المصاحف التي وجّهها عثمان: المدني، المكي، الشامي، البصري، الكوفي، والإمام';

CREATE TABLE amsar_variants (
    id          serial PRIMARY KEY,
    word_id     bigint NOT NULL REFERENCES words(id),
    mushaf_id   int NOT NULL REFERENCES amsar_masahif(id),
    rasm        text NOT NULL,
    notes       text,
    UNIQUE (word_id, mushaf_id)
);
COMMENT ON TABLE amsar_variants IS 'اختلاف المصاحف العثمانية في رسم كلمة (ووصى/وأوصى، سارعوا/وسارعوا)';

CREATE TABLE rasm_authorities (
    id     serial PRIMARY KEY,
    name   text NOT NULL UNIQUE,
    source_id int REFERENCES sources(id)
);
COMMENT ON TABLE rasm_authorities IS 'أئمة الرسم: الداني، أبو داود، ومن بعدهما';

CREATE TABLE rasm_phenomena (
    id     serial PRIMARY KEY,
    name   text NOT NULL UNIQUE
);
COMMENT ON TABLE rasm_phenomena IS 'ظواهر الرسم الست: الحذف، الزيادة، الهمز، البدل، الفصل والوصل، ما فيه قراءتان';

CREATE TABLE rasm_opinions (
    id            serial PRIMARY KEY,
    word_id       bigint NOT NULL REFERENCES words(id),
    authority_id  int NOT NULL REFERENCES rasm_authorities(id),
    phenomenon_id int REFERENCES rasm_phenomena(id),
    rasm          text NOT NULL,
    stance        text CHECK (stance IN ('athbat','hadhf','silent','takhyir')),
    notes         text,
    UNIQUE (word_id, authority_id, phenomenon_id)
);
COMMENT ON TABLE rasm_opinions IS 'ما نقله كل إمام في رسم الكلمة، ومنه يظهر اتفاق الشيخين واختلافهما';

-- ---------------------------------------------------------------------
-- 5. الضبط: أنظمته، وعلاماته، والكلمة مضبوطةً في كل طبعة
-- ---------------------------------------------------------------------

CREATE TABLE dabt_systems (
    id    serial PRIMARY KEY,
    name  text NOT NULL UNIQUE,
    notes text
);
COMMENT ON TABLE dabt_systems IS 'ضبط المشارقة (الخليل)، ضبط المغاربة (الداني وأبو داود)، ونحوها';

CREATE TABLE dabt_marks (
    id          serial PRIMARY KEY,
    system_id   int NOT NULL REFERENCES dabt_systems(id),
    name        text NOT NULL,
    category    text CHECK (category IN ('haraka','sukun','tanwin','shadda','madd','hamz','sila','imala','ishmam','ikhtilas','tashil','saktah','waqf','other')),
    glyph       text,
    unicode     text,
    description text,
    UNIQUE (system_id, name)
);
COMMENT ON TABLE dabt_marks IS 'علامات الضبط بأنواعها في كل نظام، مع رسمها ورمزها في يونيكود';

-- ---------------------------------------------------------------------
-- 6. العدّ: الأعداد، ورؤوس الآي في كل عدّ، ومواضع الخلاف
-- ---------------------------------------------------------------------

CREATE TABLE count_systems (
    id          serial PRIMARY KEY,
    name        text NOT NULL UNIQUE,
    provisional boolean NOT NULL DEFAULT false,
    notes       text
);
COMMENT ON COLUMN count_systems.provisional IS 'عدّ مأخوذ من طبعة لم يُتحقق بعد من نسبته إلى أحد الأعداد المعروفة';
COMMENT ON TABLE count_systems IS 'المدني الأول، المدني الأخير، المكي، الدمشقي، البصري، الكوفي، الحمصي (والدمشقي والحمصي هما العدّ الشامي)';

CREATE TABLE ayah_ends (
    count_system_id int NOT NULL REFERENCES count_systems(id),
    word_id         bigint NOT NULL REFERENCES words(id),
    surah_no        smallint NOT NULL REFERENCES surahs(no),
    ayah_no         smallint NOT NULL,
    PRIMARY KEY (count_system_id, word_id),
    UNIQUE (count_system_id, surah_no, ayah_no)
);
COMMENT ON TABLE ayah_ends IS 'آخر كلمة في كل آية بحسب كل عدّ. منه تُبنى الآيات وأرقامها لكل عدّ';

CREATE TABLE count_disputes (
    id        serial PRIMARY KEY,
    word_id   bigint NOT NULL REFERENCES words(id) UNIQUE,
    notes     text
);
COMMENT ON TABLE count_disputes IS 'مواضع الخلاف في العد: كلمة عدّها بعضهم رأس آية وتركها غيره';

CREATE TABLE count_dispute_positions (
    dispute_id      int NOT NULL REFERENCES count_disputes(id) ON DELETE CASCADE,
    count_system_id int NOT NULL REFERENCES count_systems(id),
    counted         boolean NOT NULL,
    PRIMARY KEY (dispute_id, count_system_id)
);

-- ---------------------------------------------------------------------
-- 7. التحزيب والتجزئة
-- ---------------------------------------------------------------------

CREATE TABLE division_schemes (
    id     serial PRIMARY KEY,
    name   text NOT NULL UNIQUE,
    notes  text
);
COMMENT ON TABLE division_schemes IS 'تقسيم المشارقة (أجزاء وأحزاب وأرباع)، تقسيم المغاربة (أحزاب وأثمان)، الأسباع والمنازل...';

CREATE TABLE divisions (
    id            serial PRIMARY KEY,
    scheme_id     int NOT NULL REFERENCES division_schemes(id),
    unit          text NOT NULL CHECK (unit IN ('juz','hizb','nisf','rub','thumn','manzil','sub','other')),
    number        int NOT NULL,
    start_word_id bigint NOT NULL REFERENCES words(id),
    label         text,
    UNIQUE (scheme_id, unit, number)
);
COMMENT ON TABLE divisions IS 'بداية كل جزء وحزب وربع وثمن بالكلمة، لكل نظام تقسيم';

-- ---------------------------------------------------------------------
-- 8. الطبعات
-- ---------------------------------------------------------------------

CREATE TABLE editions (
    id                 serial PRIMARY KEY,
    title              text NOT NULL,
    kind               text NOT NULL DEFAULT 'print' CHECK (kind IN ('print','digital')),
    publisher          text,
    place              text,
    year_hijri         int,
    year_gregorian     int,
    rawi_id            int REFERENCES readers(id),
    count_system_id    int REFERENCES count_systems(id),
    dabt_system_id     int REFERENCES dabt_systems(id),
    division_scheme_id int REFERENCES division_schemes(id),
    rasm_preference    text,
    pages              int,
    lines_per_page     smallint,
    script             text,
    version_note       text,
    source_id          int REFERENCES sources(id),
    notes              text
);
COMMENT ON TABLE editions IS 'طبعات المصحف المختلفة ومنهج كل طبعة في الرسم والضبط والعد والتحزيب';

CREATE TABLE edition_lines (
    edition_id  int NOT NULL REFERENCES editions(id),
    page        int NOT NULL,
    line        smallint NOT NULL,
    line_type   text NOT NULL CHECK (line_type IN ('surah_name','basmala','ayah')),
    is_centered boolean NOT NULL DEFAULT false,
    surah_no    smallint REFERENCES surahs(no),
    PRIMARY KEY (edition_id, page, line)
);
COMMENT ON TABLE edition_lines IS 'أسطر كل صفحة في الطبعة: سطر اسم سورة، أو بسملة، أو آيات، وهل هو في الوسط';

CREATE TABLE edition_layout (
    edition_id int NOT NULL REFERENCES editions(id),
    word_id    bigint NOT NULL REFERENCES words(id),
    page       int NOT NULL,
    line       smallint NOT NULL,
    glyph      text,
    PRIMARY KEY (edition_id, word_id)
);
COMMENT ON COLUMN edition_layout.glyph IS 'رمز الكلمة في خط صفحتها (خطوط QCF)، ليُعرض المصحف مطابقًا للمطبوع';
CREATE INDEX edition_layout_page ON edition_layout (edition_id, page, line);
COMMENT ON TABLE edition_layout IS 'موضع الكلمة في صفحة الطبعة وسطرها، لعرض المصحف مطابقًا للمطبوع';

CREATE TABLE word_text (
    word_id    bigint NOT NULL REFERENCES words(id),
    edition_id int NOT NULL REFERENCES editions(id),
    text       text NOT NULL,
    rasm       text NOT NULL,
    PRIMARY KEY (word_id, edition_id)
);
CREATE INDEX word_text_edition ON word_text (edition_id);
COMMENT ON TABLE word_text IS
  'الكلمة كما هي في طبعة معينة: text مرسومة مضبوطة، وrasm هيكلها بلا ضبط. '
  'غياب الصف يعني أن الكلمة ليست في تلك الطبعة (أي ليست في مصحف روايتها)';

CREATE TABLE word_dabt_marks (
    id         serial PRIMARY KEY,
    word_id    bigint NOT NULL REFERENCES words(id),
    edition_id int NOT NULL REFERENCES editions(id),
    mark_id    int NOT NULL REFERENCES dabt_marks(id),
    char_index smallint,
    notes      text
);
COMMENT ON TABLE word_dabt_marks IS 'العلامات الخاصة على الكلمة في طبعة (إمالة، إشمام، تسهيل...) لإظهارها وشرحها في المصحف التفاعلي';

-- ---------------------------------------------------------------------
-- 9. القراءات وأثر الرسم والعدّ فيها
-- ---------------------------------------------------------------------

CREATE TABLE qiraat_variants (
    id          serial PRIMARY KEY,
    word_id     bigint NOT NULL REFERENCES words(id),
    reading     text NOT NULL,
    kind        text CHECK (kind IN ('farsh','usul')),
    notes       text
);
COMMENT ON TABLE qiraat_variants IS 'أوجه القراءة في الكلمة (مالك/ملك...)';

CREATE TABLE qiraat_variant_readers (
    variant_id int NOT NULL REFERENCES qiraat_variants(id) ON DELETE CASCADE,
    reader_id  int NOT NULL REFERENCES readers(id),
    with_khulf boolean NOT NULL DEFAULT false,
    PRIMARY KEY (variant_id, reader_id)
);

CREATE TABLE rasm_effects (
    id                serial PRIMARY KEY,
    word_id           bigint NOT NULL REFERENCES words(id),
    effect            text NOT NULL CHECK (effect IN ('ihtimal','muwafaqat_mushaf','ziyada_naqs','other')),
    amsar_variant_id  int REFERENCES amsar_variants(id),
    rasm_opinion_id   int REFERENCES rasm_opinions(id),
    explanation       text NOT NULL
);
COMMENT ON TABLE rasm_effects IS
  'أثر الرسم في القراءة: احتمال الرسم للقراءتين، أو موافقة القارئ لمصحف مصره، أو زيادة حرف ونقصه';

CREATE TABLE rasm_effect_variants (
    effect_id  int NOT NULL REFERENCES rasm_effects(id) ON DELETE CASCADE,
    variant_id int NOT NULL REFERENCES qiraat_variants(id),
    PRIMARY KEY (effect_id, variant_id)
);

CREATE TABLE count_effects (
    id           serial PRIMARY KEY,
    dispute_id   int NOT NULL REFERENCES count_disputes(id),
    reader_id    int REFERENCES readers(id),
    explanation  text NOT NULL
);
COMMENT ON TABLE count_effects IS 'أثر العد في القراءة: إمالة رؤوس الآي، والوقف والابتداء، ونحوها';

-- ---------------------------------------------------------------------
-- 10. الشواهد: ربط بيت من منظومة أو نقل من كتاب بأي مسألة
-- ---------------------------------------------------------------------

CREATE TABLE shawahid (
    id             serial PRIMARY KEY,
    subject_type   text NOT NULL CHECK (subject_type IN
                    ('word','amsar_variant','rasm_opinion','dabt_mark','count_dispute','division','qiraat_variant','rasm_effect','count_effect','edition')),
    subject_id     bigint NOT NULL,
    poem_verse_id  int REFERENCES poem_verses(id),
    citation_id    int REFERENCES citations(id),
    CHECK (poem_verse_id IS NOT NULL OR citation_id IS NOT NULL)
);
CREATE INDEX shawahid_subject ON shawahid (subject_type, subject_id);
COMMENT ON TABLE shawahid IS 'الشاهد من المنظومات أو الكتب لكل مسألة من مسائل الرسم والضبط والعد والقراءات';

-- ---------------------------------------------------------------------
-- 11. واجهات جاهزة
-- ---------------------------------------------------------------------

-- كل كلمة برقم آيتها في كل عدّ (البسملة التي لا يعدها العدّ تُعطى NULL)
CREATE VIEW word_ayah AS
SELECT cs.id AS count_system_id, w.id AS word_id, w.surah_no, w.slot,
       CASE WHEN w.is_basmala AND NOT EXISTS (
                 SELECT 1 FROM ayah_ends ae JOIN words wb ON wb.id = ae.word_id
                  WHERE ae.count_system_id = cs.id AND wb.surah_no = w.surah_no AND wb.is_basmala)
            THEN NULL ELSE
       (SELECT ae.ayah_no FROM ayah_ends ae
         JOIN words w2 ON w2.id = ae.word_id
        WHERE ae.count_system_id = cs.id AND ae.surah_no = w.surah_no AND w2.slot >= w.slot
        ORDER BY w2.slot LIMIT 1) END AS ayah_no
FROM words w CROSS JOIN count_systems cs;

-- عدد آي كل سورة في كل عدّ
CREATE VIEW surah_ayah_counts AS
SELECT surah_no, count_system_id, max(ayah_no) AS ayahs
FROM ayah_ends GROUP BY surah_no, count_system_id;

COMMIT;
