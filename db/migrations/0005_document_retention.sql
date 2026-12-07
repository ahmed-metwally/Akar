-- 0005_document_retention.sql — تنفيذ ADR-0007: الاحتفاظ بمستندات التحقق بدل حذفها
-- مقترح: يُراجع ويُختبر قبل التنفيذ. المسوّدة الأولى في
-- .scratch/02-owner-verification/0005-original-draft.sql، وهذه النسخة تعالج ثلاث ملاحظات عليها.
--
-- ADR-0007 يوجب ثلاثة لم يكن لها مكان في السكيمة:
--   1. موافقة صريحة مسجَّلة بنسختها ووقتها، شرطاً تقنياً لا بنداً في صفحة شروط.
--   2. مستند محفوظ مشفّراً بمغلف: مفتاح لكل مستند مغلَّف بمفتاح رئيسي من مدير الأسرار.
--   3. حدث مسجَّل على كل قراءة: "قراءة مستند بلا حدث مسجَّل عيب أمني لا نقص تسجيل."
--
-- والثلاث تُنفَّذ بالصلاحيات لا بالاتفاق: لا صلاحية مباشرة على الجداول الحسّاسة، والوصول بدوال.
--
-- ما عالجته هذه النسخة:
--   أ. الأثر كان يرجع مع المعاملة. صار الإذن بالقراءة خطوة سابقة لا تُستخدم إلا بعد إيداعها،
--      فحدث الإذن باقٍ ولو رجعت معاملة القراءة. القيد المتبقي موثَّق أدناه بلا ادعاء.
--   ب. الموافقة كانت تُقبل بأي نسخة. صارت مربوطة بالنسخة السارية، وكل مستند يحمل موافقته.
--   ج. السحب لم يكن له موضع. صار جدولاً مُضافاً لا يحذف الموافقة الأصلية.

begin;

-- ═════════════════════ 1. سياسة الاحتفاظ ونسختها السارية ═════════════════════
create table retention_policy (
  version        text        primary key,
  policy_hash    text        not null,
  effective_from timestamptz not null default now(),
  superseded_at  timestamptz
);
-- نسخة سارية واحدة على الأكثر في أي لحظة
create unique index retention_policy_one_current_idx
  on retention_policy ((true)) where superseded_at is null;

create or replace function current_retention_policy() returns text
language sql stable as $$
  select version from retention_policy where superseded_at is null
$$;

alter table retention_policy enable row level security;
alter table retention_policy force  row level security;
-- السياسة نص معلن: تُقرأ للجميع، ولا تُكتب إلا بدور المالك خارج التطبيق
create policy retention_policy_read on retention_policy for select using (true);

-- ═════════════════════ 2. الموافقة وسحبها ═════════════════════
create type consent_kind as enum ('document_retention');

create table consent (
  id             uuid         primary key default gen_random_uuid(),
  user_id        uuid         not null references app_user(id),
  kind           consent_kind not null,
  policy_version text         not null references retention_policy(version),
  granted_at     timestamptz  not null default now()
);
-- الموافقة على نسخة بعينها تُسجَّل مرة. نسخة جديدة من السياسة = موافقة جديدة.
create unique index consent_version_idx on consent (user_id, kind, policy_version);
create index consent_user_idx on consent (user_id, kind);

-- السحب مُضاف لا يُعدِّل: الموافقة الأصلية تبقى كما هي، ويُسجَّل فوقها سحبها.
create table consent_withdrawal (
  id           uuid        primary key default gen_random_uuid(),
  consent_id   uuid        not null unique references consent(id),
  user_id      uuid        not null references app_user(id),
  requested_by uuid        not null references app_user(id),
  withdrawn_at timestamptz not null default now(),
  note         text
);
create index consent_withdrawal_user_idx on consent_withdrawal (user_id, withdrawn_at);

alter table consent            enable row level security;
alter table consent            force  row level security;
alter table consent_withdrawal enable row level security;
alter table consent_withdrawal force  row level security;

create policy consent_read on consent for select
  using (user_id = app_current_user() or app_is_admin());
create policy consent_withdrawal_read on consent_withdrawal for select
  using (user_id = app_current_user() or app_is_admin());

-- الموافقة السارية: على النسخة السارية، وغير مسحوبة
create or replace function active_consent_id(p_user uuid, p_kind consent_kind) returns uuid
language sql stable security definer set search_path = public, pg_temp as $$
  select c.id
  from consent c
  where c.user_id = p_user
    and c.kind = p_kind
    and c.policy_version = current_retention_policy()
    and not exists (select 1 from consent_withdrawal w where w.consent_id = c.id)
  order by c.granted_at desc
  limit 1
