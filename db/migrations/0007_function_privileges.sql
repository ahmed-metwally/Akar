-- 0007_function_privileges.sql — الدوالُّ حدٌّ كالجداول
--
-- `0003` و`0005` تمنحان `execute` لـ `akar_app` على دوالّ `SECURITY DEFINER`، **ولا
-- تسحبان الصلاحية الافتراضية عن PUBLIC**. والافتراضُ في Postgres أن PUBLIC يملك
-- `EXECUTE` على كل دالةٍ جديدة، فالمنحُ الصريح يُضيف ولا يَحصُر.
--
-- وكان ذلك مستوراً: ما كان في العنقود دورُ دخولٍ غير مالكٍ إلا `akar_app`، وهو
-- المقصودُ بالمنح. ثم أضافت هذه التذكرة **تسعة أدوارٍ جديدة ترث الصلاحية نفسها**،
-- فصار كلُّ دورِ خدمةٍ يستطيع:
--
--   select authorize_document_read('<doc>');            -- بوابةُ verification
--   select * from read_verification_document('<doc>', '<grant>');
--   → storage_path · content_hash · wrapped_key · key_ref
--
-- وهذا كسرٌ للحدّ الأول في `ARCHITECTURE.md` §4 — «`verification` تملك مفاتيح المخزن
-- السرّي وحدها، ولا تصل خدمةٌ أخرى إليه **بأي كود**» — ولنصّ MELK-0022 نفسه. والدالةُ
-- تعمل بصلاحية مالكها، فلا RLS ولا صلاحيةُ جدولٍ تقف في طريقها: الصلاحيةُ على الدالة
-- هي الحدُّ الوحيد هناك.
--
-- فالقاعدة: **لا PUBLIC على دالةٍ يملكها المشروع**. والمنحُ لدورٍ مسمّى وحده.

begin;

-- ═════════════ 1. سحبُ الافتراض عن PUBLIC ═════════════
-- بحلقةٍ لا بقائمةِ تواقيعَ مكتوبةٍ بيد: التوقيعُ يتغيّر بهجرةٍ لاحقة فتسقط سطراً
-- من القائمة ولا يُنبّه أحدٌ إلى ما بقي مكشوفاً. ودوالُّ الامتدادات مستثناة —
-- PostGIS يملك مئاتٍ منها، وسحبُها منه يكسر ما لا شأن لهذه التذكرة به.
--
-- **والنطاقُ كلُّ مخططٍ يملكه المشروع، لا `public` وحدَه.** كان `public` وحدَه حين
-- كُتب هذا الملف لأن المخططات التسعة كانت فارغة. وأولُ تذكرةِ ترحيلٍ تُنشئ دالّةً
-- في مخطط خدمتها — مُشغِّلُ الإزاحة في `catalog`، ومُشغِّلا أحداث السعر في
-- `listings` — تخرج من الحلقة بصمت، فتبقى الدالّةُ مكشوفةً لـ PUBLIC و`db/apply.sh`
-- يقول «صفر مشاكل». وقائمةُ المخططات المكتوبة بيد تسقط بنفس حجّة قائمةِ التواقيع
-- المكتوبة بيد، فالنطاقُ مُشتقٌّ من `pg_namespace`.
do $$
declare r record;
begin
  for r in
    select p.oid::regprocedure as sig
    from pg_proc p
    join pg_namespace n on n.oid = p.pronamespace
    where n.nspname not like 'pg\_%'
      and n.nspname <> 'information_schema'
      -- ومخططُ الامتدادِ نفسُه مستثنىً، لا دوالُّه وحدَها: PostGIS يُنشئ مخططاً
      -- كاملاً في بعض التركيبات، وسحبُ `execute` عن دوالّه يكسره.
      and not exists (
        select 1 from pg_depend dn
        join pg_extension en on en.oid = dn.refobjid
        where dn.objid = n.oid and dn.deptype = 'e')
      and not exists (
        select 1 from pg_depend d
        join pg_extension e on e.oid = d.refobjid
        where d.objid = p.oid and d.deptype = 'e')
  loop
    execute format('revoke execute on function %s from public', r.sig);
  end loop;
end $$;

