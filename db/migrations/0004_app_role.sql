-- 0004_app_role.sql — دور اتصال الخدمات
-- مقترح: يُراجع قبل التنفيذ. ينفّذ قرار 3 في ADR-0005.
--
-- RLS لا يُطبَّق على ثلاثة: الدور فائق الصلاحية، والدور الحامل BYPASSRLS، ومالك الجدول
-- (إلا مع force row level security، وهو مُفعَّل في 0003). فالدور الذي تتصل به خدمات Django
-- يجب ألا يكون أياً من الثلاثة، وإلا كانت كل سياسة في 0002 و0003 بلا أثر — والتطبيق يعمل
-- والاختبارات تنجح ولا يوجد حدّ أمان.
--
-- كلمة المرور لا تُوضع هنا ولا في git. تُضبط خارج المستودع:
--   alter role akar_app with password '<من مدير الأسرار>';
-- أو من لوحة Supabase.

begin;

-- ═════════════ 1. الدور ═════════════
-- login فقط. لا superuser، لا bypassrls، لا createdb، لا createrole، ولا ملكية لأي جدول.
do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'akar_app') then
    create role akar_app with login nosuperuser nobypassrls nocreatedb nocreaterole noinherit;
  else
    alter role akar_app with login nosuperuser nobypassrls nocreatedb nocreaterole noinherit;
  end if;
end $$;

-- ═════════════ 2. الصلاحيات ═════════════
grant usage on schema public to akar_app;

-- قراءة وكتابة وتحديث. **لا delete**: "لا حذف من قاعدة البيانات" يُنفَّذ بالصلاحيات
-- لا بالاتفاق بين المطورين، كما مُنع التعديل على event بـ trigger في 0001.
grant select, insert, update on all tables in schema public to akar_app;
grant usage, select on all sequences in schema public to akar_app;

-- سجل الأحداث مُضاف فقط: لا update ولا delete على مستوى الصلاحية.
-- الـ trigger في 0001 وحده لا يكفي بعد تفعيل RLS في 0003: لا سياسة update على event،
-- فتُفلتَر الصفوف ولا يتطابق صف ولا يُستدعى الـ trigger، فترجع المحاولة UPDATE 0 بصمت.
-- سحب الصلاحية يجعلها ترفض بصوت: permission denied.
revoke update on event from akar_app;

-- الجداول والتسلسلات التي تُنشأ لاحقاً تأخذ نفس الصلاحيات تلقائياً
alter default privileges in schema public
  grant select, insert, update on tables to akar_app;
alter default privileges in schema public
  grant usage, select on sequences to akar_app;

-- الدوال التي تقرأ هوية الطلب
grant execute on function app_current_user() to akar_app;
grant execute on function app_is_admin()     to akar_app;

-- ═════════════ 3. دالة تتحقق أن الحدّ نافذ ═════════════
-- تُستدعى في الاختبارات (ADR-0005، قرار 3: اختبار يثبت أن RLS نافذ لا معلَن).
-- ترجع صفاً لكل خلل. صفر صفوف = الحدّ نافذ.

create or replace function rls_enforcement_problems()
returns table (problem text)
language sql stable as $$
  -- أ) الدور فائق الصلاحية أو يتجاوز RLS
  select 'الدور ' || rolname || ' يتجاوز RLS (superuser أو bypassrls)'
  from pg_roles
  where rolname = 'akar_app' and (rolsuper or rolbypassrls)

  union all
  -- ب) الدور يملك جدولاً
  select 'الدور akar_app يملك الجدول ' || c.relname
  from pg_class c join pg_roles r on r.oid = c.relowner
  where r.rolname = 'akar_app' and c.relkind = 'r'

  union all
  -- ج) جدول بلا RLS مُفعَّل
  select 'الجدول ' || c.relname || ' بلا RLS مُفعَّل'
  from pg_class c join pg_namespace n on n.oid = c.relnamespace
  where n.nspname = 'public' and c.relkind = 'r'
    and c.relname not like 'spatial_ref_sys%'
    and not c.relrowsecurity

  union all
  -- د) جدول بـ RLS غير مُنفَّذ على المالك
  select 'الجدول ' || c.relname || ' بلا force row level security'
  from pg_class c join pg_namespace n on n.oid = c.relnamespace
  where n.nspname = 'public' and c.relkind = 'r'
    and c.relrowsecurity and not c.relforcerowsecurity

  union all
  -- هـ) جدول بـ RLS مُفعَّل وبلا سياسة واحدة: محجوب كلياً، وهو خلل لا تحصين
  select 'الجدول ' || c.relname || ' بـ RLS مُفعَّل وبلا سياسة'
  from pg_class c join pg_namespace n on n.oid = c.relnamespace
  where n.nspname = 'public' and c.relkind = 'r' and c.relrowsecurity
    and not exists (select 1 from pg_policy p where p.polrelid = c.oid)

  union all
  -- و) الدور يملك صلاحية حذف على جدول: يخالف "لا حذف"
  select 'الدور akar_app يملك delete على ' || table_name
  from information_schema.role_table_grants
  where grantee = 'akar_app' and privilege_type = 'DELETE'

  union all
  -- ز) الدور يملك update على سجل الأحداث: يخالف "مُضاف فقط"
  select 'الدور akar_app يملك update على event'
  from information_schema.role_table_grants
  where grantee = 'akar_app' and table_name = 'event' and privilege_type = 'UPDATE';
$$;

grant execute on function rls_enforcement_problems() to akar_app;

commit;
