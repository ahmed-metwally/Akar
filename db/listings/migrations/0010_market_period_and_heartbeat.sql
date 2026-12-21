-- 0010_market_period_and_heartbeat.sql — الفترةُ السوقية، والنبضة، وانتقالاتُ الحالة
--
-- المرجع: تذكرة ١٠/٠٩ · `spec.md` سطر ٥٨٣–٥٨٧ و٧١٧ و١٠٢٨ · `SYSTEM.md` §٢ و§٥.
--
-- تُكمل `0009`: هناك الحالاتُ، وهنا ما يُحرّكها. و**لا تحديثَ مباشراً للحالة**
-- (§ت-٤): منحةُ `update` على الجدول تستثني `status` أصلاً، فالانتقالُ لا يقع
-- إلا من هذه الدوالّ.

begin;

-- ═══════════════ ١ · الفترةُ السوقية ═══════════════
-- **سلسلةُ فتراتٍ لا حقلان** (التذكرة حرفياً). وحقلا «عُرض في» و«خرج في» على
-- العقار يحفظان آخرَ مرةٍ فقط: عقارٌ عُرض ثلاث مرّاتٍ خلال سنتين يبدو معروضاً
-- مرةً واحدة، ومتوسطُ مدة البقاء في السوق — وهو من أهمّ ما تقيسه المنصة —
-- يُحسَب على ثلثِ البيانات.
--
-- **ولكلِّ (عقار، غرض) فترةٌ مفتوحةٌ واحدة لا لكلِّ عقار.** التذكرةُ تقول
-- «`property` FK» ولا تذكر الغرض، لكن `listing_one_active_idx` يسمح بإعلانِ
-- بيعٍ وإعلانِ إيجارٍ منشورين على الوحدة نفسِها في آنٍ واحد — ففترةٌ واحدةٌ
-- للعقار لا تَسَعُهما، وأيُّهما أُغلق أغلق الآخر معه.
create table if not exists listings.market_period (
  id          uuid primary key default gen_random_uuid(),
  property_id uuid not null,
  purpose     listing_purpose not null,
  listing_id  uuid references listings.listing(id),
  started_at  timestamptz not null default now(),
  ended_at    timestamptz,
  end_reason  listings.archive_reason,

  constraint market_period_in_order
    check (ended_at is null or ended_at >= started_at),
  -- **المُغلَقةُ لها سببٌ والمفتوحةُ بلا سبب** — تكافؤٌ في الاتجاهين، كالأرشفة.
  constraint market_period_closed_has_reason
    check ((ended_at is null) = (end_reason is null))
);

-- `property_id` بلا مفتاحٍ أجنبي: العقارُ في `catalog` ولا FK عبر الحدّ
-- (MELK-0022) — كما `listings.listing.property_id` نفسِه.
create unique index if not exists market_period_one_open_idx
  on listings.market_period (property_id, purpose) where ended_at is null;
create index if not exists market_period_property_idx
  on listings.market_period (property_id, started_at desc);

comment on table listings.market_period is
  'فترةُ بقاء وحدةٍ في السوق لغرضٍ بعينه: تُفتح عند النشر وتُغلق عند الأرشفة. '
  'سلسلةٌ لا حقلان — فالعقارُ يُعرض ويخرج ويعود.';

alter table listings.market_period enable row level security;
alter table listings.market_period force row level security;
-- القراءةُ كقراءة حدث السعر: ما كان على إعلانٍ منشورٍ أو على إعلانِ صاحبه.
drop policy if exists market_period_read on listings.market_period;
create policy market_period_read on listings.market_period for select
  using (exists (
    select 1 from listings.listing l
     where l.property_id = market_period.property_id
       and (l.status = 'published' or l.owner_id = app_current_user()))
    or app_is_admin());
grant select on listings.market_period to akar_listings;
-- **ولا منحةَ كتابةٍ لدور الخدمة**: تُكتب من الدوالّ وحدَها (security definer).

