-- 0006_service_boundary_check.sql — الفاحص يمتدّ إلى مخططات الخدمات وأدوارها
--
-- `0005_document_retention.sql` §7 آخرُ نسخةٍ من `rls_enforcement_problems()`، ونطاقُها
-- `public` وحده ودورُ `akar_app` وحده. ومع المخططات التسعة صار ذلك نطاقاً ناقصاً:
-- تذكرةُ ترحيلٍ تنقل جدولاً إلى مخطط خدمته **فيخرج من التغطية بصمت** — يبقى
-- `db/apply.sh` يقول «صفر مشاكل» والجدولُ المنقول بلا RLS أصلاً.
--
-- «التغطية المعلنة على منظومةٍ غير نافذة أسوأ من لا تغطية» (`db/apply.sh`)، فالفاحص
-- يسبق الجداول لا يتبعها: يُوسَّع الآن وهي فارغة، فتسقط أولُ تذكرةِ ترحيلٍ تنسى RLS.
--
-- وثلاثةٌ تُضاف إلى فحوص 0005 كما هي:
--   • دورٌ يملك صلاحيةً على جدولٍ خارج مخططه — إنفاذُ MELK-0022 معلَناً لا سلوكاً
--   • صلاحيةٌ افتراضية في مخططٍ تستهدف دوراً آخر، أو تمنح `delete`
--   • دورُ خدمةٍ يملك `create` على مخططٍ محروس
--   • PUBLIC يملك صلاحيةً على مخططٍ محروس أو على جدولٍ فيه
-- والأولُ هو موضعُ الخطأ المتوقَّع: `grant` واحدةٌ عابرةٌ في هجرةٍ قادمة تُسقط الحدّ،
-- ولا يظهر أثرُها في أي اختبارٍ سلوكي ما لم يُكتب لذلك الجدول بعينه.

begin;

