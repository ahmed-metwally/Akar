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
-- ═══ خمسٌ في بناء الفاحص نفسه، كلُّها «تغطيةٌ معلنة على غير نافذ» ═══
--
-- **١ · الجوابُ كان يختلف باختلاف المنادي.** `information_schema.role_table_grants`
-- مُرشَّحٌ على أدوار المنادي، فالفاحص المنادى بـ `akar_app` — وهو المقصودُ بالمنح —
-- كان يرجع **صفر مشاكل** على قاعدةٍ فيها `delete` وصلاحيةٌ عابرةٌ فعلاً. فالقراءة
-- صارت من `pg_class.relacl` و`pg_proc.proacl` بـ `aclexplode`: جوابٌ واحدٌ لكل منادٍ.
--
-- **٢ · الجدولُ المقسَّم كان يفلت.** الترشيحُ كان `relkind = 'r'`، والأبُ المقسَّم
-- `'p'`. واستعلامٌ عبر الأب يرجع كلَّ الصفوف ولو كانت كلُّ قسمةٍ بسياسة. فصار
-- الترشيحُ يشمل `'p'`، والمنظورات `'v'`/`'m'` تُفحص بفحصها هي.
--
-- **٣ · النطاقُ كان قائمةً مكتوبةً بيد.** `guarded` و`conn_roles` كانتا عشرةَ أسماءٍ
-- مكتوبة، فمخططٌ خارجها غيرُ مرئي: مخطط `billing` بمنظورٍ يقرأ `public.app_user`
-- أعطى دورَ `catalog` هواتفَ المستخدمين كلَّها والبوابةُ ترجع صفراً. فصارتا
-- تُشتقّان من `pg_namespace` و`pg_roles`.
--
-- **٤ · الصلاحيةُ على عمودٍ لا تظهر في `relacl`.** `grant select (phone)` يكفي
-- لقراءة الهاتف، فأُضيف `pg_attribute.attacl`.
--
-- **٥ · المنظورُ طريقٌ مفتوح عبر الحدّ.** منظورٌ في مخطط خدمةٍ يقرأ `public.app_user`
-- يعمل بصلاحية مالكه — `postgres` — فلا RLS ولا صلاحيةُ جدول. و`security_invoker`
-- وحدها تجعله يعمل بصلاحية المستعلِم، فمنظورٌ بدونها في مخططٍ محروسٍ خللٌ يُرصد.
--
-- وتُضاف إلى فحوص 0005 كما هي:
--   • صلاحيةٌ على علاقةٍ خارج مخطط الدور — إنفاذُ MELK-0022 معلَناً لا سلوكاً
--   • `usage` على مخطط خدمةٍ ليس مخططه (و`public` مستثنىً: فيه الدوالُّ والأنواع)
--   • عضويةُ دورٍ في دورٍ آخر — `set role` تُبطل التقسيم كلَّه، و`noinherit` لا تمنعها
--   • صلاحيةٌ افتراضية تستهدف دوراً آخر، أو تمنح `delete`، أو بلا مخططٍ أصلاً
--   • `create` على مخططٍ محروس
--   • صلاحيةٌ لـ PUBLIC على مخططٍ أو علاقةٍ أو دالة
--   • `execute` على دالةِ حدٍّ خارج مخطط الدور (راجع `0007_function_privileges.sql`)
--   • **نسخةٌ دخيلةٌ من دالّةٍ في `public` ولها نظيرٌ في مخططٍ مسمّى** — الفرعُ (ش)،
--     أُضيف بالتذكرة #232 بعد أن أنشأ `create or replace` بلا تأهيلٍ نسخةً ثانيةً
--     من دالّةِ أمنٍ في `public`، **فبقيت الثغرةُ مفتوحةً ومرّ الفحصُ عليها**
--
-- و`akar_app` دورٌ موروث يُعفى من فحوص **العبور** وحدها ما دامت تذاكرُ الترحيل
-- تنقل جداولَه: بغير الإعفاء تحمرّ البوابةُ على أول دفعةٍ من التذكرة 02، وهي
-- تشترط «أخضرُ في كل دفعة». ويسقط الإعفاء بسقوط الدور في آخر تذكرة ترحيل.

begin;