-- ═══════════════ ٢ · النبضة ═══════════════
-- «لسه معروض؟» كلَّ ثلاثين يوماً (قصة ٨٢). و**الردُّ أرخصُ إشارةٍ على واقعية
-- السوق** (قصة ٨٦): إعلانٌ لا يردّ صاحبُه عليه إعلانٌ ميّتٌ يُفسد كلَّ متوسط.
do $$ begin
  create type listings.heartbeat_reply as enum
    ('still_listed', 'sold', 'withdrawn', 'no_reply');
exception when duplicate_object then null; end $$;

comment on type listings.heartbeat_reply is
  'ردُّ النبضة: still_listed «لسه معروض» · sold «اتباعت» · withdrawn «سحبتها» '
  '· no_reply «بلا رد» تكتبها المهمةُ عند إغلاق النافذة.';

create table if not exists listings.heartbeat_ping (
  id         uuid primary key default gen_random_uuid(),
  listing_id uuid not null references listings.listing(id),
  sent_at    timestamptz not null default now(),
  -- **فارغٌ يعني «النافذةُ مفتوحةٌ ولم يُجَب بعد»**، و`no_reply` تعني «أُغلقت
  -- ولم يُجَب». والخلطُ بينهما يجعل نبضةَ اليوم تبدو متجاهَلة.
  reply      listings.heartbeat_reply,
  replied_at timestamptz,

  constraint heartbeat_reply_has_time check ((reply is null) = (replied_at is null))
);

create index if not exists heartbeat_listing_idx
  on listings.heartbeat_ping (listing_id, sent_at desc);
-- **نبضةٌ واحدةٌ لكل نافذةٍ مفتوحة** (§ت-٥: «تشغيلتان على نفس النافذة ⇒ نبضةٌ
-- واحدة»). والمهمةُ المجدولةُ تُعاد تشغيلاً بطبعها.
create unique index if not exists heartbeat_one_open_idx
  on listings.heartbeat_ping (listing_id) where reply is null;

comment on table listings.heartbeat_ping is
  'صفٌّ لكل نبضةٍ أُرسلت: الإعلانُ والوقتُ والرد. append-only إلا قفلةَ الردّ.';

alter table listings.heartbeat_ping enable row level security;
alter table listings.heartbeat_ping force row level security;
drop policy if exists heartbeat_read on listings.heartbeat_ping;
create policy heartbeat_read on listings.heartbeat_ping for select
  using (exists (
    select 1 from listings.listing l
     where l.id = heartbeat_ping.listing_id
       and l.owner_id = app_current_user())
    or app_is_admin());
grant select on listings.heartbeat_ping to akar_listings;

-- **قفلةٌ في اتجاهٍ واحد**: الردُّ يُكتب مرةً ثم لا يُبدَّل ولا يُمحى. ولولاها
-- لكان «اتباعت» قابلاً للتحويل إلى «لسه معروض» بعد أن بُنيت عليه الأرشفةُ
-- والمؤشر — فيُصحَّح الرقمُ بأثرٍ رجعيٍّ بلا أثر.
create or replace function listings.heartbeat_reply_is_latched()
returns trigger language plpgsql as $$
begin
  if tg_op = 'DELETE' then
    raise exception 'النبضةُ لا تُحذف: هي سجلٌّ لما سُئل وما أُجيب.';
  end if;
  if old.reply is not null then
    raise exception 'ردُّ النبضة مكتوبٌ بالفعل (%): لا يُبدَّل.', old.reply;
  end if;
  if new.listing_id is distinct from old.listing_id
     or new.sent_at is distinct from old.sent_at then
    raise exception 'لا يُعدَّل من النبضة إلا الردُّ وزمنُه.';
  end if;
  return new;
end $$;

drop trigger if exists heartbeat_latch on listings.heartbeat_ping;
create trigger heartbeat_latch before update or delete on listings.heartbeat_ping
  for each row execute function listings.heartbeat_reply_is_latched();

