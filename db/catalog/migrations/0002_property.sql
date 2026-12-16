-- 0002_property.sql — العقارُ ينتقل إلى مخططه
--
-- `0001_schema.sql` أنشأ المخطط فارغاً وقال إنّ «تذاكرَ الترحيل تملؤه». وهذه هي:
-- `property` يترك `public` إلى `catalog`، ويأخذ معه سياساتِه وفهارسَه ومفاتيحَه
-- (MELK-0001 — العقارُ كيانٌ مستقلٌّ عن الإعلان · MELK-0014 · MELK-0022).
--
-- **والنقلُ لا إعادةُ الإنشاء**: `set schema` ينقل الجدول بسياسات RLS التي وضعها
-- `db/migrations/0002_rls.sql` و`0003_schema_gaps.sql`. وجدولٌ يُعاد إنشاؤه يترك
-- سياساتِه خلفه — وهو أخطرُ ما في هجرةٍ كهذه: الجدولُ يعمل والحدُّ غائب.
--
-- وموضعُ هذه الهجرة في سلسلة `catalog` لا في سلسلة المنصة بقصد: `db/apply.sh`
-- يطبّق سلسلةَ المنصة أولاً — فتُنشأ `public.property` — ثم سلاسلَ الخدمات،
-- فينقلها هذا الملف. وقاعدةٌ تُبنى من الصفر تمرّ بالطريق نفسه.

begin;

-- ═════════════ ١ · النقل ═════════════
do $$
begin
  if exists (select 1 from pg_class c join pg_namespace n on n.oid = c.relnamespace
             where n.nspname = 'public' and c.relname = 'property') then
    execute 'alter table public.property set schema catalog';
  end if;
end $$;

-- ═════════════ ٢ · المركز، لا المدينة ═════════════
-- النطاقُ محافظةٌ واحدة (MELK-0013)، فوحدتُها الإدارية **المركز**. والعمودُ كان
-- `city` قبل أن يُحسم النطاق، والاسمُ الخاطئ يُقرأ قراراً: أولُ من يكتب «الزقازيق»
-- في حقلٍ اسمُه مدينة سيكتب بعده «حي الجامعة»، ويضيع المرشِّح الذي تقوم عليه
-- الفلترةُ كلُّها (تذكرة 01 · MELK-0011 §ت-11).
do $$
begin
  if exists (select 1 from information_schema.columns
             where table_schema = 'catalog' and table_name = 'property'
               and column_name = 'city') then
    execute 'alter table catalog.property rename column city to markaz';
    execute 'alter index catalog.property_city_idx rename to property_markaz_idx';
  end if;
end $$;

comment on column catalog.property.markaz is
  'مركزُ المحافظة — وحدةُ الفلترة الجغرافية الوحيدة في طبقة القراءة (MELK-0013).';

-- الخصائصُ الإلزامية الأربع تسكن `attributes`: الغرف · الحمامات · التشطيب · الطابق
-- (MELK-0016 §1 و§5 — على العقار لا على الإعلان، و`catalog` يملكها). ولا قيدَ على
-- مفردات التشطيب هنا: MELK-0016 §6 يصفها **مبدئية** تُعاد معايرتها على أول خمسين
-- إعلاناً حقيقياً، وقيدٌ يُكتب اليوم يصير هجرةً تُنقض غداً.
comment on column catalog.property.attributes is
  'خصائصُ الوحدة. الإلزاميةُ الأربع (rooms · bathrooms · finishing · floor) '
  'مفاتيحُ معلومة، والغائبُ منها يُقرأ «غير متوفر» ولا يُرتِّب (MELK-0016 §2 و§4).';

-- ═════════════ ٣ · المركزُ المُزاح ═════════════
-- **الإحداثيةُ الدقيقة لا تُحمَل في أي ردّ** (تذكرة 01). والمعروضُ دائرةٌ مركزُها
-- `approx_center`، **وليس نقطةَ المبنى**: دائرةٌ مركزُها المبنى تكشفه أيّاً كان
-- نصفُ قطرها، لأن المركز هو الجواب.
alter table catalog.property
  add column if not exists approx_center geography(point,4326);

comment on column catalog.property.approx_center is
  'مركزُ دائرةِ العرض، مُزاحٌ عن نقطة المبنى إزاحةً عشوائيةً تُحسب مرةً عند '
  'الكتابة. العشوائيةُ شرطٌ لا زينة: إزاحةٌ محسوبةٌ من المعرّف تُعكس بمعرفة '
  'الخوارزمية، فيعود الدبوسُ الدقيق لمن قرأ الكود.';

