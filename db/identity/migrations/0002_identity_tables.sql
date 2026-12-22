-- 0002_identity_tables.sql — جداولُ الهوية الأربعة إلى مخططها
--
-- تذكرة 02 (`.scratch/07-schema-per-service/issues/02-migrate-identity-schema.md`) ·
-- MELK-0022: مخططٌ لكل خدمةٍ ودورٌ غيرُ مالكٍ لكل مخطط.
--
-- **دفعةٌ واحدة لأن دائرة الأثر واحدة**: `app_user` مرجعٌ لكل جدولٍ تقريباً في
-- السكيمة، فنقلُها على مراحل يترك المفاتيحَ نصفَها هنا ونصفَها هناك. والأربعةُ
-- كلُّها مملوكةٌ لـ`identity`.
--
-- **والنقلُ لا إعادةُ الإنشاء**: `set schema` ينقل الجدولَ بسياساته وفهارسه
-- ومفاتيحه ومشغّلاته كما هي. وإعادةُ الإنشاء تعني نسخَ السياسات بيدٍ، فتسقط
-- واحدةٌ بصمتٍ ويبقى الجدولُ مكشوفاً.
--
-- **والمفتاحُ العابرُ للمخططات مقبولٌ هنا**: داخلَ قاعدةٍ واحدة، وهو ليس الحالَ
-- النهائي — في التذكرة 13 يسقط ويصير إسقاطاً محلياً يُبنى من الأحداث. وهذا معنى
-- توسيع ← ترحيل ← تقليص: أخضرُ في كل دفعة، والحدُّ الحقيقيُّ في النهاية.

begin;

-- ═════════════ ١ · النقل ═════════════
-- الحارسُ يجعلها قابلةً لإعادة التطبيق: `alter table ... set schema` على جدولٍ
-- منقولٍ أصلاً يسقط بـ42P07، فيموت `db/apply.sh` من أول هجرة.
do $$
declare
  t text;
begin
  foreach t in array array['app_user', 'device_binding', 'phone_challenge', 'push_token'] loop
    if exists (select 1 from pg_class c join pg_namespace n on n.oid = c.relnamespace
               where n.nspname = 'public' and c.relname = t and c.relkind = 'r') then
      execute format('alter table public.%I set schema identity', t);
    end if;
  end loop;
end $$;

-- ═════════════ ٢ · الدالَّتان تُؤهِّلان مخططَ الجدول ═════════════
-- `app_is_admin()` تقرأ `app_user` بمرجعٍ غير مؤهَّل و`search_path = public`.
-- وجسمُها مربوطٌ بالجدول بـ OID وقتَ الإنشاء، فالنقلُ وحدَه لا يكسرها — لكنّ أولَ
-- `create or replace` بعدَه كان سيسقط، لأن `public.app_user` لم يعد موجوداً.
-- وهذا الصنفُ من الأعطاب يظهر في هجرةٍ لاحقةٍ لا علاقةَ لها بالهوية، فيُقرأ
-- خطؤها على أنه خطؤها.
--
-- والمسارُ صار `pg_catalog` وحدَه: المرجعُ مؤهَّلٌ صراحةً، فلا شيءَ يُحَلّ بالمسار
-- (شرطُ التذكرة: «كل مرجعٍ مؤهَّلٌ بمخططه»). و`pg_temp` آخرَ المسار شرطُ تحصين:
-- بغيره يُقدَّم جدولٌ مؤقتٌ باسم الجدول على الجدول نفسه.
create or replace function app_is_admin() returns boolean
language sql stable security definer set search_path = pg_catalog, pg_temp as $$
  select coalesce((select is_admin from identity.app_user where id = public.app_current_user()), false)
$$;

-- والنداءُ الداخليُّ مؤهَّلٌ هو الآخر: المسارُ الذي لا يجد الجدولَ لا يجد الدالّةَ
-- كذلك، فالتأهيلُ واحدٌ لا بعضه.

