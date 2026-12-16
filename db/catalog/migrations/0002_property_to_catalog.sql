-- 0002_property_to_catalog.sql — العقار ينتقل إلى مخطط `catalog`
-- المرجع: `.scratch/07-schema-per-service/issues/03-migrate-catalog-schema.md` ·
-- `SYSTEM.md` §3 (`catalog` يملك المكان) · MELK-0022.
--
-- والفهرسُ المكاني والمفاتيحُ الواردة تتبع الجدولَ بنفسها: `set schema` ينقل
-- الفهارسَ والقيودَ والسياسات معه، ولا يُعاد بناءُ شيءٍ — وهو ما يحرسه
-- `services/tests/test_catalog_property.py` بخطة تنفيذٍ حقيقية لا بوجود الفهرس.

begin;

alter table public.property set schema catalog;

-- الجدولُ ينتقل بصلاحياته كما هي: ما كان ممنوحاً لـ `akar_app` يبقى له —
-- وهو مقصود، فمسارُ المونوليث يعمل حتى تأخذ الخدمةُ مكانه، والفاحصُ يستثني
-- الدورَ الموروث على جدولٍ مُرحَّل صراحةً (`0006` الفرع (ك)).
--
-- **وما لا ينتقل: صلاحيةُ دور الخدمة.** الصلاحيةُ الافتراضية في `0001` تمسّ
-- ما يُنشأ بعدها لا جدولاً قائماً انتقل، فبغير هذا السطر يصير العقارُ في
-- مخطط `catalog` و`akar_catalog` لا يقرؤه — مخططٌ لخدمةٍ لا تراه.
grant select, insert, update on catalog.property to akar_catalog;

-- ═════════ بوابةُ «عليه إعلانٌ منشور» ═════════
-- سياسةُ `property_read` كانت تحمل استعلاماً فرعياً على `public.listing`.
-- وتعبيرُ السياسة يُقيَّم **بصلاحية الدور المستعلِم**، و`akar_catalog` لا يملك
-- `select` هناك — وهو مقصودٌ بـMELK-0022. فبعد النقل صار العقارُ في مخطط
-- خدمته، **وخدمتُه محجوبةٌ عنه بسياسته هو**: كلُّ قراءةٍ تُجيب 42501، لا صفراً
-- من الصفوف. والفرقُ أنّ الحجبَ هنا عطبٌ لا سياسة.
--
-- فالعبورُ يصير مُقنَّناً: دالةٌ واحدةٌ محدودةُ الجواب (`boolean`)، تملكها دورُ
-- الهجرات وتعمل بهويته، و`execute` عليها لدورين مسمَّيَين لا لـ PUBLIC — نفسُ
-- نمط بوابة مستندات `verification` في `0005`. ولا انضمامَ مباشر عبر الحدّ،
-- ولا `usage` على مخطط الآخر.
--
-- **وهي موضعٌ مؤقّتٌ بحدٍّ مكتوب**: حين يصل `ListingPublished` (#38) تصير
-- الحقيقةُ عموداً في `catalog` ويصير جسمُ الدالة استعلاماً محلياً — فلا يتغيّر
-- شيءٌ في الخدمة ولا في السياسة.
create or replace function catalog.property_has_published_listing(p_property_id uuid)
  returns boolean
language sql stable security definer set search_path = public, pg_temp as $$
  select exists (
    select 1 from public.listing l
    where l.property_id = p_property_id
      and l.status = 'published'
  )
$$;

-- الصلاحيةُ الافتراضية المربوطة بمخطط تُدمَج في افتراض Postgres ولا تحلّ محلّه،
-- فيبقى `=X` لـ PUBLIC على دالةٍ جديدة هنا ما لم يُسحب صراحةً. و`0007` يسحب عن
-- دوالّ `public` وحدها، فالسحبُ موضعُه هنا (`0006` الفرع (ط) يرصد تركَها).
revoke all on function catalog.property_has_published_listing(uuid) from public;

-- ولا `grant execute` لـ`akar_catalog` هنا: الصلاحيةُ الافتراضية في `0001`
-- تمنحه `execute` على **ما يُنشأ بعدها** في المخطط، وهذه منها. جُرِّب حذفُ
-- المنح الصريح فبقي الطقمُ أخضر — فهو سطرٌ لا يفعل شيئاً، وحذفُه خيرٌ من
-- بقائه يُوهم القارئَ أنه الحارس. والحارسُ هو السطرُ أعلاه وحده: بحذفه
-- يرصد الفاحصُ «PUBLIC يملك execute» ويحمرّ الطقم.
-- **ولا `execute` لدور المونوليث**: الفرعُ (س) في `0006` يرصده صراحةً ولا يُعفي
-- الموروثَ من عبور الدوالّ — «نقلُ دالةٍ إلى مخططها نقلٌ للحدّ نفسه». فمسارُ
-- المونوليث يبقى على استعلامه الفرعي كما كان، وهو لا يعبر شيئاً: `akar_app`
-- موطنُه `public` و`listing` فيه.

-- والسياسةُ تُقسَم بالدور لا بالتعبير: كلُّ دورٍ يُقيَّم بما يملك صلاحيةَ
-- تقييمه. وتعبيرُ السياسة يُقيَّم بصلاحية الدور المستعلِم، وسياسةٌ واحدة
-- `to public` تعني أن يُقيَّم الاستعلامُ الفرعي لـ`akar_catalog` أيضاً — فيعود
-- 42501 مهما أُضيف من سياساتٍ أخرى: السياساتُ المتساهلة تُجمع بـ`or`، ولا
-- تقصير في تقييمها.
--
-- والأسماءُ مؤهَّلةٌ بمخططها: الخدمةُ تتصل بـ`search_path=pg_catalog`.
-- و`property_write` ليست من هذه التذكرة: §ت-17 يسمّيها منسوخةً بـADR 0014،
-- وموضعُها تذكرة 13.
--
-- **والشرطُ واحدٌ في موضعين** — وهو ثمنُ هذه الخطوة: تعبيرُ «عليه إعلانٌ منشور»
-- مكتوبٌ مرتين، مرةً استعلاماً فرعياً للموروث ومرةً نداءً للبوابة. ويسقط
-- الازدواجُ كلُّه حين تصير الحقيقةُ عموداً في `catalog` (#38): سياسةٌ واحدة
-- `to public` بشرطٍ محلّي، ولا بوابةَ ولا قائمةَ أدوار.
drop policy property_read on catalog.property;

create policy property_read on catalog.property for select to akar_app
  using (
    owner_id = public.app_current_user()
    or public.app_is_admin()
    or exists (
      select 1 from public.listing l
      where l.property_id = property.id and l.status = 'published'
    )
  );

create policy property_read_service on catalog.property for select to akar_catalog
  using (
    owner_id = public.app_current_user()
    or public.app_is_admin()
    or catalog.property_has_published_listing(property.id)
  );

commit;