$$;

-- ═════════════════════ 3. المستند المحفوظ ═════════════════════
-- الأنواع من "مستند التحقق" في GLOSSARY.md
create type document_kind as enum
  ('national_id_front','national_id_back','ownership_proof','liveness_frame');

create table verification_document (
  id              uuid          primary key default gen_random_uuid(),
  verification_id uuid          not null references verification(id),
  user_id         uuid          not null references app_user(id),
  kind            document_kind not null,
  -- الأساس القانوني لهذا المستند بعينه: الموافقة التي جُمع تحتها، لا آخر موافقة
  consent_id      uuid          not null references consent(id),
  -- المخزن خارج Postgres. لا نص صريح في أي عمود هنا.
  storage_path    text          not null,
  content_hash    text          not null,
  wrapped_key     bytea         not null,  -- مفتاح المستند مغلَّفاً بالمفتاح الرئيسي
  key_ref         text          not null,  -- مُعرِّف المفتاح الرئيسي في مدير الأسرار
  byte_size       integer       not null check (byte_size > 0),
  uploaded_at     timestamptz   not null default now()
);
create index verification_document_verification_idx on verification_document (verification_id);
create index verification_document_user_idx         on verification_document (user_id);
-- نفس الوجه أو نفس البطاقة في حسابين: أقوى إشارة على انتحال صفة المالك (ADR-0007)
create index verification_document_hash_idx         on verification_document (content_hash, kind);

comment on table verification_document is
  'ACCESS: functions only — store_verification_document / authorize_document_read / read_verification_document. '
  'لا صلاحية مباشرة لدور التطبيق: كل قراءة يسبقها إذن مُودَع بأثره (ADR-0007).';

alter table verification_document enable row level security;
-- بلا force بقصد: الدوال security definer وتعمل بهوية المالك.
-- الحدّ هنا ليس RLS بل غياب الصلاحية المباشرة، وهو أقوى — ويفحصه rls_enforcement_problems().

-- ═════════════════════ 4. إذن القراءة: أثرٌ يسبق التسليم ═════════════════════
-- المشكلة التي يعالجها هذا الجدول: دالة تكتب الحدث وتُرجع المستند في معاملة واحدة تعني أن
-- rollback بعد القراءة يمحو الأثر بينما التطبيق استلم المفتاح والمسار فعلاً.
-- الحل: الإذن خطوة أولى، ولا يُستخدم إلا في معاملة لاحقة — فالحدث مُودَع قبل أن يُسلَّم شيء.
create table document_read_grant (
  id          uuid        primary key default gen_random_uuid(),
  document_id uuid        not null references verification_document(id),
  granted_to  uuid        not null references app_user(id),
  as_admin    boolean     not null,
  created_at  timestamptz not null default now(),
  used_at     timestamptz
);
create index document_read_grant_lookup_idx on document_read_grant (granted_to, document_id);

comment on table document_read_grant is
  'ACCESS: functions only — authorize_document_read / read_verification_document.';

alter table document_read_grant enable row level security;

-- ═════════════════════ 5. الدوال: المنفذ الوحيد ═════════════════════

-- لا رفع بلا موافقة سارية. والموافقة تُسجَّل على المستند نفسه.
create or replace function store_verification_document(
  p_verification_id uuid,
  p_kind            document_kind,
  p_storage_path    text,
  p_content_hash    text,
  p_wrapped_key     bytea,
  p_key_ref         text,
  p_byte_size       integer
) returns uuid
language plpgsql security definer set search_path = public, pg_temp as $$
declare
  v_user    uuid := app_current_user();
  v_owner   uuid;
  v_consent uuid;
  v_id      uuid;
begin
  if v_user is null then
    raise exception 'لا هوية مضبوطة على الاتصال';
  end if;

  select user_id into v_owner from verification where id = p_verification_id;
  if v_owner is null then
    raise exception 'سجل تحقق غير موجود';
  end if;
  if v_owner <> v_user then
    raise exception 'لا صلاحية: سجل التحقق لحساب آخر';
  end if;

  v_consent := active_consent_id(v_user, 'document_retention');
  if v_consent is null then
    raise exception 'لا يُقبل رفع مستند بلا موافقة سارية على النسخة الحالية من سياسة الاحتفاظ (ADR-0007)';
  end if;

  insert into verification_document (
    verification_id, user_id, kind, consent_id, storage_path, content_hash,
    wrapped_key, key_ref, byte_size
  ) values (
    p_verification_id, v_user, p_kind, v_consent, p_storage_path, p_content_hash,
    p_wrapped_key, p_key_ref, p_byte_size
  ) returning id into v_id;

  insert into event (type, actor_id, payload)
  values ('document.stored', v_user,
          jsonb_build_object('document_id', v_id, 'kind', p_kind,
                             'consent_id', v_consent,
                             'policy_version', current_retention_policy()));
  return v_id;
