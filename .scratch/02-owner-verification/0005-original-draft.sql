-- 0005_document_retention.sql — تنفيذ ADR-0007: الاحتفاظ بمستندات التحقق بدل حذفها
-- مقترح: يُراجع قبل التنفيذ.
--
-- ADR-0007 يوجب ثلاثة لم يكن لها مكان في السكيمة:
--   1. موافقة صريحة مسجَّلة بنسختها ووقتها، شرطاً تقنياً لا بنداً في صفحة شروط.
--   2. مستند محفوظ مشفّراً بمغلف: مفتاح لكل مستند مغلَّف بمفتاح رئيسي من مدير الأسرار.
--   3. حدث مسجَّل على كل قراءة. "قراءة مستند بلا حدث مسجَّل عيب أمني لا نقص تسجيل."
--
-- البند 3 يُنفَّذ بالصلاحيات لا بالاتفاق: لا صلاحية مباشرة على الجدول، والوصول عبر دالتين فقط.

begin;

-- ═════════════ 1. الموافقة ═════════════
create type consent_kind as enum ('document_retention');

create table consent (
  id             uuid         primary key default gen_random_uuid(),
  user_id        uuid         not null references app_user(id),
  kind           consent_kind not null,
  policy_version text         not null,
  policy_hash    text         not null,
  granted_at     timestamptz  not null default now()
);
-- الموافقة على نسخة بعينها تُسجَّل مرة. نسخة جديدة من السياسة = موافقة جديدة.
create unique index consent_version_idx on consent (user_id, kind, policy_version);
create index consent_user_idx on consent (user_id, kind);

alter table consent enable row level security;
alter table consent force row level security;
create policy consent_own on consent for select
  using (user_id = app_current_user() or app_is_admin());
create policy consent_grant on consent for insert
  with check (user_id = app_current_user());

-- ═════════════ 2. المستند المحفوظ ═════════════
-- الأنواع من "مستند التحقق" في GLOSSARY.md: وجه البطاقة وظهرها، دليل الملكية، إطار التحقق الحيّ
create type document_kind as enum
  ('national_id_front','national_id_back','ownership_proof','liveness_frame');

create table verification_document (
  id              uuid          primary key default gen_random_uuid(),
  verification_id uuid          not null references verification(id),
  user_id         uuid          not null references app_user(id),
  kind            document_kind not null,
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
  'ACCESS: functions only — store_verification_document / read_verification_document. '
  'لا صلاحية مباشرة لدور التطبيق: كل قراءة تكتب حدثاً (ADR-0007).';

alter table verification_document enable row level security;
-- بلا force بقصد: الدالتان security definer وتعملان بهوية المالك.
-- الحدّ هنا ليس RLS بل غياب الصلاحية المباشرة، وهو أقوى.

-- لا رفع بلا موافقة مسجَّلة: "الموافقة شرط تقني لا بند في صفحة شروط"
create or replace function document_requires_consent() returns trigger
language plpgsql as $$
begin
  if not exists (
    select 1 from consent c
    where c.user_id = new.user_id and c.kind = 'document_retention'
  ) then
    raise exception 'لا يُقبل رفع مستند بلا موافقة صريحة مسجَّلة على الاحتفاظ (ADR-0007)';
  end if;
  return new;
end $$;

create trigger verification_document_consent_trg
  before insert on verification_document
  for each row execute function document_requires_consent();

-- ═════════════ 3. الوصول عبر دالتين فقط ═════════════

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
  v_user uuid := app_current_user();
  v_owner uuid;
  v_id uuid;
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

  insert into verification_document (
    verification_id, user_id, kind, storage_path, content_hash,
    wrapped_key, key_ref, byte_size
  ) values (
    p_verification_id, v_user, p_kind, p_storage_path, p_content_hash,
    p_wrapped_key, p_key_ref, p_byte_size
  ) returning id into v_id;

  insert into event (type, actor_id, payload)
  values ('document.stored', v_user,
          jsonb_build_object('document_id', v_id, 'kind', p_kind));
  return v_id;
end $$;

-- القراءة تكتب الحدث قبل أن تُرجع شيئاً. لا مسار يقرأ بلا أثر.
create or replace function read_verification_document(p_id uuid)
returns table (
  id uuid, kind document_kind, storage_path text,
  content_hash text, wrapped_key bytea, key_ref text
)
language plpgsql security definer set search_path = public, pg_temp as $$
declare
  v_user  uuid := app_current_user();
  v_owner uuid;
begin
  if v_user is null then
    raise exception 'لا هوية مضبوطة على الاتصال';
  end if;

  select d.user_id into v_owner from verification_document d where d.id = p_id;
  if v_owner is null then
    raise exception 'مستند غير موجود';
  end if;
  if v_owner <> v_user and not app_is_admin() then
    raise exception 'لا صلاحية لقراءة هذا المستند';
  end if;

  insert into event (type, actor_id, payload)
  values ('document.read', v_user,
          jsonb_build_object('document_id', p_id, 'as_admin', v_owner <> v_user));

  return query
    select d.id, d.kind, d.storage_path, d.content_hash, d.wrapped_key, d.key_ref
    from verification_document d where d.id = p_id;
end $$;

-- لا صلاحية مباشرة على الجدول. الدالتان هما المنفذ الوحيد.
revoke all on verification_document from akar_app;
grant select, insert on consent to akar_app;
grant execute on function store_verification_document(uuid, document_kind, text, text, bytea, text, integer) to akar_app;
grant execute on function read_verification_document(uuid) to akar_app;

-- ═════════════ 4. الفاحص يراعي الاستثناء المُوثَّق ═════════════
-- جدول معلَّق عليه 'ACCESS: functions only' يُستثنى من فحص force، ويُفحص بدلاً منه
-- أن دور التطبيق لا يملك عليه أي صلاحية مباشرة.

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
  -- force مطلوب، إلا على جدول موثَّق أن الوصول إليه بالدوال فقط
  select 'الجدول ' || c.relname || ' بلا force row level security'
  from pg_class c join pg_namespace n on n.oid = c.relnamespace
  where n.nspname = 'public' and c.relkind = 'r'
    and c.relrowsecurity and not c.relforcerowsecurity
    and coalesce(obj_description(c.oid, 'pg_class'), '') not like '%ACCESS: functions only%'

  union all
  -- وفي مقابل ذلك الاستثناء: صلاحية مباشرة واحدة تُبطل الترتيب كله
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
