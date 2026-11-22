-- 0003_schema_gaps.sql — إكمال نواقص السكيمة
-- مقترح: يُراجع قبل التنفيذ. يغطي سبعة نواقص رُصدت بمراجعة 0001/0002 مقابل docs/mvp.md والمسرد.
-- ينفّذ ما التزم به ADR-0005 (قرار 1: السكيمة في SQL لا في هجرات Django) و(قرار 3: RLS نافذ لا معلَن).

begin;

-- ═════════════════════ 1. طلبات رمز التحقق ═════════════════════
-- لم يكن في السكيمة مكان لطلب الرمز قبل نجاحه. لا يشير إلى app_user لأن
-- الحساب لا يُنشأ إلا بعد نجاح الرمز (سبك التسجيل: وجود الصف يعني رقماً موثّقاً).
-- يُخزَّن أثر الرمز لا الرمز، كما يُخزَّن أثر دليل الملكية لا الدليل (ADR-0004).

create table phone_challenge (
  id            uuid        primary key default gen_random_uuid(),
  phone         text        not null,
  code_hash     text        not null,
  device_hash   text,
  attempts      smallint    not null default 0 check (attempts >= 0),
  expires_at    timestamptz not null,
  consumed_at   timestamptz,
  created_at    timestamptz not null default now()
);
-- الطلب القائم الوحيد لكل رقم: يمنع تعدد الرموز الصالحة في وقت واحد
create unique index phone_challenge_open_idx
  on phone_challenge (phone) where consumed_at is null;
create index phone_challenge_expiry_idx on phone_challenge (expires_at)
  where consumed_at is null;
create index phone_challenge_device_idx on phone_challenge (device_hash, created_at);

-- ═════════════════════ 2. رموز الإشعارات ═════════════════════
-- mvp.md بند 5 يشترط إشعارات على المحادثة، ولم يكن لها مكان.
-- device_binding يحمل بصمة الجهاز للتحقيق، لا رمز إشعار قابلاً للتغيّر.

create table push_token (
  id          uuid        primary key default gen_random_uuid(),
  user_id     uuid        not null references app_user(id),
  device_hash text        not null,
  platform    text        not null check (platform in ('android','ios')),
  token       text        not null,
  is_active   boolean     not null default true,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  unique (user_id, device_hash, platform)
);
create index push_token_user_idx on push_token (user_id) where is_active;

-- ═════════════════════ 3. إيقاف الإعلان إدارياً ═════════════════════
-- mvp.md بند 7 يشترط "إيقاف إعلان"، و listing_status لا يفرّق إلغاء المالك
-- من إيقاف الإدارة. الفرق جوهري: الأول حق المالك، والثاني إجراء ضد انتحال.

alter type listing_status add value if not exists 'suspended';

-- ═════════════════════ 4. أثر الإجراء الإداري ═════════════════════
-- verification.reviewed_by و payment.confirmed_by موجودان، أما الحظر والإيقاف
-- وحلّ البلاغ فبلا فاعل ولا وقت. في منتج قائم على مواجهة الانتحال، إجراء إداري
-- بلا أثر هو الثغرة التي لا تُراجَع.

alter table app_user
  add column if not exists blocked_by uuid references app_user(id),
  add column if not exists blocked_at timestamptz;

alter table listing
  add column if not exists suspended_by     uuid references app_user(id),
  add column if not exists suspended_at     timestamptz,
  add column if not exists suspension_reason text;

alter table report
  add column if not exists resolved_by uuid references app_user(id),
  add column if not exists resolution  text;

-- الحظر لا يُسجَّل بلا سبب ولا فاعل
alter table app_user
  add constraint app_user_block_recorded check (
    is_blocked = false or (blocked_reason is not null and blocked_by is not null)
  );

-- ═════════════════════ 5. مفتاح ناقص على سجل التحقق ═════════════════════
-- verification.property_id كان بلا مرجع، وحده بين كل المفاتيح. يبقى قابلاً
-- للفراغ لأن المالك يوثّق هويته قبل إنشاء الوحدة، لكن القيمة الموجودة تلزمها وحدة.

alter table verification
  add constraint verification_property_fk
  foreign key (property_id) references property(id);

-- ═════════════════════ 6. سلامة تاريخ السعر ═════════════════════
-- replaces_id هو ما يبني "تاريخ السعر" — الدليل الذي يكشف تضخيم السعر (المسرد).
-- إشارة إلى إعلان وحدة أخرى تفسد الدليل في صمت، ولا يمنعها قيد عمود.

create or replace function listing_replaces_same_property() returns trigger
language plpgsql as $$
begin
  if new.replaces_id is not null then
    if not exists (
      select 1 from listing prev
      where prev.id = new.replaces_id and prev.property_id = new.property_id
    ) then
      raise exception 'الإعلان البديل يجب أن يكون لنفس الوحدة: تاريخ السعر لا يعبر وحدتين';
    end if;
  end if;
  return new;
end $$;

create trigger listing_replaces_same_property_trg
  before insert or update of replaces_id on listing
  for each row execute function listing_replaces_same_property();

-- ═════════════════════ 7. إنفاذ RLS ═════════════════════
-- ADR-0005 قرار 3: RLS لا يُطبَّق على مالك الجدول ولا على دور بـ BYPASSRLS.
-- بغير force، بقاء الحدّ معتمد كلياً على أن دور الاتصال ليس المالك.

-- 7.أ — تحصين app_is_admin()
-- اختُبر على PG16: لا استدعاء دائري هنا خلافاً لما كان متوقعاً. security definer تصريح بالنية
-- (الدالة تقرأ app_user بمعزل عن سياسات القارئ) وتحصين ضد تغيّر السياسات لاحقاً، لا إصلاح عيب.
create or replace function app_is_admin() returns boolean
language sql stable security definer set search_path = public, pg_temp as $$
  select coalesce((select is_admin from app_user where id = app_current_user()), false)
$$;

-- 7.ب — الجدولان اللذان كانا بلا RLS
alter table device_binding   enable row level security;
alter table push_token       enable row level security;
alter table phone_challenge  enable row level security;
alter table event            enable row level security;

create policy device_binding_read on device_binding for select
  using (user_id = app_current_user() or app_is_admin());

create policy push_token_own on push_token for all
  using (user_id = app_current_user()) with check (user_id = app_current_user());

-- طلب الرمز سابق للهوية: لا مستخدم بعد، فلا سياسة تُبنى على app.user_id.
-- تقرأه خدمة الهوية وحدها، بضبط app.service كما تضبط الطبقة الوسيطة app.user_id.
create policy phone_challenge_auth_service on phone_challenge for all
  using (current_setting('app.service', true) = 'auth')
  with check (current_setting('app.service', true) = 'auth');

-- الأحداث تُكتب دائماً وتُقرأ للإدارة. التعديل والحذف ممنوعان بـ trigger في 0001.
create policy event_insert on event for insert with check (true);
create policy event_read   on event for select using (app_is_admin());

-- 7.ج — إنفاذ على المالك أيضاً
alter table app_user        force row level security;
alter table device_binding  force row level security;
alter table push_token      force row level security;
alter table phone_challenge force row level security;
alter table property        force row level security;
alter table listing         force row level security;
alter table listing_photo   force row level security;
alter table verification    force row level security;
alter table conversation    force row level security;
alter table message         force row level security;
alter table payment         force row level security;
alter table report          force row level security;
alter table event           force row level security;

commit;