end $$;

-- الخطوة الأولى: الصلاحية تُفحص، والحدث يُكتب، ويُصدر إذن لمرة واحدة.
create or replace function authorize_document_read(p_document_id uuid) returns uuid
language plpgsql security definer set search_path = public, pg_temp as $$
declare
  v_user     uuid := app_current_user();
  v_owner    uuid;
  v_as_admin boolean;
  v_grant    uuid;
begin
  if v_user is null then
    raise exception 'لا هوية مضبوطة على الاتصال';
  end if;

  select user_id into v_owner from verification_document where id = p_document_id;
  if v_owner is null then
    raise exception 'مستند غير موجود';
  end if;

  v_as_admin := (v_owner <> v_user);
  if v_as_admin and not app_is_admin() then
    raise exception 'لا صلاحية لقراءة هذا المستند';
  end if;

  insert into event (type, actor_id, payload)
  values ('document.read_authorized', v_user,
          jsonb_build_object('document_id', p_document_id, 'as_admin', v_as_admin));

  insert into document_read_grant (document_id, granted_to, as_admin)
  values (p_document_id, v_user, v_as_admin)
  returning id into v_grant;

  return v_grant;
end $$;

-- الخطوة الثانية: لا تُسلِّم شيئاً إلا بإذن أُنشئ في معاملة سابقة واستُهلك هنا.
create or replace function read_verification_document(p_document_id uuid, p_grant uuid)
returns table (
  id uuid, kind document_kind, storage_path text,
  content_hash text, wrapped_key bytea, key_ref text
)
language plpgsql security definer set search_path = public, pg_temp as $$
declare
  v_user    uuid := app_current_user();
  v_created timestamptz;
  v_used    timestamptz;
begin
  if v_user is null then
    raise exception 'لا هوية مضبوطة على الاتصال';
  end if;

  select g.created_at, g.used_at into v_created, v_used
  from document_read_grant g
  where g.id = p_grant and g.document_id = p_document_id and g.granted_to = v_user;

  if v_created is null then
    raise exception 'إذن قراءة غير موجود أو لا يطابق المستند وصاحب الطلب';
  end if;
  if v_used is not null then
    raise exception 'إذن القراءة استُهلك: يلزم إذن جديد بأثره';
  end if;
  -- now() هو وقت بداية المعاملة. إذنٌ أُنشئ في هذه المعاملة نفسها يحمل created_at = now()،
  -- فيُرفض: لو قُبل، لرجع حدث الإذن مع rollback بينما التطبيق استلم المفتاح.
  if v_created >= now() then
    raise exception 'إذن القراءة أُنشئ في هذه المعاملة: يلزم إيداعه أولاً ليبقى أثره بعد أي rollback';
  end if;
  -- نافذة صلاحية قصيرة؛ القيمة تُضبط عند الإطلاق
  if clock_timestamp() - v_created > interval '5 minutes' then
    raise exception 'إذن القراءة انتهت صلاحيته';
  end if;

  update document_read_grant set used_at = clock_timestamp() where document_read_grant.id = p_grant;

  return query
    select d.id, d.kind, d.storage_path, d.content_hash, d.wrapped_key, d.key_ref
    from verification_document d where d.id = p_document_id;
end $$;

-- السحب: يُسجَّل ولا يحذف الموافقة، ويمنع الرفع المستقبلي بأثره.
create or replace function withdraw_consent(p_consent_id uuid, p_note text default null) returns uuid
language plpgsql security definer set search_path = public, pg_temp as $$
declare
  v_user  uuid := app_current_user();
  v_owner uuid;
  v_ver   text;
  v_id    uuid;