-- ═════════════ 2. دوالُّ الهوية: مشتركةٌ بحكم السياسات ═════════════
-- `app_current_user()` و`app_is_admin()` تقوم عليهما كلُّ سياسةِ RLS، وتعبيرُ السياسة
-- يُنفَّذ بصلاحية الدور المستعلِم — فدورٌ بلا `execute` عليهما لا يقرأ جدولاً محمياً
-- أصلاً. فهما مشتركتان بقصد، وتبقيان كذلك حين تنتقل الجداول إلى مخططاتها.
-- والقائمةُ مُشتقّة من `pg_roles` لا مكتوبةً بيد: دورٌ يُضاف في سلسلةِ خدمةٍ ولا
-- يُضاف هنا يعمل بلا `execute` على دوالّ الهوية، فلا يقرأ جدولاً محمياً أصلاً —
-- عطبٌ يظهر بعد النشر لا عند التطبيق.
do $$
declare r record;
begin
  for r in select rolname from pg_roles
           where rolcanlogin and rolname like 'akar\_%'
  loop
    execute format('grant usage on schema public to %I', r.rolname);
    execute format('grant execute on function app_current_user() to %I', r.rolname);
    execute format('grant execute on function app_is_admin() to %I', r.rolname);
    -- والمراجِعُ المسمّى (0008): تقوم عليه سياساتُ `verification`، وبغير
    -- `execute` ترجع الدالةُ خطأً لا كذباً — والسياسةُ تسقط بصوت.
    execute format('grant execute on function app_is_reviewer() to %I', r.rolname);
  end loop;
end $$;

-- ═════════════ 3. والدوالُّ القادمة كلُّها، في أي مخطط ═════════════
-- الحلقةُ أعلاه تمرّ مرةً على ما هو قائم؛ ودالةٌ تُضاف في هجرةٍ قادمة تعود إلى
-- الافتراض نفسه. والسحبُ **بالصيغة العامة بلا `in schema`** هو وحده ما يحلّ محلّ
-- افتراض Postgres: الصيغةُ المربوطة بمخطط تُدمَج فيه ويبقى `=X` لـ PUBLIC قائماً
-- (جُرِّبت، فبقي PUBLIC قادراً على النداء).
--
-- وأثرُه: دالةٌ جديدة تُولد بلا منحٍ لأحدٍ إلا مالكها ودورِ مخططها — تفشل مغلقةً
-- لا مفتوحة، فكاتبُ الهجرة يرى النقص في أول نداء بدل أن يراه مراجِعٌ بعد سنة.
alter default privileges revoke execute on functions from public;

-- ═════════════ 4. دوالُّ الحدّ: لدور `public` وحده اليوم ═════════════
-- مسارُ المستندات كلُّه في `public` ما دامت جداولُه فيه، فدورُه `akar_app`. وحين
-- تنقلها تذكرةُ ترحيل `verification` إلى مخططها، ينتقل المنحُ إلى `akar_verification`
-- في سلسلتها — والفاحصُ يُحمِّر إن بقي هنا، لأن الدالةَ تصير خارج مخطط `akar_app`.
grant execute on function active_consent_id(uuid, consent_kind)         to akar_app;
grant execute on function current_retention_policy()                    to akar_app;
grant execute on function store_verification_document(uuid, document_kind, text, text, bytea, text, integer) to akar_app;
grant execute on function authorize_document_read(uuid)                 to akar_app;
grant execute on function read_verification_document(uuid, uuid)        to akar_app;
grant execute on function withdraw_consent(uuid, text)                  to akar_app;

-- والفاحصُ نفسه: يُنادى في الاختبارات بدور التطبيق، ولا يُترك لـ PUBLIC — خريطةُ
-- مواضع الضعف ليست مما يُقرأ بأي دورٍ في العنقود.
grant execute on function rls_enforcement_problems() to akar_app;

-- ═════════════ 5. تسجيلُ دورِ الهجرات ═════════════
-- الفاحصُ يستثني دورَ الهجرات وحده من نطاق الأدوار، ولا سبيل إلى معرفته من
-- الكتالوج: الملكيةُ تُنتحَل (`alter schema … owner to`)، و`oid = 10` دورُ
-- الإقلاع — صحيحٌ محلياً، وفي RDS وCloud SQL وAzure هو دورُ المزوّد لا دورُك.
-- فيُسجَّل هنا مَن طبّق فعلاً. وعلى القاعدة لا على الجلسة، ليقرأه كلُّ اتصالٍ
-- تالٍ — ومنه اتصالُ الفحص في آخر `db/apply.sh`.
do $$
begin
  execute format('alter database %I set akar.migration_role = %L',
                 current_database(), current_user);
end $$;

commit;