-- ═══════════════ ٣ · انتقالاتُ الحالة ═══════════════
-- كلُّها على نسق `publish_listing`: قفلٌ أولاً، فإيدمبوتنسيّةٌ، فشروطٌ، فحدث.

-- ── مسوّدة ← قيد المراجعة
create or replace function listings.submit_for_review(p_listing uuid)
returns listings.listing
language plpgsql security definer set search_path = listings, public, pg_temp as $$
declare v_row listings.listing;
begin
  select * into v_row from listings.listing where id = p_listing for update;
  if not found then raise exception 'لا إعلانَ بهذا المعرّف: %', p_listing; end if;
  if v_row.status = 'under_review' then return v_row; end if;
  if v_row.status <> 'draft' then
    raise exception 'لا تُرفع للمراجعة إلا المسوّدة. الحالة: %', v_row.status;
  end if;
  update listings.listing set status = 'under_review'
   where id = p_listing returning * into v_row;
  insert into listings.listing_event (listing_id, type, payload)
  values (p_listing, 'listing.submitted', jsonb_build_object('at', now()));
  return v_row;
end $$;

-- ── قيد المراجعة ← مرفوض (نهائي)
create or replace function listings.reject_listing(p_listing uuid, p_note text)
returns listings.listing
language plpgsql security definer set search_path = listings, public, pg_temp as $$
declare v_row listings.listing;
begin
  if coalesce(btrim(p_note), '') = '' then
    -- **الرفضُ بسببٍ مكتوبٍ دائماً**، كقرار الدليل في `verification`.
    raise exception 'الرفضُ لا يكون بغير سببٍ مكتوب.';
  end if;
  select * into v_row from listings.listing where id = p_listing for update;
  if not found then raise exception 'لا إعلانَ بهذا المعرّف: %', p_listing; end if;
  if v_row.status = 'rejected' then return v_row; end if;
  if v_row.status <> 'under_review' then
    raise exception 'لا يُرفض إلا ما هو قيدُ المراجعة. الحالة: %', v_row.status;
  end if;
  update listings.listing set status = 'rejected', ended_at = now()
   where id = p_listing returning * into v_row;
  insert into listings.listing_event (listing_id, type, payload)
  values (p_listing, 'listing.rejected', jsonb_build_object('note', p_note));
  return v_row;
end $$;

-- ── منشور ⇄ متخفٍّ
create or replace function listings.hide_listing(p_listing uuid, p_ignored boolean default false)
returns listings.listing
language plpgsql security definer set search_path = listings, public, pg_temp as $$
declare v_row listings.listing;
begin
  select * into v_row from listings.listing where id = p_listing for update;
  if not found then raise exception 'لا إعلانَ بهذا المعرّف: %', p_listing; end if;
  if v_row.status = 'hidden' then return v_row; end if;
  if v_row.status <> 'published' then
    raise exception 'لا يتخفّى إلا المنشور. الحالة: %', v_row.status;
  end if;
  update listings.listing set status = 'hidden'
   where id = p_listing returning * into v_row;
  -- **التجاهلُ يُخفي ولا يُؤرشف** (`spec.md` سطر ١٠٢٨)، وله حدثُه المستقلّ:
  -- «لم يردّ» ليس «سحبها»، والخلطُ بينهما يُفسد مؤشرَ الواقعية.
  insert into listings.listing_event (listing_id, type, payload)
  values (p_listing,
          case when p_ignored then 'listing.heartbeat_ignored' else 'listing.hidden' end,
          jsonb_build_object('at', now()));
  return v_row;
end $$;

