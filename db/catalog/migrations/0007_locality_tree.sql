-- 0007_locality_tree.sql — شجرةُ المواضع: المحافظةُ والمركز، على مستوى مصر
--
-- تذكرة #136 · `.scratch/16-national-geography/` · قرارُ صاحب المنتج 16 ديسمبر 2026.
--
-- **والنطاقُ صار مصر كلَّها.** MELK-0013 كان يقول «الشرقية كاملةً من الإطلاق… ثم
-- التوسع تدريجياً حتى تغطية مصر» — فالغايةُ لم تتغيّر والجدولُ تغيّر. وما لا
-- يُنسخ منه: «سيولةُ السوق محليةٌ لا محافظية»، و«كلُّ توسعٍ يضاعف الإعلانات على
-- مراجِعٍ واحد، فالفحصُ الآليُّ شرطٌ للتوسع لا تحسينٌ له» (#139).
--
-- **ولمَ `catalog` لا مخططٌ عاشر:** الموضعُ صفةُ عقارٍ لا كيانٌ قائمٌ بذاته،
-- و`catalog` يملك العقار. ومخططٌ للجغرافيا يعني قراءةً عبر حدٍّ في كل استعلامِ
-- تصفُّح — وهو ما يمنعه MELK-0022.
--
-- ═══ والمصدرُ صفةُ كل صفٍّ، لا افتراضٌ عام ═══
--
-- قبل كتابة هذه الهجرة قُورنت ثلاثةُ مصادرٍ عامة بالستةَ عشرَ مركزاً التي شُحنت
-- في #121، فلم يتفق منها اثنان:
--
--   • `egypt-geo-navigator` (npm، مشتقٌّ من GeoNames): **12** مركزاً للشرقية،
--     وفيها «بهر البكر» — أثرُ نقحرةٍ آلية — و«أبو كبير» بمسافةٍ خلافاً للمشحون.
--   • المعرفة «قائمة مراكز مصر»: **13**، وتقول 185 مركزاً في 22 محافظة.
--   • ويكي OSM: **19**.
--   • والمشحونُ في #121: **16**.
--
-- وGeoNames كلُّه 173 مركزاً في الجمهورية، بينما المستوى الثاني في COD-AB — وهي
-- من CAPMAS — **365 وحدة**. فلا مصدرَ عامٍّ يصلح مرجعاً، وهذا ما يجعل CAPMAS
-- شرطاً لا تفضيلاً (#137).
--
-- فكلُّ صفٍّ يحمل `source` و`verified`. **وبغير ذلك يصير أولُ استيرادٍ تقريبيٍّ
-- حقيقةً بعد شهر**، ولا أحدَ يعرف أيُّ اسمٍ تُحقِّق منه وأيُّه خُمِّن.
--
-- **والبذرةُ معطوبةٌ في مواضعَ معروفة، مقيسةٍ بعد الزرع**: تسعةُ أسماءٍ مشبوهةٍ
-- منها «الأقصر جفرنرت» — وهي `Luxor Governorate` منقحرةً إلى العربية — و«بهر
-- البكر» و«ولكل» و«نجلدل» و«مسترد». وأربعةُ أسماءٍ بتكرارٍ إملائيّ: «المنتزة»
-- و«المنتزه»، و«كفر سعد» و«كفر سعد مركز». وفيها أقسامُ مدنٍ لا مراكز: «الخليفة»
-- و«المرج» و«دار السلام» و«باب شرقي».
--
-- **ولهذا `verified = false` على كل صفٍّ مزروع، وهو شرطٌ على الفهرسة لا وصفٌ
-- إداري** (#138): صفحةٌ على موضعٍ غيرِ مُتحقَّقٍ لا تُفهرَس **ولو امتلأت
-- بالإعلانات** — لأن اسمَها نفسَه قد يكون خطأً، فتُفهرَس باسمٍ لا وجودَ له.
--
-- **ومحافظةٌ إما منتقاةٌ أو مزروعة، لا مخلوطة.** ولو خُلطت لصار «أبوكبير»
-- و«أبو كبير» مركزين في جدولٍ واحد — وهو عطبُ #121 نفسُه مضروباً في 27.

begin;

-- ═══ وترتيبُها بعد `0005` لا قبله ═══
-- `0005_village_lexicon.sql` (#143) نزلت على `main` بينما كان هذا الفرع معلّقاً،
-- وكانت كلتاهما `0005` — وهو العطبُ الذي تصفه قاعدة `AGENTS.md` «جلساتٌ متوازية»:
-- ملفّان بنفس الرقم في سلسلةٍ واحدة لا يظهران في فرقٍ ولا في دمج، بل عند التطبيق.
--
-- فصارت هذه `0007`، **وتتولّى ترقيةَ `catalog.village` إلى الشجرة** في §٦: معجمُ
-- القرى بُني على `markaz (name)`، وذلك المفتاحُ يسقط هنا.
--
-- ورقمُها انتقل مرتين: من `0005` حين نزلت `0005_village_lexicon` (#143)، ثم من
-- `0006` حين فتحت جلسةٌ ثالثة `0006_tabi_free_text` (#148). **والتصادمُ يتكرر لأن
-- الحجزَ ليس آلياً**: `AGENTS.md` يقول أن يُحجز الرقمُ بتعليقٍ على التذكرة قبل
-- الكتابة، وهو ما يفلت حين تكتب جلسةٌ بلا تعليق.

-- ═════════════ ١ · المحافظة ═════════════
-- والاسمُ مفتاحٌ لا رقمٌ تسلسلي: `property.governorate` نصٌّ أصلاً، والمسارُ في
-- الويب `/<المحافظة>/<المركز>` — فمفتاحٌ صناعيٌّ يعني انضماماً في كل صفحة.
create table if not exists catalog.governorate (
  name       text    primary key,
  name_en    text,
  -- رمزُ CAPMAS (P-code). فارغٌ حتى يأتي الاستيراد (#137)، وهو ما تُصالَح عليه
  -- الإصدارات: الاسمُ يتغيّر إملاؤه، والرمزُ لا.
  pcode      text    unique,
  source     text    not null,
  verified   boolean not null default false,
  sort_order smallint not null,
  centroid   geography(Point, 4326),
  boundary   geography(MultiPolygon, 4326)
);

comment on table catalog.governorate is
  'محافظاتُ مصر السبعُ والعشرون. تُعدَّل بهجرةٍ لا بكتابةٍ من خدمة (MELK-0030). ACCESS: reference data.';
comment on column catalog.governorate.source is
  'مصدرُ هذا الصفّ: capmas | geonames | curated. صفةُ الصفّ لا افتراضٌ عام.';
comment on column catalog.governorate.verified is
  'أُقرّ مقابل مرجعٍ رسمي. لا يصير true إلا باستيراد CAPMAS (#137).';

-- ═════════════ ٢ · والمركزُ تحت محافظته ═════════════
-- **والفرادةُ داخل المحافظة لا في الجمهورية**: أسماءُ المراكز تتكرر بين
-- المحافظات، فمفتاحٌ على الاسم وحده — كما كان في `0004` — يُسقط مركزاً حقيقياً
-- بصمتٍ عند أولِ استيرادٍ وطني.
alter table catalog.markaz
  add column if not exists governorate text,
  add column if not exists name_en     text,
  add column if not exists pcode       text,
  add column if not exists source      text,
  add column if not exists verified    boolean not null default false,
  add column if not exists centroid    geography(Point, 4326),
  add column if not exists boundary    geography(MultiPolygon, 4326);

-- والمزروعُ في `0004` كان الشرقيةَ منتقاةً بيد، فيُنسب إليها وإلى مصدره.
update catalog.markaz
   set governorate = coalesce(governorate, 'الشرقية'),
       source      = coalesce(source, 'curated')
 where governorate is null or source is null;

-- ومفتاحُ `0004` الأجنبيُّ على الاسم وحده يسقط أولاً: المفتاحُ الأساسيُّ الذي
-- يشير إليه يُبدَّل أدناه، ولا يُسقَط مفتاحٌ أساسيٌّ وله تابع.
alter table catalog.property drop constraint if exists property_markaz_fk;

-- والمحافظةُ تسبق مراكزَها، فتُزرع قبل المفتاح الأجنبي.
insert into catalog.governorate (name, name_en, sort_order, source) values
  ('الدقهلية', 'Dakahlia', 1, 'geonames'),
  ('البحر الأحمر', 'Red Sea', 2, 'geonames'),
  ('البحيرة', 'Beheira', 3, 'geonames'),
  ('الفيوم', 'Faiyum', 4, 'geonames'),
  ('الغربية', 'Gharbia', 5, 'geonames'),
  ('الإسكندرية', 'Alexandria', 6, 'geonames'),
  ('الإسماعيلية', 'Ismailia', 7, 'geonames'),
  ('الجيزة', 'Giza', 8, 'geonames'),
  ('المنوفية', 'Monufia', 9, 'geonames'),
  ('المنيا', 'Minya', 10, 'geonames'),
  ('القاهرة', 'Cairo', 11, 'geonames'),
  ('القليوبية', 'Qalyubia', 12, 'geonames'),
  ('الوادي الجديد', 'New Valley', 13, 'geonames'),
  ('الشرقية', 'Sharqia', 14, 'geonames'),
  ('السويس', 'Suez', 15, 'geonames'),
  ('أسوان', 'Aswan', 16, 'geonames'),
  ('أسيوط', 'Asyut', 17, 'geonames'),
  ('بني سويف', 'Beni Suef', 18, 'geonames'),
  ('بورسعيد', 'Port Said', 19, 'geonames'),
  ('دمياط', 'Damietta', 20, 'geonames'),
  ('كفر الشيخ', 'Kafr El-Sheikh', 21, 'geonames'),
  ('مطروح', 'Matrouh', 22, 'geonames'),
  ('قنا', 'Qena', 23, 'geonames'),
  ('سوهاج', 'Sohag', 24, 'geonames'),
  ('جنوب سيناء', 'South Sinai', 25, 'geonames'),
  ('شمال سيناء', 'North Sinai', 26, 'geonames'),
  ('الأقصر', 'Luxor', 27, 'geonames')
on conflict (name) do nothing;

alter table catalog.markaz
  alter column governorate set not null,
  alter column source      set not null;

do $$
begin
  if not exists (select 1 from pg_constraint where conname = 'markaz_governorate_fk') then
    alter table catalog.markaz
      add constraint markaz_governorate_fk foreign key (governorate)
      references catalog.governorate (name) on update cascade;
  end if;
  if not exists (select 1 from pg_constraint where conname = 'markaz_name_in_governorate') then
    alter table catalog.markaz
      add constraint markaz_name_in_governorate unique (governorate, name);
  end if;
end $$;

-- **والمفتاحُ الأساسيُّ ينتقل إلى الزوج، ولا يكفي `unique` بجانبه.** أولُ صياغةٍ
-- لهذه الهجرة أبقت `primary key (name)` من `0004` وأضافت `unique (governorate,
-- name)` فوقه — فبقي الاسمُ فريداً في **الجمهورية**، وهو عينُ ما تنفيه التذكرة.
-- والطقمُ لم يكشفه لأن حالتَه كانت `check(..., True)`: تمرّ بالبناء ولا تخالف
-- الكودَ أبداً.
--
-- **وهذا يمنع استيراد CAPMAS أصلاً، لا يُجمِّله**: المستوى الثاني فيها 365 وحدة
-- تشمل أقسامَ المدن — و«قسم أول» و«قسم ثان» و«المنتزه» تتكرر في مدنٍ كثيرة.
-- فمفتاحٌ على الاسم وحده يرفض الاستيرادَ بـ23505، أو — لو كان الإدراجُ
-- `on conflict do nothing` — **يبتلع الصفوفَ المكرَّرة بصمت** فتضيع مراكزُ
-- حقيقية بلا أثر.
-- **وتوابعُ المفتاح تسقط قبله، لا بـ`cascade`.** `catalog.village` (#143) يشير إلى
-- `markaz (name)`، و`drop constraint` على مفتاحٍ له تابعٌ يسقط بـ2BP01. و`cascade`
-- كان يُسقط المفتاحَ التابعَ **بصمت** فيبقى الجدولُ بلا قيدٍ أصلاً — وذلك أسوأُ من
-- الخطأ: قيدٌ يُظنّ قائماً وليس بقائم.
do $$
begin
  if exists (select 1 from pg_constraint where conname = 'property_village_fk') then
    alter table catalog.property drop constraint property_village_fk;
  end if;

  if exists (select 1 from pg_constraint
             where conrelid = 'catalog.village'::regclass and contype = 'f'
               and pg_get_constraintdef(oid) like '%catalog.markaz(name)%') then
    execute (select 'alter table catalog.village drop constraint ' || quote_ident(conname)
             from pg_constraint
             where conrelid = 'catalog.village'::regclass and contype = 'f'
               and pg_get_constraintdef(oid) like '%catalog.markaz(name)%' limit 1);
  end if;
end $$;

do $$
begin
  if exists (select 1 from pg_constraint
             where conname = 'markaz_pkey'
               and conrelid = 'catalog.markaz'::regclass
               and pg_get_constraintdef(oid) = 'PRIMARY KEY (name)') then
    -- والمفتاحُ الأجنبيُّ من `property` كان قد سقط أعلاه، فلا تابعَ يمنع الإسقاط.
    alter table catalog.markaz drop constraint markaz_pkey;
    alter table catalog.markaz add primary key (governorate, name);
  end if;
end $$;

-- ═════════════ ٣ · وبذرةُ المراكز: ما ليس منتقىً ═════════════
-- و`where not exists` على **المحافظة** لا على المركز: محافظةٌ فيها صفٌّ منتقىً
-- لا تُزرع أصلاً، فلا يلتقي إملاءان لمركزٍ واحد في جدولٍ واحد.
insert into catalog.markaz (governorate, name, name_en, sort_order, source, centroid)
select v.gov, v.ar, nullif(v.en, ''), (row_number() over (partition by v.gov order by v.ar))::smallint,
       'geonames',
       case when v.lat is not null then st_setsrid(st_makepoint(v.lng, v.lat), 4326)::geography end
  from (values
  ('الدقهلية', 'أجا', 'Aja', 30.89978, 31.31929),
  ('الدقهلية', 'المنصورة', 'Al Mansurah', 31.04167, 31.47856),
  ('الدقهلية', 'المنزلة', 'Al Manzilah', 31.16877, 31.94322),
  ('الدقهلية', 'السنبلاوين', 'As Sinbilawayn', 30.88333, 31.53333),
  ('الدقهلية', 'بهر البكر', 'Bahr El Bakr', 31.03997, 31.39728),
  ('الدقهلية', 'بلقاس', 'Bilqas', 31.34069, 31.38649),
  ('الدقهلية', 'دكرنس', 'Dikirnis', 31.08407, 31.68743),
  ('الدقهلية', 'منية النصر', 'Minyat An Nasr', 31.17081, 31.72553),
  ('الدقهلية', 'ميت غمر', 'Mit Ghamr', 30.71247, 31.32334),
  ('الدقهلية', 'ميت يزد', 'Mit Yazid', 30.9201, 31.30974),
  ('الدقهلية', 'شربين', 'Shirbin', 31.3, 31.58333),
  ('الدقهلية', 'طلخا', 'Talkha', 31.08509, 31.352),
  ('البحر الأحمر', 'البحر الأحمر', 'Red Sea', null, null),
  ('البحيرة', 'أبو المطامير', 'Abu Al Matamir', 30.78102, 30.11441),
  ('البحيرة', 'أبو حمص', 'Abu Humus', 31.11099, 30.32886),
  ('البحيرة', 'الدلنجات', 'Ad Dilinjat', 30.83123, 30.50237),
  ('البحيرة', 'المحمودية', 'Al Mahmudiyah', 31.17876, 30.50867),
  ('البحيرة', 'الرحمانية', 'Ar Rahmaniyah', 31.09676, 30.60554),
  ('البحيرة', 'دمنهور', 'Damanhur', 31.00131, 30.45678),
  ('البحيرة', 'حوش عيسى', 'Hawsh Isa', 30.87303, 30.32419),
  ('البحيرة', 'إدكو', 'Idku', 31.30661, 30.29742),
  ('البحيرة', 'إيتاي البارود', 'Itay Al Barud', 30.86667, 30.66667),
  ('البحيرة', 'كفر الدوار', 'Kafr Ad Dawar', 31.11593, 30.08917),
  ('البحيرة', 'كوم حمادة', 'Kawm Hamadah', 30.73333, 30.66667),
  ('البحيرة', 'رشيد', 'Rashid', 31.34674, 30.4225),
  ('البحيرة', 'شبرا خيت', 'Shubra Khit', 31.03333, 30.66667),
  ('الفيوم', 'الفيوم', 'Al Fayyum', 29.29437, 30.90121),
  ('الفيوم', 'إبشواي', 'Ibshaway', 29.35095, 30.62282),
  ('الفيوم', 'إطسا', 'Itsa', 29.18233, 30.72844),
  ('الفيوم', 'سنورس', 'Sinuris', 29.46667, 30.88333),
  ('الفيوم', 'طامية', 'Tamiyah', 29.46283, 30.97035),
  ('الغربية', 'المحلة الكبرى', 'Al Mahalah Al Kubra', 31.02071, 31.1338),
  ('الغربية', 'السنطة', 'As Santah', 30.76525, 31.11383),
  ('الغربية', 'بسيون', 'Basyun', 30.95436, 30.83018),
  ('الغربية', 'كفر الزيات', 'Kafr Az Zayyat', 30.83333, 30.83333),
  ('الغربية', 'قطور', 'Qutur', 30.96661, 30.97298),
  ('الغربية', 'سمنود', 'Samanud', 30.96136, 31.23638),
  ('الغربية', 'سمنود', 'Samanud', 30.91108, 31.21005),
  ('الغربية', 'طنطا', 'Tanta', 30.81099, 30.98086),
  ('الغربية', 'زفتى', 'Zifta', 30.7265, 31.2184),
  ('الإسكندرية', 'العجمي', 'Al Ajami', 31.12269, 29.78381),
  ('الإسكندرية', 'الميناء', 'Al Mina', 31.19728, 29.87879),
  ('الإسكندرية', 'المنتزه', 'Al Muntazah', 31.24801, 29.98422),
  ('الإسكندرية', 'المنتزة', 'Al Muntazah', 31.24947, 30.0325),
  ('الإسكندرية', 'باب شرقي', 'Bab Sharqi', 31.20123, 29.91916),
  ('الإسكندرية', 'برج العرب', 'Borg El Arab', 30.84889, 29.61167),
  ('الإسكندرية', 'كرموس', 'Karmus', 31.18664, 29.9036),
  ('الإسكندرية', 'مريوط', 'Maryut', 30.88333, 29.75),
  ('الإسماعيلية', 'الإسماعيلية', 'Al Ismailiyah', 30.53666, 32.20571),
  ('الإسماعيلية', 'القنطرة غرب', 'Al Qantarah Gharb', 30.76042, 32.25312),
  ('الإسماعيلية', 'القنطرة شرق', 'Al Qantarah Sharq', 30.5448, 32.34419),
  ('الإسماعيلية', 'فايد', 'Fayid', 30.34697, 32.29648),
  ('الجيزة', 'العياط', 'Al Ayyat', 29.55731, 31.24369),
  ('الجيزة', 'البدرشين', 'Al Badrashayn', 29.8214, 31.25789),
  ('الجيزة', 'الجيزة', 'Al Jizah', 29.93912, 31.21141),
  ('الجيزة', 'الواحات البحرية', 'Al Wahat Al Bahriyah', 28.40618, 28.80703),
  ('الجيزة', 'أوسيم', 'Awsim', 30.12723, 31.14303),
  ('الجيزة', 'إمبابة', 'Imbabah', 30.18014, 31.02557),
  ('الجيزة', 'ولكل', 'Walikale', -1.41667, 28.03333),
  ('المنوفية', 'الباجور', 'Al Bajur', 30.42254, 31.05698),
  ('المنوفية', 'الشهداء', 'Ash Shuhada', 30.59737, 30.87124),
  ('المنوفية', 'أشمون', 'Ashmun', 30.303, 30.98423),
  ('المنوفية', 'بركة السبع', 'Birkat As Sab', 30.64859, 31.08527),
  ('المنوفية', 'منوف', 'Minuf', 30.45, 30.91667),
  ('المنوفية', 'قويسنا', 'Quwaysina', 30.56493, 31.16015),
  ('المنوفية', 'شبين الكوم', 'Shibin Al Kawm', 30.56667, 30.96667),
  ('المنوفية', 'تلا', 'Tala', 30.7, 30.91667),
  ('المنيا', 'العدوة', 'Al Idwah', 28.68896, 30.74143),
  ('المنيا', 'المنيا', 'Al Minya', 28.08581, 30.70452),
  ('المنيا', 'بني مزار', 'Bani Mazar', 28.50789, 30.75736),
  ('المنيا', 'دير مواس', 'Dayr Mawas', 27.62645, 30.79317),
  ('المنيا', 'مغاغة', 'Maghaghah', 28.66667, 30.8),
  ('المنيا', 'ملوي', 'Malawi', 27.76209, 30.80105),
  ('المنيا', 'مطاي', 'Matay', 28.40457, 30.71746),
  ('المنيا', 'قرقاص', 'Qurqas', 27.92177, 30.77655),
  ('المنيا', 'سمالوط', 'Samalut', 28.28333, 30.66667),
  ('القاهرة', 'الخانكة', 'Al Khankah', 30.23139, 31.42271),
  ('القاهرة', 'المرج', 'Al Marj', 30.14572, 31.34193),
  ('القاهرة', 'الخليفة', 'Al-Khalifa', 30.03038, 31.25572),
  ('القاهرة', 'الصف', 'As Saf', 29.6184, 31.30946),
  ('القاهرة', 'مستفا السروي', 'Mostafa El Serwy', 30.15526, 31.33444),
  ('القليوبية', 'بنها', 'Banha', 30.46293, 31.21588),
  ('القليوبية', 'كفر شكر', 'Kafr Shukr', 30.57492, 31.29054),
  ('القليوبية', 'مسترد', 'Mostorod', 30.14268, 31.29807),
  ('القليوبية', 'نجلدل', 'Nijldal', 30.39894, 31.13251),
  ('القليوبية', 'قليوب', 'Qalyub', 30.20709, 31.24077),
  ('القليوبية', 'شبين القناطر', 'Shibin Al Qanatir', 30.3, 31.33333),
  ('القليوبية', 'طوخ', 'Tukh', 30.33333, 31.16667),
  ('الوادي الجديد', 'الداخلة', 'Al Wahat Ad Dakhilah', 24.12496, 27.48838),
  ('الوادي الجديد', 'الخارجة', 'Al Wahat Al Kharijah', 24.62157, 31.45494),
  ('الوادي الجديد', 'برس شرتة', 'Baris Shurtah', 22.79038, 29.6342),
  ('الوادي الجديد', 'شرتة الفرفرة', 'Shurtah Al-Farafirah', 27.25855, 27.18974),
  ('الشرقية', 'أبو حماد', 'Abu Hamad', 30.5265, 31.68559),
  ('الشرقية', 'أبو كبير', 'Abu Kabir', 30.72981, 31.69774),
  ('الشرقية', 'الحسينية', 'Al Husayniyah', 30.8439, 32.02425),
  ('الشرقية', 'التل الكبير', 'At Tal Al Kabir', 30.54364, 31.90314),
  ('الشرقية', 'الزقازيق', 'Az Zaqaziq', 30.5856, 31.49895),
  ('الشرقية', 'بهر البكر', 'Bahr El Bakar', 30.92237, 32.13487),
  ('الشرقية', 'بلبيس', 'Bilbays', 30.41525, 31.53786),
  ('الشرقية', 'ديرب نجم', 'Diyarb Najm', 30.75789, 31.46036),
  ('الشرقية', 'فاقوس', 'Faqus', 30.75, 31.91667),
  ('الشرقية', 'ههيا', 'Hihya', 30.65799, 31.60021),
  ('الشرقية', 'كفر صقر', 'Kafr Saqr', 30.95, 31.75),
  ('الشرقية', 'منيا القمح', 'Minya Al Qamh', 30.50815, 31.36993),
  ('السويس', 'السويس', 'Suez', null, null),
  ('أسوان', 'أسوان', 'Aswan', 24.05599, 32.88491),
  ('أسوان', 'إدفو', 'Idfu', 25.00736, 32.84827),
  ('أسوان', 'كوم أمبو', 'Kawm Umbu', 24.46667, 32.95),
  ('أسوان', 'عنيبة', 'Unaybah', 22.78333, 32.58333),
  ('أسيوط', 'أبنوب', 'Abnub', 27.28333, 31.13333),
  ('أسيوط', 'أبو تيج', 'Abu Tij', 27.0255, 31.2795),
  ('أسيوط', 'البداري', 'Al Badari', 26.93623, 31.45189),
  ('أسيوط', 'الفتح', 'Al Fath', 27.1968, 31.20437),
  ('أسيوط', 'الغنايم', 'Al Ghanayim', 26.90331, 31.31788),
  ('أسيوط', 'القوصية', 'Al Qusiyah', 27.38969, 30.81525),
  ('أسيوط', 'الساحل', 'As Sahil', 27.06924, 31.33517),
  ('أسيوط', 'أسيوط', 'Asyut', 27.16166, 31.13141),
  ('أسيوط', 'ديروط', 'Dayrut', 27.52813, 30.7837),
  ('أسيوط', 'منفلوط', 'Manfalut', 27.33333, 30.83333),
  ('أسيوط', 'صدفا', 'Sidfa', 26.96667, 31.38333),
  ('بني سويف', 'الفشن', 'Al Fashn', 28.79737, 30.85068),
  ('بني سويف', 'الواسطى', 'Al Wasita', 29.30962, 31.17455),
  ('بني سويف', 'بني سويف', 'Bani Suwayf', 29.09122, 31.07098),
  ('بني سويف', 'ببا', 'Biba', 28.94863, 30.9724),
  ('بني سويف', 'بوش', 'Bush', 29.15, 31.11667),
  ('بني سويف', 'إهناسيا المدينة', 'Ihnasiya Al Madinah', 29.09069, 30.94091),
  ('بني سويف', 'ناصر', 'Nasir', 29.17198, 31.10058),
  ('بني سويف', 'سمسطا الوقف', 'Sumusta Al Waqf', 28.95452, 30.84821),
  ('بورسعيد', 'بورسعيد', 'Port Said', null, null),
  ('دمياط', 'الزرقا', 'Az Zarqa', 31.23227, 31.6789),
  ('دمياط', 'فارسكور', 'Fariskur', 31.31835, 31.74842),
  ('دمياط', 'كفر سعد', 'Kafr Sad', 31.34737, 31.60173),
  ('دمياط', 'كفر سعد مركز', 'Kafr Sad Markaz', 31.33333, 31.65),
  ('دمياط', 'دمياط', 'Markazdumyat', 31.42617, 31.78416),
  ('كفر الشيخ', 'البرلس', 'Al Burulus', 31.59913, 31.09169),
  ('كفر الشيخ', 'الحامول', 'Al Hamul', 31.37142, 31.11126),
  ('كفر الشيخ', 'الرياض', 'Ar Riyad', 31.31481, 30.92809),
  ('كفر الشيخ', 'بيلا', 'Biyala', 31.32452, 31.24037),
  ('كفر الشيخ', 'دسوق', 'Disuq', 31.1459, 30.71609),
  ('كفر الشيخ', 'فوة', 'Fuwah', 31.22529, 30.58234),
  ('كفر الشيخ', 'كفر الشيخ', 'Kafr Ash Shaykh', 31.13696, 30.96719),
  ('كفر الشيخ', 'كفر الشيخ', 'Kafr El Sheikh', 31.11188, 30.93612),
  ('كفر الشيخ', 'مطوبس', 'Mutubas', 31.36516, 30.50891),
  ('كفر الشيخ', 'قلين', 'Qalin', 31.0796, 30.83491),
  ('كفر الشيخ', 'سيدي سالم', 'Sidi Salim', 31.30489, 30.76898),
  ('مطروح', 'مطروح', 'Matruh', 30.15693, 27.07908),
  ('مطروح', 'سيوة', 'Siwah', 29.2, 25.51667),
  ('قنا', 'أبو تشت', 'Abu Tisht', 26.1193, 32.0858),
  ('قنا', 'أرمنت', 'Armant', 25.62981, 32.49916),
  ('قنا', 'دشنا', 'Dishna', 26.1428, 32.45952),
  ('قنا', 'إسنا', 'Isna', 25.34153, 32.53948),
  ('قنا', 'الأقصر جفرنرت', 'Luxor Governorate', 25.69135, 32.65549),
  ('قنا', 'نجع حمادي', 'Naj Hamadi', 26.04989, 32.28139),
  ('قنا', 'قنا', 'Qina', 26.12823, 32.7153),
  ('قنا', 'قوص', 'Qus', 25.86667, 32.78333),
  ('سوهاج', 'أخميم', 'Akhmim', 26.57211, 31.78508),
  ('سوهاج', 'البلينا', 'Al Balyana', 26.2286, 31.9562),
  ('سوهاج', 'المراغة', 'Al Maraghah', 26.65479, 31.57844),
  ('سوهاج', 'المنشأة', 'Al Munshaah', 26.42723, 31.77056),
  ('سوهاج', 'أولاد طوق شرق', 'Awlad Tawq Sharq', 26.28333, 32.05),
  ('سوهاج', 'دار السلام', 'Dar As Salam', 26.31275, 31.97864),
  ('سوهاج', 'جرجا', 'Jirja', 26.30683, 31.84574),
  ('سوهاج', 'جهينة الغربية', 'Juhaynah Al Gharbiyah', 26.67817, 31.47071),
  ('سوهاج', 'ساقلتة', 'Saqultah', 26.65, 31.65),
  ('سوهاج', 'سوهاج', 'Suhaj', 26.53948, 31.67524),
  ('سوهاج', 'طهطا', 'Tahta', 26.75, 31.46667),
  ('سوهاج', 'طما', 'Tuma', 26.83333, 31.41667),
  ('جنوب سيناء', 'أطفيح', 'Atfih', 29.36025, 31.25478),
  ('شمال سيناء', 'العريش', 'Al Arish', 31.01963, 33.76607),
  ('شمال سيناء', 'الشيخ زويد', 'Ash Shaykh Zuwayd', 31.077, 34.06778),
  ('شمال سيناء', 'بئر العبد', 'Bir Al Abd', 30.93304, 33.09015),
  ('شمال سيناء', 'رفح', 'Rafah', 31.11538, 34.23865),
  ('الأقصر', 'الأقصر', 'Al Uqsur', 25.62986, 32.59017)
  ) as v(gov, ar, en, lat, lng)
 where not exists (select 1 from catalog.markaz m where m.governorate = v.gov)
   and exists (select 1 from catalog.governorate g where g.name = v.gov)
on conflict (governorate, name) do nothing;

-- ═════════════ ٤ · والعقارُ مقيَّدٌ بالزوج معاً ═════════════
-- **وهذا ما يضيفه القيدُ المركّب على قيدين منفصلين**: «الزقازيق» مركزٌ حقيقي،
-- و«الدقهلية» محافظةٌ حقيقية — والزوجُ كذب. وقيدان منفصلان يقبلانه.
do $$
begin
  if not exists (select 1 from pg_constraint where conname = 'property_locality_fk') then
    alter table catalog.property
      add constraint property_locality_fk foreign key (governorate, markaz)
      references catalog.markaz (governorate, name) on update cascade;
  end if;
end $$;

comment on column catalog.property.markaz is
  'مركزُ المحافظة. مقيَّدٌ مع governorate بالزوج معاً إلى catalog.markaz (#136).';

-- ═════════════ ٦ · وترقيةُ معجم القرى إلى الشجرة ═════════════
-- `0005` بنى `village (markaz, name)` ومفتاحاً أجنبياً إلى `markaz (name)`،
-- وحجّتُه صحيحةٌ ومكتوبة: «في الشرقية ثلاثةُ أسماءٍ مكرَّرة بين مراكز مختلفة —
-- الرياض · الحماديين · الروضة — فمفتاحٌ على الاسم وحده يخلط قريةَ مركزٍ بقريةِ
-- آخر».
--
-- **والعلّةُ نفسُها تصعد طبقةً**: المراكزُ تتكرر بين المحافظات كما تتكرر القرى بين
-- المراكز. فالمفتاحُ الأساسيُّ على `markaz` انتقل أعلاه إلى `(governorate, name)`،
-- ومفتاحُ `village` إليه **لم يعد يصمد** — لا تجميلاً بل لأن المرجوعَ إليه تغيّر.
--
-- والقرى كلُّها اليوم في الشرقية، فالعمودُ يُملأ بها ثم يصير `not null`.
alter table catalog.village
  add column if not exists governorate text;

update catalog.village set governorate = 'الشرقية' where governorate is null;

alter table catalog.village alter column governorate set not null;

do $$
begin
  if exists (select 1 from pg_constraint
             where conname = 'village_pkey'
               and conrelid = 'catalog.village'::regclass
               and pg_get_constraintdef(oid) = 'PRIMARY KEY (markaz, name)') then
    alter table catalog.village drop constraint village_pkey;
    alter table catalog.village add primary key (governorate, markaz, name);
  end if;

  if not exists (select 1 from pg_constraint where conname = 'village_markaz_fk') then
    alter table catalog.village
      add constraint village_markaz_fk foreign key (governorate, markaz)
      references catalog.markaz (governorate, name) on update cascade;
  end if;

  if not exists (select 1 from pg_constraint where conname = 'property_village_fk') then
    alter table catalog.property
      add constraint property_village_fk
      foreign key (governorate, markaz, village)
      references catalog.village (governorate, markaz, name) on update cascade;
  end if;
end $$;

drop index if exists catalog.village_markaz_idx;
create index if not exists village_markaz_idx on catalog.village (governorate, markaz);

comment on column catalog.property.village is
  'قريةُ العقار داخل مركزه — اختيارية، ومقيَّدةٌ بـ(governorate, markaz, village). عنوانٌ وفلترةٌ لا وحدةُ قياس (MELK-0033).';

-- ═════════════ ٥ · الحدُّ والصلاحيات ═════════════
alter table catalog.governorate enable row level security;
alter table catalog.governorate force row level security;
drop policy if exists governorate_read on catalog.governorate;
create policy governorate_read on catalog.governorate for select using (true);

grant select on catalog.governorate to akar_catalog;
revoke insert, update, delete on catalog.governorate from akar_catalog;

commit;