-- و`app_current_user()` لا تلمس جدولاً — تقرأ ضبطَ الجلسة وحدَه — فلا تُمسّ هنا.

-- و`app_is_reviewer()` مثلُها ويلزمها نفسُ التأهيل — **وهي أخطر**: `app_is_admin()`
-- دالةُ SQL يربطها المخطِّطُ بالـ OID، أما هذه فتُحَلّ مراجعُها عند أول نداءٍ في
-- الجلسة، فتسقط بـ«relation app_user does not exist» **وقتَ التشغيل لا وقتَ
-- الهجرة** — في نداءٍ داخل `decide_evidence()`، أي في بوّابة النشر نفسها. مُجرَّب.
--
-- والحارسُ لأن هذه الهجرةَ أقدمُ من `0009_named_reviewer.sql` في الترتيب المكتوب:
-- سلسلةُ المنصّة تجري قبل سلاسل الخدمات، فالدالّةُ موجودةٌ هنا — لكنّ قاعدةً
-- أُنشئت قبل نزول `0009` لا تحملها، فلا تسقط الهجرة عليها.
do $$
begin
  if exists (select 1 from pg_proc p join pg_namespace n on n.oid = p.pronamespace
             where p.proname = 'app_is_reviewer' and n.nspname = 'public') then
    execute $fn$
      create or replace function app_is_reviewer() returns boolean
      language sql stable security definer set search_path = pg_catalog, pg_temp as $body$
        select coalesce((select is_reviewer from identity.app_user
                         where id = public.app_current_user()), false)
      $body$
    $fn$;
  end if;
end $$;

-- ═════════════ ٣ · صلاحياتُ دور الخدمة ═════════════
-- الصلاحياتُ الافتراضية في 0001 لا تلحق جدولاً **منقولاً**: هي تعمل على ما
-- يُنشأ في المخطط، والمنقولُ أُنشئ في `public`. فالمنحُ صريحٌ هنا.
--
-- ولا `delete`: لا مسارَ في المنتج يحذف مستخدماً أو ربطَ جهاز — الحظرُ
-- `is_blocked` والإبطالُ `is_active`. وصلاحيةٌ بلا مسارٍ يستعملها هي صلاحيةٌ
-- تنتظر خطأً.
grant select, insert, update on identity.app_user        to akar_identity;
grant select, insert, update on identity.device_binding  to akar_identity;
grant select, insert, update on identity.phone_challenge to akar_identity;
grant select, insert, update on identity.push_token      to akar_identity;

-- **ويبقى `akar_app` على حاله هنا، خلافاً لـ`catalog`.** مواضعُ القراءة تختلف:
-- `catalog.property` لا يقرؤه الدورُ الموروث من مسارٍ قائم، فسحبُ صلاحيته هناك
-- بلا أثر. و`identity.app_user` يقرؤه من مسارٍ قائمٍ تحت RLS — سياسةُ
-- `user_self` موضوعةٌ له — فالسحبُ هنا يكسر المسارَ لا يُحكِم الحدّ.
--
-- و`0006` يعرف هذا ويُعفي الدورَ الموروثَ من فحوص **العبور** وحدَها «ما دامت
-- تذاكرُ الترحيل تنقل جداولَه»، ويسقط الإعفاءُ بسقوط الدور في آخر تذكرةِ ترحيل.
-- فالإعفاءُ هو الصحيح هنا، لا السحب.
--
-- و`usage` على المخطط شرطُ ذلك: الصلاحيةُ على الجدول بلا `usage` على مخططه لا
-- تُقرأ بها صفّاً — تسقط بـ«permission denied for schema identity». فالمنحُ
-- صريحٌ هنا لا ضمنيٌّ من `public`، ويسقط مع الدور في آخر تذكرةِ ترحيل.
grant usage on schema identity to akar_app;

commit;