begin
  if v_user is null then
    raise exception 'لا هوية مضبوطة على الاتصال';
  end if;

  select c.user_id, c.policy_version into v_owner, v_ver from consent c where c.id = p_consent_id;
  if v_owner is null then
    raise exception 'موافقة غير موجودة';
  end if;
  if v_owner <> v_user and not app_is_admin() then
    raise exception 'لا صلاحية لسحب موافقة حساب آخر';
  end if;

  insert into consent_withdrawal (consent_id, user_id, requested_by, note)
  values (p_consent_id, v_owner, v_user, p_note)
  returning id into v_id;

  insert into event (type, actor_id, payload)
  values ('consent.withdrawn', v_user,
          jsonb_build_object('consent_id', p_consent_id, 'subject_id', v_owner,
                             'policy_version', v_ver));
  return v_id;
end $$;

-- ═════════════════════ 6. الصلاحيات ═════════════════════
-- لا صلاحية مباشرة على الجداول الحسّاسة. الدوال هي المنفذ الوحيد.
revoke all on verification_document from akar_app;
revoke all on document_read_grant   from akar_app;
revoke all on consent_withdrawal    from akar_app;
revoke all on retention_policy      from akar_app;

grant select         on retention_policy    to akar_app;
grant select, insert on consent             to akar_app;
grant select         on consent_withdrawal  to akar_app;

grant execute on function current_retention_policy()                  to akar_app;
grant execute on function active_consent_id(uuid, consent_kind)       to akar_app;
grant execute on function store_verification_document(uuid, document_kind, text, text, bytea, text, integer) to akar_app;
grant execute on function authorize_document_read(uuid)               to akar_app;
grant execute on function read_verification_document(uuid, uuid)      to akar_app;
grant execute on function withdraw_consent(uuid, text)                to akar_app;

-- ═════════════════════ 7. الفاحص يراعي الاستثناء المُوثَّق ═════════════════════
-- جدول معلَّق عليه 'ACCESS: functions only' يُستثنى من فحص force وفحص "بلا سياسة"،
-- ويُفحص بدلاً منه أن دور التطبيق لا يملك عليه أي صلاحية مباشرة.
create or replace function rls_enforcement_problems()
returns table (problem text)
language sql stable as $$
  select 'الدور ' || rolname || ' يتجاوز RLS (superuser أو bypassrls)'
  from pg_roles where rolname = 'akar_app' and (rolsuper or rolbypassrls)

  union all
  select 'الدور akar_app يملك الجدول ' || c.relname
  from pg_class c join pg_roles r on r.oid = c.relowner
  where r.rolname = 'akar_app' and c.relkind = 'r'

  union all
  select 'الجدول ' || c.relname || ' بلا RLS مُفعَّل'
  from pg_class c join pg_namespace n on n.oid = c.relnamespace
  where n.nspname = 'public' and c.relkind = 'r'
    and c.relname not like 'spatial_ref_sys%'
    and not c.relrowsecurity

  union all
  select 'الجدول ' || c.relname || ' بلا force row level security'
  from pg_class c join pg_namespace n on n.oid = c.relnamespace
  where n.nspname = 'public' and c.relkind = 'r'
    and c.relrowsecurity and not c.relforcerowsecurity
    and coalesce(obj_description(c.oid, 'pg_class'), '') not like '%ACCESS: functions only%'

  union all
  select 'الجدول ' || c.relname || ' موثَّق "functions only" لكن akar_app يملك '
         || g.privilege_type || ' مباشرة عليه'
  from pg_class c
  join pg_namespace n on n.oid = c.relnamespace
  join information_schema.role_table_grants g
    on g.table_name = c.relname and g.table_schema = n.nspname
  where n.nspname = 'public' and c.relkind = 'r' and g.grantee = 'akar_app'
    and coalesce(obj_description(c.oid, 'pg_class'), '') like '%ACCESS: functions only%'

  union all
  select 'الجدول ' || c.relname || ' بـ RLS مُفعَّل وبلا سياسة'
  from pg_class c join pg_namespace n on n.oid = c.relnamespace
  where n.nspname = 'public' and c.relkind = 'r' and c.relrowsecurity
    and coalesce(obj_description(c.oid, 'pg_class'), '') not like '%ACCESS: functions only%'
    and not exists (select 1 from pg_policy p where p.polrelid = c.oid)

  union all
  select 'الدور akar_app يملك delete على ' || table_name
  from information_schema.role_table_grants
  where grantee = 'akar_app' and privilege_type = 'DELETE'

  union all
  select 'الدور akar_app يملك update على event'
  from information_schema.role_table_grants
  where grantee = 'akar_app' and table_name = 'event' and privilege_type = 'UPDATE';
$$;

grant execute on function rls_enforcement_problems() to akar_app;

commit;