-- والإزاحةُ منتظمةٌ في قرص: اتجاهٌ عشوائي، ومسافةٌ بين ربع نصف القطر وكلِّه.
-- فالنقطةُ الحقيقية في مكانٍ ما داخل القرص، لا على محيطِ دائرةٍ ثابتةِ الشعاع —
-- وشعاعٌ ثابت يُضيّق البحثَ إلى خطٍّ بدل مساحة.
-- **ودوالُّ PostGIS مؤهَّلةٌ باسم مخططها.** الدالّةُ تُنفَّذ بـ`search_path`
-- المنادي، وهو `pg_catalog` وحده في كل خدمة (`_shared/settings_base.py`) —
-- فاسمٌ غيرُ مؤهَّل لا يُحلّ، ويسقط أولُ إدراجِ عقارٍ من خدمةٍ بخطأ «No function
-- matches». وهو عطبٌ لا يظهر في هجرةٍ تُطبَّق بدور `postgres`، لأن مسارَه أوسع.
create or replace function catalog.property_shift_center() returns trigger
language plpgsql as $$
declare
  r numeric := coalesce(new.approx_radius_m, 500);
begin
  if new.location is not null
     and (tg_op = 'INSERT'
          or new.location is distinct from old.location
          or new.approx_radius_m is distinct from old.approx_radius_m) then
    new.approx_center := public.st_project(
      new.location,
      (r * (0.25 + 0.75 * sqrt(random())))::double precision,
      (random() * 2 * pi())::double precision
    );
  end if;
  return new;
end $$;

drop trigger if exists property_shift_center on catalog.property;
create trigger property_shift_center
  before insert or update on catalog.property
  for each row execute function catalog.property_shift_center();

-- وللصفوف القائمة إن وُجدت — ولا يوجد اليوم، والسطرُ لقاعدةٍ لم تُبنَ من الصفر.
update catalog.property set location = location where approx_center is null;

-- ═════════════ ٤ · ظهورُ العقار: إسقاطٌ محليّ لا استعلامٌ عبر الحدّ ═════════════
-- سياسةُ `property_read` في `db/migrations/0002_rls.sql` كانت تقول: «مرئيٌّ إن
-- وُجد له إعلانٌ منشور» باستعلامٍ من `listing`. وكان ذلك صحيحاً وهما في `public`.
--
-- **وبالنقل صار كسراً صامتاً**: تعبيرُ السياسة يُنفَّذ بصلاحية الدور المستعلِم،
-- و`akar_catalog` لا `usage` له على `listings` ولا يجوز أن يكون — فكلُّ قراءةٍ
-- للعقار كانت سترجع «permission denied for table listing». لا صفوفاً ناقصةً
-- تمرّ بهدوء، بل خطأً صريحاً عند أول طلب.
--
-- والعلاجُ هو ما يوجبه MELK-0022 نفسه: **الإسقاط المحلي**. `catalog` يحتفظ
-- بعدّادٍ يملكه، و`listings` تُحدّثه عبر عقد الحدث (`ListingPublished`) كما ينصّ
-- القرار — لا بانضمامٍ وقت الطلب، ولا بدالّةٍ تعبر الحدّ بصلاحية مُعرِّفها.
alter table catalog.property
  add column if not exists public_listing_count smallint not null default 0
    check (public_listing_count >= 0);

comment on column catalog.property.public_listing_count is
  'عددُ إعلانات هذا العقار المنشورة الآن — إسقاطٌ محليّ تُحدّثه `listings` عبر '
  'عقد الحدث (MELK-0022). والقراءةُ العامة للعقار معلَّقةٌ عليه، فلا تعبر سياسةُ '
  'RLS حدَّ المخطط. ومسارُ الكتابة الذي يحرّكه في تذكرة النشر لا هنا.';

drop policy if exists property_read on catalog.property;
create policy property_read on catalog.property for select
  using (
    owner_id = app_current_user()
    or app_is_admin()
    or public_listing_count > 0
  );

-- ═════════════ ٥ · الصلاحيات ═════════════
-- `alter default privileges` في `0001` لا تمسّ جدولاً **مَنقولاً**: هي تعمل على ما
-- يُنشأ بعدها في المخطط، والمنقولُ يحمل صلاحياتِه القديمة معه. فالمنحُ صريحٌ هنا.
grant select, insert, update on catalog.property to akar_catalog;

-- و`akar_app` يترك ما لم يعد في مخططه. والمنحُ عاطلٌ أصلاً بلا `usage` على
-- `catalog`، لكنّ صلاحيةً عاطلةً تنتظر أولَ `grant usage` متعجّلة ليصير لها أثر.
revoke all on catalog.property from akar_app;

commit;