create or replace function listings.unhide_listing(p_listing uuid)
returns listings.listing
language plpgsql security definer set search_path = listings, public, pg_temp as $$
declare v_row listings.listing;
begin
  select * into v_row from listings.listing where id = p_listing for update;
  if not found then raise exception 'لا إعلانَ بهذا المعرّف: %', p_listing; end if;
  if v_row.status = 'published' then return v_row; end if;
  if v_row.status <> 'hidden' then
    raise exception 'لا يعود إلا المتخفّي. الحالة: %', v_row.status;
  end if;
  -- **الرجوعُ يُعيد فحصَ «إعلانٌ منشورٌ واحد»**: المتخفّي خارجُ الفهرس الفريد
  -- عمداً، فقد نُشر غيرُه على الوحدة نفسِها أثناء تخفّيه.
  if exists (
    select 1 from listings.listing
     where property_id = v_row.property_id and purpose = v_row.purpose
       and status = 'published' and id <> p_listing
  ) then
    raise exception 'للعقار إعلانٌ منشورٌ بنفس الغرض الآن. أنهِ القائمَ أولاً.';
  end if;
  update listings.listing set status = 'published'
   where id = p_listing returning * into v_row;
  insert into listings.listing_event (listing_id, type, payload)
  values (p_listing, 'listing.unhidden', jsonb_build_object('at', now()));
  return v_row;
end $$;

-- ── منشور | متخفٍّ ← مؤرشف (نهائي)
create or replace function listings.archive_listing(
  p_listing uuid, p_reason listings.archive_reason)
returns listings.listing
language plpgsql security definer set search_path = listings, public, pg_temp as $$
declare v_row listings.listing;
begin
  select * into v_row from listings.listing where id = p_listing for update;
  if not found then raise exception 'لا إعلانَ بهذا المعرّف: %', p_listing; end if;
  if v_row.status = 'archived' then return v_row; end if;
  if v_row.status not in ('published', 'hidden') then
    raise exception 'لا يُؤرشف إلا المنشورُ أو المتخفّي. الحالة: %', v_row.status;
  end if;
  update listings.listing
     set status = 'archived', archive_reason = p_reason, ended_at = now()
   where id = p_listing returning * into v_row;

  -- وتُغلق الفترةُ السوقية بنفس السبب — فمتوسطُ البقاء يُقاس على ما انتهى.
  update listings.market_period
     set ended_at = now(), end_reason = p_reason
   where property_id = v_row.property_id and purpose = v_row.purpose
     and ended_at is null;

  insert into listings.listing_event (listing_id, type, payload)
  values (p_listing, 'listing.archived', jsonb_build_object('reason', p_reason));
  return v_row;
end $$;

-- ── فتحُ الفترة السوقية عند النشر
-- **تُستدعى من `publish_listing`** (تُعدَّل أدناه): النشرُ هو لحظةُ دخول
-- الوحدةِ السوقَ، ولا موضعَ آخرَ يعرفها.
create or replace function listings.open_market_period(p_listing uuid)
returns void
language plpgsql security definer set search_path = listings, public, pg_temp as $$
declare v_row listings.listing;
begin
  select * into v_row from listings.listing where id = p_listing;
  insert into listings.market_period (property_id, purpose, listing_id)
  select v_row.property_id, v_row.purpose, v_row.id
   where not exists (
     select 1 from listings.market_period
      where property_id = v_row.property_id and purpose = v_row.purpose
        and ended_at is null);
end $$;

-- ── النبضةُ وردُّها
create or replace function listings.send_heartbeat(p_listing uuid)
returns listings.heartbeat_ping
language plpgsql security definer set search_path = listings, public, pg_temp as $$
declare v_ping listings.heartbeat_ping; v_status listings.listing_status;
begin
  select status into v_status from listings.listing where id = p_listing for update;
  if not found then raise exception 'لا إعلانَ بهذا المعرّف: %', p_listing; end if;
  if v_status not in ('published', 'hidden') then
    raise exception 'لا نبضةَ إلا على منشورٍ أو متخفٍّ. الحالة: %', v_status;
  end if;
  -- نافذةٌ مفتوحةٌ بالفعل ⇒ هي النبضة. تشغيلتان على نفس النافذة لا تُرسلان مرتين.
  select * into v_ping from listings.heartbeat_ping
   where listing_id = p_listing and reply is null;
  if found then return v_ping; end if;
  insert into listings.heartbeat_ping (listing_id)
  values (p_listing) returning * into v_ping;
  return v_ping;