create or replace function rls_enforcement_problems()
returns table (problem text)
language sql stable as $$
  with
  -- المخططات المحروسة **تُشتقّ من الكتالوج لا من قائمةٍ مكتوبة بيد**: القائمةُ
  -- المكتوبة تحرس ما فيها وتعمى عمّا سواه، فمخططٌ عاشرٌ يُضاف غداً يسقط من
  -- التغطية بصمت. جُرِّب: مخطط `billing` بمنظورٍ يقرأ `public.app_user` ومنحٍ
  -- لدور `catalog` ⇒ قرأ هواتف المستخدمين كلِّها والبوابةُ ترجع صفراً.
  -- ومخططاتُ الامتدادات مستثناةٌ بالتبعية: ليست من بناء المشروع.
  guarded(nspname) as (
    select n.nspname
    from pg_namespace n
    where n.nspname not like 'pg\_%'
      and n.nspname <> 'information_schema'
      and not exists (
        select 1 from pg_depend d
        join pg_extension e on e.oid = d.refobjid
        where d.objid = n.oid and d.deptype = 'e')
  ),
  -- مخططُ الامتداد: موطنُه الذي تعيش فيه دوالُّه وأنواعُه. و`usage` عليه شرطُ
  -- استعماله — فصورةُ PostGIS الرسمية تُنشئ `topology` وتمنح PUBLIC عليه `usage`،
  -- وبغير هذا الاستثناء يُرصد ذلك تسعَ مراتٍ وعاشرةً لـPUBLIC على عنقودٍ سليم.
  -- وهو تعميمُ استثناءِ `public` القائم أصلاً لا استثناءٌ جديد: نفسُ العلّة.
  -- **ولا يُستثنى إلا من فحص `usage`**: منحُ جدولٍ أو عمودٍ أو دالّةٍ داخل مخطط
  -- امتدادٍ يبقى محروساً، و`create` عليه كذلك — فمَن أنشأ جدولاً في `topology`
  -- ومنحه عبر الحدّ يُرصد كما لو كان في مخططه.
  ext_schema(nspname) as (
    select n.nspname
    from pg_extension e
    join pg_namespace n on n.oid = e.extnamespace
    -- **ولا يشمل مخطط خدمة بحال.** الاستثناءُ مُفتاحٌ بموطن الامتداد، والموطنُ
    -- يُنقل بسطر: `alter extension pgcrypto set schema identity` كان يُخرج
    -- `identity` من فحص `usage` كلِّه، فيقول الفاحصُ «نافذ: صفر مشاكل» وPUBLIC
    -- يملك `usage` على مخطط خدمة — وهو الصفُّ الذي يسمّيه MELK-0028 «أخطرَ من
    -- أيِّ دورٍ بعينه». ولا سطرَ `grant` يُراجَع، فالمنحُ قديمٌ والذي تغيّر
    -- موطنُ امتداد. وليس بابَ مهاجمٍ — دورُ الخدمة لا يملك `create` على القاعدة
    -- ولا على المخطط — بل بابُ هجرةٍ تمرّ بمراجعةٍ عابرة.
    -- والتمييزُ بوجود دورِ اتصالٍ باسم المخطط: هو تعريفُ «مخطط خدمة» في هذا
    -- التصميم (MELK-0022)، ويُشتقّ من العنقود لا من قائمةٍ مكتوبةٍ بيد.
    where not exists (
      select 1 from pg_roles r
      where r.rolname = 'akar_' || n.nspname)
  ),
  -- دوالُّ الهوية مشتركةٌ بقصد: تعبيرُ كل سياسةٍ ينديها بصلاحية الدور المستعلِم
  -- وتُطابَق **بمخططها** لا باسمها وحده: دالةٌ مسمّاة `app_is_admin` في مخطط
  -- خدمةٍ ليست هي، ولو كانت `SECURITY DEFINER` تُرجع `true` دائماً.
  -- وتُطابَق **بمعرِّفها** لا باسمها: دالةٌ باسم `app_is_admin` بحِملٍ زائد
  -- (`app_is_admin(uuid)`) ترث الإعفاء لو كانت المطابقةُ بالاسم، ولو كانت
  -- `SECURITY DEFINER` تُرجع جدولَ المستخدمين كلَّه.
  shared_fn(oid, label) as (
    values (to_regprocedure('public.app_current_user()'), 'public.app_current_user()'),
           (to_regprocedure('public.app_is_admin()'),     'public.app_is_admin()'),
           -- والمراجِعُ المسمّى (0008): تقوم عليه سياساتُ `verification`،
           -- وتعبيرُ السياسة يُنفَّذ بصلاحية الدور المستعلِم — فبغير إعفائه
           -- هنا يُحمِّر الفاحصُ على ما هو شرطُ عمل السياسة نفسها.
           (to_regprocedure('public.app_is_reviewer()'),  'public.app_is_reviewer()')
  ),
  -- علاقاتُ المشروع في المخططات المحروسة. وعلاقاتُ الامتدادات مستثناةٌ بالتبعية
  -- لا بنمط اسمٍ: PostGIS يملك `spatial_ref_sys` و`geometry_columns`.
  rel as (
    select c.oid, c.relname, n.nspname, c.relkind, c.relowner, c.relacl,
           c.relrowsecurity, c.relforcerowsecurity,
           coalesce(obj_description(c.oid, 'pg_class'), '') as cmt,
           coalesce(array_to_string(c.reloptions, ','), '') as opts
    from pg_class c
    join pg_namespace n on n.oid = c.relnamespace
    join guarded g on g.nspname = n.nspname
    where c.relkind in ('r', 'p', 'v', 'm', 'S', 'f')
      and not exists (
        select 1 from pg_depend d
        join pg_extension e on e.oid = d.refobjid
        where d.objid = c.oid and d.deptype = 'e')
  ),
  -- من `pg_class.relacl` لا من `information_schema`: الأخيرةُ تُرشّح على أدوار
  -- المنادي، فالفاحصُ المبنيُّ عليها كان يرجع **صفراً** لـ `akar_app` — وهو
  -- المقصودُ بالمنح — على قاعدةٍ فيها ثغرتان. وفاحصٌ يُطمئن من يناديه ليس فاحصاً.
  relgrant as (
    select r.nspname, r.relname, r.relkind, x.grantee as grantee_oid,
           pg_get_userbyid(x.grantee) as grantee, x.privilege_type
    from rel r
    cross join lateral aclexplode(
      coalesce(r.relacl,
               acldefault((case when r.relkind = 'S' then 's' else 'r' end)::"char",
                          r.relowner))) x
  ),
  -- والصلاحيةُ على **عمود** صلاحيةٌ كاملة: `grant select (phone)` يكفي لقراءة
  -- الهاتف، ولا يظهر في `relacl` أصلاً.
  colgrant as (
    select r.nspname, r.relname, a.attname, x.grantee as grantee_oid,
           pg_get_userbyid(x.grantee) as grantee, x.privilege_type
    from rel r
    join pg_attribute a on a.attrelid = r.oid and a.attnum > 0 and not a.attisdropped
    cross join lateral aclexplode(a.attacl) x
    where a.attacl is not null
  ),
  -- منحُ الجدول ومنحُ العمود معاً، لقواعدَ لا تفرّق بينهما
  anygrant as (
    select nspname, relname, grantee_oid, grantee, privilege_type from relgrant
    union
    select nspname, relname, grantee_oid, grantee, privilege_type from colgrant
  ),
  fn as (
    select p.oid, p.proname, n.nspname, p.proowner, p.proacl
    from pg_proc p
    join pg_namespace n on n.oid = p.pronamespace
    join guarded g on g.nspname = n.nspname
    where not exists (
      select 1 from pg_depend d
      join pg_extension e on e.oid = d.refobjid
      where d.objid = p.oid and d.deptype = 'e')
  ),
  fngrant as (
    select f.oid, f.nspname, f.proname, x.grantee as grantee_oid,
           pg_get_userbyid(x.grantee) as grantee, x.privilege_type
    from fn f
    cross join lateral aclexplode(coalesce(f.proacl, acldefault('f', f.proowner))) x
  ),
  -- وأدوارُ الاتصال: **لا كلُّ دورٍ في العنقود**. جُرِّب ذلك فكان خطأً من
  -- الجهة الأخرى: عنقودٌ فيه دورٌ فائقُ الصلاحية لا شأنَ له بالمشروع — وهو
  -- الحالُ على كل خدمةٍ مُدارة — يُحمِّر الفرعَ (أ) أبداً بلا ذنب.
  --
  -- فالدورُ في النطاق إن كان من المشروع أو مسّ عالمَه: اسمُه بالبادئة · أو
  -- يملك صلاحيةً مُعلَنة على علاقةٍ أو عمودٍ أو دالةٍ محروسة · أو صلاحيةً
  -- افتراضية · أو يملك علاقةً أو مخططاً محروساً · أو هو عضوٌ في دورٍ بالبادئة.
  -- وما عدا ذلك دورٌ خارج المشروع، ولا يُحاسَب على ما لم يمسّه.
  --
  -- ويُستثنى **دورُ الهجرات**، مُعرَّفاً بما سجّله `0007` وقت التطبيق
  -- (`akar.migration_role`) لا بـ `oid = 10`: ذاك دورُ الإقلاع، وهو مُجري
  -- الهجرات على عنقودٍ محلي **لا على خدمةٍ مُدارة** — في RDS وCloud SQL وAzure
  -- يكون `oid = 10` دورَ المزوّد، ودورُك المفوَّض أحدثَ منه.
  --
  -- ولا يُستثنى أحدٌ **بالملكية**: جُرِّب استثناءُ «مَن يملك مخططاً محروساً»
  -- فكان حصانةً كاملة — `alter schema catalog owner to akar_catalog` يمحو كلَّ
  -- ملاحظات الدور. فالملكيةُ **تُرصد فرعاً** (ب-٢) لا تُعفي.
  --
  -- و`akar_app` دورٌ **موروث**: موطنُه `public`، وصلاحياتُه العابرة للعلاقات
  -- مقبولةٌ ما دامت تذاكرُ الترحيل تنقل جداولَه — فلو حوسب كغيره لاحمرّت
  -- البوابةُ على أول دفعةٍ من التذكرة 02، وهي تشترط «أخضرُ في كل دفعة». ويبقى
  -- تحت كل فحصٍ آخر. **ولا إعفاءَ له في عبور الدوالّ** (س): نقلُ دالةٍ إلى
  -- مخططها نقلٌ للحدّ نفسه. ويسقط الإعفاء بسقوط الدور في آخر تذكرة ترحيل.
  conn_roles(rolname, home, legacy) as (
    select r.rolname,
           case when r.rolname = 'akar_app' then 'public'
                when r.rolname like 'akar\_%'
                     and exists (select 1 from guarded g
                                 where g.nspname = substring(r.rolname from 6))
                  then substring(r.rolname from 6)
                else '' end,
           r.rolname = 'akar_app'
    from pg_roles r
    where r.rolname not like 'pg\_%'
      and r.rolname is distinct from coalesce(
            current_setting('akar.migration_role', true),
            (select rolname from pg_roles where oid = 10))
      and (
        r.rolname like 'akar\_%'
        or exists (select 1 from anygrant g where g.grantee = r.rolname)
        or exists (select 1 from fngrant g where g.grantee = r.rolname)
        or exists (select 1 from rel where rel.relowner = r.oid)
        or exists (select 1 from pg_namespace n join guarded gd on gd.nspname = n.nspname
                   where n.nspowner = r.oid)
        -- ومن `nspacl` لا من `has_schema_privilege`: الأولى تُظهر المنحَ
        -- المُعلَن وحده، والثانية صادقةٌ لكل دورٍ فائق الصلاحية على كل مخطط —
        -- فتُدخل في النطاق أدواراً لا شأنَ لها بالمشروع.
        or exists (select 1 from pg_namespace n
                   join guarded gd on gd.nspname = n.nspname
                   cross join lateral aclexplode(n.nspacl) x
                   where pg_get_userbyid(x.grantee) = r.rolname)
        or exists (select 1 from pg_default_acl d
                   cross join lateral aclexplode(d.defaclacl) x
                   where pg_get_userbyid(x.grantee) = r.rolname)
        or exists (select 1 from pg_auth_members m
                   where m.member = r.oid
                     and pg_get_userbyid(m.roleid) like 'akar\_%')
      )
  )

  -- أ) دورُ اتصالٍ فائقُ الصلاحية أو يتجاوز RLS
  select 'الدور ' || r.rolname || ' يتجاوز RLS (superuser أو bypassrls)'
  from pg_roles r
  join conn_roles cr on cr.rolname = r.rolname
  where r.rolsuper or r.rolbypassrls

  union all
  -- ب) دورُ اتصالٍ يملك علاقة: مالكُ الجدول لا يخضع لسياساته
  select 'الدور ' || cr.rolname || ' يملك ' || rel.nspname || '.' || rel.relname
  from rel
  join pg_roles r on r.oid = rel.relowner
  join conn_roles cr on cr.rolname = r.rolname

  union all
  -- ب-٢) دورُ اتصالٍ يملك مخططاً محروساً: مالكُ المخطط يُنشئ فيه ما شاء، وما
  -- يُنشئه يملكه — فلا تسري عليه سياساتُه. وهي ملكيةُ دورِ الهجرات وحده.
  select 'الدور ' || cr.rolname || ' يملك المخطط ' || n.nspname
  from pg_namespace n
  join guarded gd on gd.nspname = n.nspname
  join pg_roles r on r.oid = n.nspowner
  join conn_roles cr on cr.rolname = r.rolname

  union all
  -- ج) جدولٌ محروسٌ بلا RLS مُفعَّل. و`'p'` معه: الأبُ المقسَّم يُستعلَم عنه كجدول،
  -- واستعلامٌ عبره يرجع كلَّ الصفوف ولو كانت كلُّ قسمةٍ بسياسةٍ نافذة.
  -- **والمرجعُ مُستثنى بتسميته**: `catalog.admin_area` شجرةُ مصر الإدارية، لا
  -- صفَّ فيها يخصّ شخصاً وأسماءُ مراكز مصر ليست سرّاً. وسياسةٌ تُلبَس لها
  -- `using (true)` تُرضي الفاحصَ ولا تحرس شيئاً — وهي أسوأ، لأن قارئَها بعدنا
  -- يظنّ أن ثمّة حدّاً. والاستثناءُ **بالاسم لا بقاعدة**: قاعدةٌ عامةٌ («كلُّ
  -- جدولٍ مرجعي») تُعفي ما يأتي بعدها بلا قرار.
  select 'الجدول ' || rel.nspname || '.' || rel.relname || ' بلا RLS مُفعَّل'
  from rel where rel.relkind in ('r', 'p') and not rel.relrowsecurity
    and not (rel.nspname = 'catalog' and rel.relname = 'admin_area')

  union all
  -- د) جدولٌ بـ RLS غير مُنفَّذ على المالك
  select 'الجدول ' || rel.nspname || '.' || rel.relname || ' بلا force row level security'
  from rel
  where rel.relkind in ('r', 'p')
    and rel.relrowsecurity and not rel.relforcerowsecurity
    and rel.cmt not like '%ACCESS: functions only%'

  union all
  -- هـ) علاقةٌ موثَّقةٌ "functions only" ودورُ اتصالٍ يملك عليها صلاحيةً مباشرة
  select 'الجدول ' || g.nspname || '.' || g.relname || ' موثَّق "functions only" لكن '
         || g.grantee || ' يملك ' || g.privilege_type || ' مباشرة عليه'
  from anygrant g
  join rel on rel.nspname = g.nspname and rel.relname = g.relname
  join conn_roles cr on cr.rolname = g.grantee
  where rel.cmt like '%ACCESS: functions only%'

  union all
  -- و) جدولٌ بـ RLS مُفعَّل وبلا سياسةٍ واحدة: محجوبٌ كلياً، وهو خللٌ لا تحصين
  select 'الجدول ' || rel.nspname || '.' || rel.relname || ' بـ RLS مُفعَّل وبلا سياسة'
  from rel
  where rel.relkind in ('r', 'p')
    and rel.relrowsecurity and rel.cmt not like '%ACCESS: functions only%'
    and not exists (select 1 from pg_policy p where p.polrelid = rel.oid)

  union all
  -- ز) دورُ اتصالٍ يملك حذفاً: `truncate` حذفٌ كـ `delete`، يخالف «لا حذف»
  select 'الدور ' || g.grantee || ' يملك ' || lower(g.privilege_type) || ' على '
         || g.nspname || '.' || g.relname
  from relgrant g
  join conn_roles cr on cr.rolname = g.grantee
  where g.privilege_type in ('DELETE', 'TRUNCATE')

  union all
  -- ح) `akar_app` يملك update على سجل الأحداث: يخالف «مُضاف فقط»
  select 'الدور akar_app يملك update على event'
  from anygrant g
  where g.grantee = 'akar_app' and g.relname = 'event' and g.privilege_type = 'UPDATE'

  union all
  -- ط) دورٌ يملك صلاحيةً على علاقةٍ خارج مخططه: إنفاذُ MELK-0022 معلَناً
  select 'الدور ' || g.grantee || ' يملك ' || g.privilege_type || ' على '
         || g.nspname || '.' || g.relname || ' وهو خارج مخططه'
  from relgrant g
  join conn_roles cr on cr.rolname = g.grantee
  where g.nspname <> cr.home and not cr.legacy

  union all
  -- ط-٢) وكذلك على عمودٍ منه
  select 'الدور ' || g.grantee || ' يملك ' || g.privilege_type || ' على العمود '
         || g.nspname || '.' || g.relname || '.' || g.attname || ' وهو خارج مخططه'
  from colgrant g
  join conn_roles cr on cr.rolname = g.grantee
  where g.nspname <> cr.home and not cr.legacy

  union all
  -- ي) صلاحيةٌ افتراضية في مخططٍ محروسٍ تستهدف دوراً ليس دورَه
  select 'الصلاحية الافتراضية في ' || n.nspname || ' تمنح '
         || pg_get_userbyid(x.grantee) || ' وهو ليس دور المخطط'
  from pg_default_acl d
  join pg_namespace n on n.oid = d.defaclnamespace
  join guarded gd on gd.nspname = n.nspname
  cross join lateral aclexplode(d.defaclacl) x
  join conn_roles cr on cr.rolname = pg_get_userbyid(x.grantee)
  where cr.home <> n.nspname

  union all
  -- ك) صلاحيةٌ افتراضية تمنح حذفاً على علاقةٍ لم تُنشأ بعد
  select 'الصلاحية الافتراضية في ' || n.nspname || ' تمنح ' || lower(x.privilege_type)
         || ' لـ ' || pg_get_userbyid(x.grantee)
  from pg_default_acl d
  join pg_namespace n on n.oid = d.defaclnamespace
  join guarded gd on gd.nspname = n.nspname
  cross join lateral aclexplode(d.defaclacl) x
  where d.defaclobjtype = 'r' and x.privilege_type in ('DELETE', 'TRUNCATE')

  union all
  -- ق) صلاحيةٌ افتراضية **بلا مخطط**: `defaclnamespace = 0` تسري على كل مخططٍ
  -- يُنشئه الدورُ المانح، فتفلت من كل فحصٍ يربط نفسه بمخطط. وPUBLIC معها:
  -- منحٌ له لا يقلّ خطراً عن منحٍ لدورٍ مسمّى.
  select 'صلاحيةٌ افتراضية بلا مخطط تمنح ' || x.privilege_type || ' لـ '
         || case when x.grantee = 0 then 'PUBLIC' else pg_get_userbyid(x.grantee) end
  from pg_default_acl d
  cross join lateral aclexplode(d.defaclacl) x
  where d.defaclnamespace = 0
    and (x.grantee = 0
         or exists (select 1 from conn_roles cr
                    where cr.rolname = pg_get_userbyid(x.grantee)))

  union all
  -- ل) دورُ اتصالٍ يملك `create` على مخططٍ محروس: يصير مالكاً لما يُنشئ
  -- ولا تُسأل عن دورٍ فائق الصلاحية: `has_schema_privilege` صادقةٌ له أبداً،
  -- فيكون الصفُّ حقيقةً لا تُصلحها هجرة — والفرعُ (أ) يقولها مرةً واحدة.
  select 'الدور ' || cr.rolname || ' يملك create على المخطط ' || gd.nspname
  from conn_roles cr
  join pg_roles pr on pr.rolname = cr.rolname and not pr.rolsuper
  cross join guarded gd
  where has_schema_privilege(cr.rolname, gd.nspname, 'CREATE')

  union all
  -- ف) دورٌ يملك `usage` على مخططٍ ليس مخططه. و`public` مستثنىً بقصد: فيه دوالُّ
  -- الهوية والأنواع المشتركة، فكلُّ دورٍ يحتاج `usage` عليه. ومخططاتُ الامتدادات
  -- مثلُه بنفس العلّة — انظر `ext_schema`.
  select 'الدور ' || cr.rolname || ' يملك usage على المخطط ' || gd.nspname
         || ' وهو ليس مخططه'
  from conn_roles cr
  join pg_roles pr on pr.rolname = cr.rolname and not pr.rolsuper
  cross join guarded gd
  where gd.nspname <> cr.home and gd.nspname <> 'public' and not cr.legacy
    and gd.nspname not in (select nspname from ext_schema)
    and has_schema_privilege(cr.rolname, gd.nspname, 'USAGE')

  union all
  -- ع) عضويةُ دورِ اتصالٍ في دورٍ آخر: `set role` تُبطل التقسيم كلَّه، و`noinherit`
  -- تمنع الوراثةَ الضمنية لا `set role`.
  -- والعضويةُ تُرصد من الطرفين: دورٌ محروسٌ عضوٌ في غيره، **ودورٌ أياً كان اسمُه
  -- عضوٌ في دورٍ محروس** — وهذا الثاني هو الطريق: `grant akar_app to bi_reader`
  -- يعطي `bi_reader` دوالَّ المستندات كلَّها، ولا يحمل اسمُه بادئةَ المشروع.
  select 'الدور ' || pg_get_userbyid(m.member) || ' عضوٌ في '
         || pg_get_userbyid(m.roleid)
  from pg_auth_members m
  -- وطرفٌ واحدٌ من المشروع يكفي، ولا شأنَ لنا بعضويةٍ بين دورَين خارجه
  where pg_get_userbyid(m.member) like 'akar\_%'
     or pg_get_userbyid(m.roleid) like 'akar\_%' 

  union all
  -- ص) منظورٌ في مخططٍ محروسٍ بلا `security_invoker`: يعمل بصلاحية مالكه، فيقرأ
  -- عبر الحدّ بلا RLS ولا صلاحيةِ جدول — وهو أقربُ طريقٍ إلى قراءةٍ تمنعها
  -- MELK-0022. والمنظورُ المُجسَّد `'m'` خارج هذا الفحص: Postgres لا يقبل عليه
  -- `security_invoker` أصلاً، فيحرسه الفرعُ (ص-٢) بقاعدةٍ أشدّ — لا منحَ عليه.
  select 'المنظور ' || rel.nspname || '.' || rel.relname || ' بلا security_invoker'
  from rel
  where rel.relkind = 'v' and rel.opts not like '%security_invoker=on%'
    and rel.opts not like '%security_invoker=true%'

  union all
  -- ص-٢) والمنظورُ المُجسَّد **لا يُمنح لأحد**. علّتُه أنه لا يقبل
  -- `security_invoker` أصلاً، فهو أبداً بصلاحية مالكه: من مُنح قراءته قرأ ما
  -- وراءه بلا RLS ولا صلاحيةِ جدول.
  --
  -- وجُرِّب فحصٌ أضيق — «يُرصد إن قرأ خارج مخططه» — فكسره وسيطٌ واحد:
  -- `catalog.mv_leak` على `catalog.v_hop` على `public.app_user` ⇒ البوابة صفر
  -- وكلُّ الهواتف مقروءة. والمشيُ التكراري يُغلق وسيطَ المنظور ويبقى مفتوحاً
  -- عبر دالة، وجسدُ الدالة غيرُ مقروءٍ للكتالوج. فالقاعدةُ التي **تَثبت**:
  -- لا منحَ على مُجسَّد، بلا استثناء.
  --
  -- وما تحتاجه `analytics`: تقرأ مُجسَّداتها بدالةٍ في مخططها، أو تستبدلها
  -- بمنظورٍ `security_invoker`، أو بجدولٍ تبنيه مهمةٌ مجدولة — وكلُّها تحت RLS.
  -- والمنحُ يُقرأ من الجدول **ومن العمود**: `grant select (phone)` لا يظهر في
  -- `relacl` أصلاً، فقاعدةٌ تقرأ الجدولَ وحده يتخطّاها منحُ عمودٍ واحد.
  select distinct 'المنظور المُجسَّد ' || rel.nspname || '.' || rel.relname
         || ' ممنوحٌ لـ '
         || case when g.grantee_oid = 0 then 'PUBLIC' else g.grantee end
         || ' — والمُجسَّد لا يقبل security_invoker، فلا يُمنح لأحد'
  from rel
  join anygrant g on g.nspname = rel.nspname and g.relname = rel.relname
  where rel.relkind = 'm'
    and (g.grantee_oid = 0
         or exists (select 1 from conn_roles cr where cr.rolname = g.grantee))

  union all
  -- ص-٣) والجدولُ الأجنبي **لا يُمنح لأحد**، بنفس علّة المُجسَّد: Postgres لا يقبل
  -- عليه `enable row level security` أصلاً، فهو خارج RLS بالبناء — ومن مُنح قراءته
  -- قرأ ما وراء الخادم البعيد بلا سياسةٍ ولا تعيينِ مستخدمٍ يراه الفاحص.
  select distinct 'الجدول الأجنبي ' || rel.nspname || '.' || rel.relname
         || ' ممنوحٌ لـ '
         || case when g.grantee_oid = 0 then 'PUBLIC' else g.grantee end
         || ' — ولا يقبل RLS أصلاً، فلا يُمنح لأحد'
  from rel
  join anygrant g on g.nspname = rel.nspname and g.relname = rel.relname
  where rel.relkind = 'f'
    and (g.grantee_oid = 0
         or exists (select 1 from conn_roles cr where cr.rolname = g.grantee))

  union all
  -- م) PUBLIC يملك صلاحيةً على مخططٍ محروس: أخطرُ من أي دورٍ بعينه، لأنها تسري على
  -- كل دورٍ في العنقود فتُبطل تقسيمَ الأدوار كلَّه. ومخطط `public` مستثنى من فحص
  -- `usage`: هي حالٌ افتراضية في Postgres نفسه. ومخططاتُ الامتدادات مثلُه.
  select 'PUBLIC يملك usage على المخطط ' || gd.nspname
  from guarded gd
  where gd.nspname <> 'public'
    and gd.nspname not in (select nspname from ext_schema)
    and has_schema_privilege('public', gd.nspname, 'USAGE')

  union all
  select 'PUBLIC يملك ' || g.privilege_type || ' على ' || g.nspname || '.' || g.relname
  from relgrant g
  where g.grantee_oid = 0

  union all
  select 'PUBLIC يملك ' || g.privilege_type || ' على العمود '
         || g.nspname || '.' || g.relname || '.' || g.attname
  from colgrant g
  where g.grantee_oid = 0

  union all
  -- ن) PUBLIC يملك `execute` على دالةٍ يملكها المشروع: الدالةُ `SECURITY DEFINER`
  -- تعمل بصلاحية مالكها، فالصلاحيةُ عليها هي الحدُّ الوحيد — لا RLS ولا صلاحيةُ جدول.
  select 'PUBLIC يملك execute على الدالة ' || g.nspname || '.' || g.proname
  from fngrant g
  where g.grantee_oid = 0 and g.privilege_type = 'EXECUTE'

  union all
  -- س) دورٌ يملك `execute` على دالةٍ خارج مخططه، وليست من الدوالّ المشتركة
  select 'الدور ' || g.grantee || ' يملك execute على ' || g.nspname || '.' || g.proname
         || ' وهي خارج مخططه'
  from fngrant g
  join conn_roles cr on cr.rolname = g.grantee
  -- ولا إعفاءَ للموروث هنا: نقلُ دوالّ المستندات إلى مخطط `verification` نقلٌ
  -- للحدّ نفسه، فبقاءُ `execute` لـ `akar_app` عليها بعده هو الخلل لا استثناؤه.
  where g.privilege_type = 'EXECUTE' and g.nspname <> cr.home
    and not exists (select 1 from shared_fn sf where sf.oid = g.oid)

  union all
  -- ش) نسخةٌ دخيلةٌ في `public`: دالّةٌ لها اسمٌ في `public` ونظيرٌ **بنفس الاسم**
  -- في مخططٍ مسمّى. **والعطبُ وقع فعلاً** (التذكرة #232): أولُ صياغةٍ لإصلاح ثغرةِ
  -- `authorize_document_read` كتبت `create or replace function` **بلا تأهيلٍ
  -- بمخططها**، فأنشأت نسخةً ثانيةً في `public` بدل أن تستبدل الأصلَ في
  -- `verification` — **فبقيت الثغرةُ مفتوحةً وظُنّت مُغلَقة**. ولا خطأَ ارتفع، ولا
  -- حمرةَ ظهرت، **ومرّ الفحصُ لأنه كان يسأل النسخةَ الدخيلة**. وهي تُقدَّم على
  -- الأصل لكلِّ دورٍ يبدأ مسارُه بـ`public` — **وهو الافتراضُ في Postgres**.
  -- وأُسقطت تلك النسخةُ بيدٍ في `db/verification/migrations/0007`، **والحارسُ هنا
  -- هو تعميمُ ذلك الإسقاط**: لا دالّةَ واحدةٌ تُحرَس بل القاعدةُ كلُّها.
  --
  -- **والمرصودُ هو الازدواجُ لا الوجودُ في `public`.** دوالُّ المنصّة تسكن `public`
  -- بقصد — `app_current_user()` و`app_is_admin()` و`app_is_reviewer()` و
  -- `event_is_append_only()` و`app_append_only()` و`rls_enforcement_problems()` —
  -- فلا يمسّها هذا الفرعُ ما لم يُخلَق لها نظيرٌ في مخططٍ مسمّى. وفرعٌ يُحمِّر على
  -- مجرّد السكنى في `public` يُحمِّر البوّابةَ أبداً، فيُسكَت عنه فيسقط الحارسُ كلُّه.
  --
  -- **ويُطابَق بالاسم لا بالتوقيع**، على خلاف إعفاء `shared_fn` أعلاه — وليس
  -- تناقضاً: **الإعفاءُ يُضيَّق** فلا يرث حِملٌ زائدٌ حصانةَ دالّةِ الهوية،
  -- **والرصدُ يُوسَّع** لأن نسخةً في `public` باسمِ دالّةِ حدٍّ وبحِملٍ مختلفٍ
  -- قليلاً هي بعينها ما يختاره مُحلِّلُ الأنواع حين يلزم تحويلٌ ضمنيّ. **ولا
  -- استثناءَ مكتوباً هنا**: اسمٌ يلزم وجودُه في الموضعين يُعاد تسميةُ أحدهما، فإن
  -- الالتباسَ نفسَه هو العطب.
  --
  -- **ويسري على كلِّ دالّة لا على الدوالّ الأمنية وحدها**: أيُّ الدوالِّ كانت
  -- أمنيةً يُعرف بعد الحادثة لا قبلها — و`authorize_document_read` لم تكن مصنَّفةً
  -- يومَ كُتبت الصياغةُ التي أنشأت نسختَها الدخيلة.
  select distinct 'الدالّة public.' || pub.proname
         || '(' || pg_get_function_identity_arguments(pub.oid) || ')'
         || ' لها نظيرٌ في ' || svc.nspname
         || ' — نسخةٌ دخيلةٌ في public تُقدَّم على الأصل، خلّفها '
         || 'create or replace بلا تأهيلٍ بالمخطط'
  from fn pub
  join fn svc on svc.proname = pub.proname and svc.nspname <> 'public'
  where pub.nspname = 'public'

  union all
  -- ر) دورُ خدمةٍ بلا `execute` على دوالّ الهوية: لا يقرأ جدولاً محمياً أصلاً،
  -- لأن تعبير كل سياسةٍ ينديها بصلاحية الدور المستعلِم. والخللُ **صامت**: لا
  -- يفشل التطبيق، وإنما ترجع الصفوفُ فارغة بعد النشر. وهذا ما يحرس ترتيبَ
  -- `0007` بعد سلاسل الخدمات: لو عاد قبلها لمرّت حلقتُه على `akar_app` وحده.
  select 'الدور ' || cr.rolname || ' بلا execute على ' || sf.label
  from conn_roles cr
  cross join shared_fn sf
  join pg_roles r on r.oid = to_regrole(quote_ident(cr.rolname))
  -- بنفس نطاق حلقةِ المنح في `0007`: دورٌ لا يصلح للدخول لا تمنحه تلك الحلقة،
  -- فمطالبتُه هنا تُحمِّر البوابة بما لا تُصلحه هجرة.
  where cr.rolname like 'akar\_%' and r.rolcanlogin
    and sf.oid is not null
    and not has_function_privilege(cr.rolname, sf.oid, 'EXECUTE')

  union all
  -- وغيابُ الدالة نفسها صفٌّ واحد، لا صفٌّ لكل دور
  select 'دالةُ الهوية ' || sf.label || ' غير موجودة — انتقلت ولم يتبعها الفاحص'
  from shared_fn sf where sf.oid is null;
$$;

-- لدور التطبيق وحده: خريطةُ مواضع الضعف ليست مما يُقرأ بأي دورٍ في العنقود
revoke execute on function rls_enforcement_problems() from public;
grant  execute on function rls_enforcement_problems() to akar_app;

commit;