create or replace function rls_enforcement_problems()
returns table (problem text)
language sql stable as $$
  with svc(name) as (
    values ('identity'), ('verification'), ('catalog'), ('listings'), ('payments'),
           ('messaging'), ('discovery'), ('moderation'), ('analytics')
  ),
  -- المخططات المحروسة: `public` بجداوله القائمة، والتسعة بما سينتقل إليها
  guarded(nspname) as (
    select 'public' union all select name from svc
  ),
  -- أدوارُ الاتصال وموطنُ كلٍّ منها. `akar_app` موطنُه `public` ما بقيت الجداول فيه؛
  -- ويسقط من هذه القائمة حين لا يبقى له جدول (تذكرة الترحيل الأخيرة).
  conn_roles(rolname, home) as (
    select 'akar_app', 'public'
    union all
    select 'akar_' || name, name from svc
  ),
  t as (
    select c.oid, c.relname, n.nspname, c.relrowsecurity, c.relforcerowsecurity,
           c.relowner, coalesce(obj_description(c.oid, 'pg_class'), '') as cmt
    from pg_class c
    join pg_namespace n on n.oid = c.relnamespace
    join guarded g on g.nspname = n.nspname
    where c.relkind = 'r' and c.relname not like 'spatial_ref_sys%'
  )

  -- أ) دورُ اتصالٍ فائقُ الصلاحية أو يتجاوز RLS
  select 'الدور ' || r.rolname || ' يتجاوز RLS (superuser أو bypassrls)'
  from pg_roles r
  join conn_roles cr on cr.rolname = r.rolname
  where r.rolsuper or r.rolbypassrls

  union all
  -- ب) دورُ اتصالٍ يملك جدولاً: مالكُ الجدول لا يخضع لسياساته
  select 'الدور ' || cr.rolname || ' يملك الجدول ' || t.nspname || '.' || t.relname
  from t
  join pg_roles r on r.oid = t.relowner
  join conn_roles cr on cr.rolname = r.rolname

  union all
  -- ج) جدولٌ محروسٌ بلا RLS مُفعَّل
  select 'الجدول ' || t.nspname || '.' || t.relname || ' بلا RLS مُفعَّل'
  from t where not t.relrowsecurity

  union all
  -- د) جدولٌ بـ RLS غير مُنفَّذ على المالك
  select 'الجدول ' || t.nspname || '.' || t.relname || ' بلا force row level security'
  from t
  where t.relrowsecurity and not t.relforcerowsecurity
    and t.cmt not like '%ACCESS: functions only%'

  union all
  -- هـ) جدولٌ موثَّقٌ "functions only" ودورُ اتصالٍ يملك عليه صلاحيةً مباشرة
  select 'الجدول ' || t.nspname || '.' || t.relname || ' موثَّق "functions only" لكن '
         || g.grantee || ' يملك ' || g.privilege_type || ' مباشرة عليه'
  from t
  join information_schema.role_table_grants g
    on g.table_name = t.relname and g.table_schema = t.nspname
  join conn_roles cr on cr.rolname = g.grantee
  where t.cmt like '%ACCESS: functions only%'

  union all
  -- و) جدولٌ بـ RLS مُفعَّل وبلا سياسةٍ واحدة: محجوبٌ كلياً، وهو خللٌ لا تحصين
  select 'الجدول ' || t.nspname || '.' || t.relname || ' بـ RLS مُفعَّل وبلا سياسة'
  from t
  where t.relrowsecurity and t.cmt not like '%ACCESS: functions only%'
    and not exists (select 1 from pg_policy p where p.polrelid = t.oid)

  union all
  -- ز) دورُ اتصالٍ يملك صلاحيةَ حذفٍ على جدول: يخالف «لا حذف»
  select 'الدور ' || g.grantee || ' يملك delete على ' || g.table_schema || '.' || g.table_name
  from information_schema.role_table_grants g
  join conn_roles cr on cr.rolname = g.grantee
  where g.privilege_type = 'DELETE'

  union all
  -- ح) `akar_app` يملك update على سجل الأحداث: يخالف «مُضاف فقط»
  select 'الدور akar_app يملك update على event'
  from information_schema.role_table_grants
  where grantee = 'akar_app' and table_name = 'event' and privilege_type = 'UPDATE'

  union all
  -- ط) دورٌ يملك صلاحيةً على جدولٍ خارج مخططه: إنفاذُ MELK-0022 معلَناً
  select 'الدور ' || g.grantee || ' يملك ' || g.privilege_type || ' على '
         || g.table_schema || '.' || g.table_name || ' وهو خارج مخططه'
  from information_schema.role_table_grants g
  join conn_roles cr on cr.rolname = g.grantee
  join guarded gd on gd.nspname = g.table_schema
  where g.table_schema <> cr.home

  union all
  -- ي) صلاحيةٌ افتراضية في مخططٍ محروسٍ تستهدف دوراً ليس دورَه
  select 'الصلاحية الافتراضية في ' || n.nspname || ' تمنح '
         || pg_get_userbyid(a.grantee) || ' وهو ليس دور المخطط'
  from pg_default_acl d
  join pg_namespace n on n.oid = d.defaclnamespace
  join guarded gd on gd.nspname = n.nspname
  cross join lateral aclexplode(d.defaclacl) a
  join conn_roles cr on cr.rolname = pg_get_userbyid(a.grantee)
  where cr.home <> n.nspname

  union all
  -- ك) صلاحيةٌ افتراضية تمنح `delete` على جدولٍ لم يُنشأ بعد
  select 'الصلاحية الافتراضية في ' || n.nspname || ' تمنح delete لـ '
         || pg_get_userbyid(a.grantee)
  from pg_default_acl d
  join pg_namespace n on n.oid = d.defaclnamespace
  join guarded gd on gd.nspname = n.nspname
  cross join lateral aclexplode(d.defaclacl) a
  where d.defaclobjtype = 'r' and a.privilege_type = 'DELETE'

  union all
  -- ل) دورُ اتصالٍ يملك `create` على مخططٍ محروس: يصير مالكاً لما يُنشئ
  select 'الدور ' || cr.rolname || ' يملك create على المخطط ' || gd.nspname
  from conn_roles cr
  cross join guarded gd
  where has_schema_privilege(cr.rolname, gd.nspname, 'CREATE')

  union all
  -- م) PUBLIC يملك صلاحيةً على مخططٍ محروس: أخطرُ من أي دورٍ بعينه، لأنها تسري على
  -- كل دورٍ في العنقود فتُبطل تقسيمَ الأدوار كلَّه. و`revoke all … from public` في
  -- كل سلسلةٍ يمنع الحال ابتداءً، وهذا يرصده لو أعادته يدٌ لاحقة.
  -- ومخطط `public` مستثنى: USAGE عليه لـ PUBLIC حالٌ افتراضية في Postgres نفسه.
  select 'PUBLIC يملك usage على المخطط ' || gd.nspname
  from guarded gd
  where gd.nspname <> 'public'
    and has_schema_privilege('public', gd.nspname, 'USAGE')

  union all
  select 'PUBLIC يملك ' || g.privilege_type || ' على '
         || t.nspname || '.' || t.relname
  from t
  join information_schema.role_table_grants g
    on g.table_name = t.relname and g.table_schema = t.nspname
  where g.grantee = 'PUBLIC';
$$;

grant execute on function rls_enforcement_problems() to akar_app;

commit;