end $$;

create or replace function listings.answer_heartbeat(
  p_ping uuid, p_reply listings.heartbeat_reply)
returns listings.heartbeat_ping
language plpgsql security definer set search_path = listings, public, pg_temp as $$
declare v_ping listings.heartbeat_ping;
begin
  select * into v_ping from listings.heartbeat_ping where id = p_ping for update;
  if not found then raise exception 'لا نبضةَ بهذا المعرّف: %', p_ping; end if;
  if v_ping.reply is not null then
    raise exception 'هذه النبضةُ أُجيبت بالفعل (%).', v_ping.reply;
  end if;

  update listings.heartbeat_ping
     set reply = p_reply, replied_at = now()
   where id = p_ping returning * into v_ping;

  -- **وأثرُ الردّ على الحالة هنا لا في التطبيق**: ردٌّ يُسجَّل بلا أثرٍ يترك
  -- إعلاناً «اتباع» معروضاً.
  if p_reply = 'sold' then
    perform listings.archive_listing(v_ping.listing_id, 'sold');
  elsif p_reply = 'withdrawn' then
    perform listings.archive_listing(v_ping.listing_id, 'withdrawn');
  elsif p_reply = 'no_reply' then
    perform listings.hide_listing(v_ping.listing_id, true);
  end if;
  return v_ping;
end $$;

-- ── وفتحُ الفترة يقع على المحفِّز لا على نداءٍ داخل `publish_listing`
-- **كي يلتقط كلَّ طريقٍ إلى النشر لا طريقاً واحداً.** `publish_listing` ليست
-- الباب الوحيد: `unhide_listing` تُعيد إلى `published` كذلك، وستأتي مساراتٌ
-- أخرى. ونداءٌ مكتوبٌ في دالةٍ واحدةٍ يُنسى في الثانية، والفترةُ تَنقص بلا أثر.
create or replace function listings.track_market_period()
returns trigger language plpgsql security definer
set search_path = listings, public, pg_temp as $$
begin
  if new.status = 'published' and old.status is distinct from 'published' then
    perform listings.open_market_period(new.id);
  end if;
  return new;
end $$;

drop trigger if exists listing_track_market_period on listings.listing;
create trigger listing_track_market_period
  after insert or update of status on listings.listing
  for each row execute function listings.track_market_period();

-- **والمنشورُ قبل هذه الهجرة له فترةٌ أيضاً.** المحفِّزُ يلتقط ما ينشر بعده،
-- وما نُشر قبله يبقى بلا فترةٍ فيسقط من كلِّ متوسطٍ — وهو أقدمُ ما في السوق
-- وأهمُّه. والبدايةُ `published_at` لا `now()`: الفترةُ بدأت يومَ النشر.
insert into listings.market_period (property_id, purpose, listing_id, started_at)
select l.property_id, l.purpose, l.id, coalesce(l.published_at, l.created_at)
  from listings.listing l
 where l.status = 'published'
   and not exists (
     select 1 from listings.market_period m
      where m.property_id = l.property_id and m.purpose = l.purpose
        and m.ended_at is null);

grant execute on function
  listings.submit_for_review(uuid),
  listings.reject_listing(uuid, text),
  listings.hide_listing(uuid, boolean),
  listings.unhide_listing(uuid),
  listings.archive_listing(uuid, listings.archive_reason),
  listings.open_market_period(uuid),
  listings.send_heartbeat(uuid),
  listings.answer_heartbeat(uuid, listings.heartbeat_reply)
  to akar_listings;

commit;
