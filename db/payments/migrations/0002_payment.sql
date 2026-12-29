-- 0002_payment.sql — رسمُ النشر: الدفعةُ، وحدثُها، ورسمُ كلِّ طريقة
--
-- **ما يُجيب عنه هذا المخطط**: مَن دفع رسمَ النشر، وبأيِّ طريقة، وبكم، ومتى —
-- وهل وصل تأكيدُ المزوِّد أم لا. وعليه وحدَه يقع النشر (MELK-0010 · MELK-0055).
--
-- **التسلسلُ الذي يفترضه هذا المخطط** (MELK-0010): يُقدِّم المالكُ إعلانَه مجاناً،
-- فيراجعه إنسان، فإن قُبِل **عندئذٍ يُنشأ صفُّ دفعةٍ هنا**. فالمراجعةُ مجانيةٌ،
-- **ولا استرجاعَ على الرفضِ لأنه لا تحصيلَ قبله أصلاً**.
--
-- **والمبالغُ قروشٌ صحيحةٌ لا أرقامٌ عشرية**: `numeric` يصحّ حسابياً، لكن المالَ
-- يمرُّ على JSON وعلى أربعةِ مزوِّدين يتكلّم كلُّ واحدٍ منهم بوحدته، **والعشريُّ
-- يُقرَّب في الطريق**. والقرشُ الصحيحُ لا يُقرَّب. فـ ١٠٠٠ ج = ١٠٠٠٠٠ قرش.
--
-- **ولا انضمامَ عبر الحدّ** (MELK-0022 · `0001_schema.sql` §الصلاحيات):
-- `listing_id` و`account_id` إسقاطٌ محليٌّ بلا مفتاحٍ أجنبيٍّ إلى `listings` ولا
-- إلى `identity`. وحارسُ «لا نشرَ بلا دفعةٍ مؤكَّدة» **نداءٌ من مسار النشر إلى
-- هذه الخدمة، لا `join` ولا `references`** — ولا يُنفَّذ في هذه الهجرة.

begin;

-- ═════════════ ١ · الأنواع ═════════════
-- **الطرائقُ الأربعُ شرطٌ لا قائمةُ أمنيات** (MELK-0055): كلُّ واحدةٍ تصل إلى من
-- لا تصلُ إليه الأخرى — والكشكُ وحدَه لا يستبعد من لا حسابَ بنكيَّ له.
do $$ begin
  create type payments.pay_method as enum ('instapay', 'kiosk', 'wallet', 'card');
exception when duplicate_object then null; end $$;

comment on type payments.pay_method is
  'طريقةُ الدفع. والترتيبُ من الأرخصِ عمولةً إلى الأغلى: إنستاباي، كاشٌ من منفذ، '
  'محفظة، بطاقة — وهو ترتيبُ العرضِ نفسُه (MELK-0055).';

-- **المزوِّدُ نوعٌ لا نصٌّ حر**: الخليطُ مفتوحٌ بانتظار تاريخِ إنستاباي عند Paymob
-- (MELK-0055 §ما لم يُحسَم)، **والمفتوحُ يتغيّر بهجرةٍ لا بسطرٍ يُكتب في عمود**.
do $$ begin
  create type payments.pay_provider as enum ('paymob', 'kashier', 'fawry');
exception when duplicate_object then null; end $$;

-- **والحالةُ تتقدّم ولا ترجع**: `paid` نهائية، و`failed` و`expired` نهائيتان كذلك
-- — **ومحاولةٌ جديدةٌ صفٌّ جديدٌ لا إحياءُ صفٍّ ميت**. وبغير ذلك يصير تاريخُ
-- المحاولاتِ صفّاً واحداً يُكتب فوقه، فلا يُعرف كم مرةً حاول المالكُ ولا بأيِّ طريقة.
do $$ begin
  create type payments.pay_status as enum ('pending', 'paid', 'failed', 'expired');
exception when duplicate_object then null; end $$;

-- ═════════════ ٢ · رسمُ كلِّ طريقة ═════════════
-- **لماذا جدولٌ لا مفاتيحُ في `payments.setting`**: الرسمُ لكلِّ طريقةٍ **نسبةٌ
-- وثابتٌ ومفتاحُ تفعيل** — ثلاثةٌ في أربع. وثنتا عشرةَ قيمةً في جدولِ مفتاحٍ وقيمة
-- تصير اثنتي عشرةَ سلسلةً مبهمةً لا قيدَ عليها. **والرسمُ الواحدُ الموحَّدُ للمنصةِ
-- كلِّها** — ألفُ الجنيه — **يبقى في `payments.setting`** حيث يضعه MELK-0023.
--
-- **والتفعيلُ عمودٌ لأن الطريقةَ قد تكون مقرَّرةً وغيرَ متاحةٍ بعد**: إنستاباي
-- مقرَّرٌ بـMELK-0055 **وتوثيقُ Paymob يسرده «Coming Soon»**. فالصفُّ موجودٌ
-- معطَّلاً، ويُفعَّل بسطرٍ واحدٍ يومَ يتاح — لا بهجرةٍ ولا بنشرٍ جديد.
create table if not exists payments.method_fee (
  method            payments.pay_method primary key,
  provider          payments.pay_provider,
  -- نسبةٌ بنقاطِ الأساس: ٢٫٧٥٪ = 275. وعددٌ صحيحٌ لأن النسبةَ تُضرب في قروش.
  rate_bps          integer not null default 0,
  fixed_piastres    bigint  not null default 0,
  enabled           boolean not null default false,
  -- **ما لم يُنشَر لا يُخمَّن**: رسمُ قبولِ إنستاباي تاجراً وسعرُ الكشك
  -- **يُحدَّدان لكلِّ تاجرٍ بالتفاوض ولا يُنشَران**. فالصفُّ يُبذَر صفراً معطَّلاً،
  -- **وهذا العمودُ يقول لماذا** — فلا يُقرأ الصفرُ على أنه «مجّاناً».
  note              text,
  display_order     smallint not null,
  updated_at        timestamptz not null default now(),
  constraint method_fee_rate_sane  check (rate_bps between 0 and 10000),
  constraint method_fee_fixed_sane check (fixed_piastres >= 0),
  -- **طريقةٌ مفعَّلةٌ بلا مزوِّدٍ تعني نقطةَ دفعٍ تُعرَض ولا تعمل.**
  constraint method_fee_enabled_has_provider check (not enabled or provider is not null)
);

comment on table payments.method_fee is
  'رسمُ بوّابةِ كلِّ طريقةٍ وتفعيلُها. والرسمُ يُضاف على المالك لا يُخصَم من الألف '
  '(MELK-0055)، وكلُّ طريقةٍ تحمل رسمَها الحقيقيَّ — لأن المالكَ هو من يختار، '
  'فلا تقلُّ العمولةُ إلّا أن يرى الفرقَ أمامه.';

-- ═════════════ ٣ · الدفعة ═════════════
create table if not exists payments.payment (
  id                   uuid primary key default gen_random_uuid(),
  -- إسقاطٌ محليٌّ لا مفتاحٌ أجنبيّ (MELK-0022).
  listing_id           uuid not null,
  account_id           uuid not null,

  method               payments.pay_method   not null,
  provider             payments.pay_provider not null,
  status               payments.pay_status   not null default 'pending',

  -- **رسمُ النشرِ ورسمُ البوّابةِ عمودان لا مجموعٌ واحد**: الألفُ تصل المنصةَ
  -- كاملةً، ورسمُ البوّابةِ فوقَها (MELK-0055). ومجموعُهما وحدَه لا يقول كم وصل
  -- المنصةَ — وهو السؤالُ المحاسبيُّ كلُّه.
  fee_piastres         bigint not null,
  gateway_fee_piastres bigint not null,
  total_piastres       bigint generated always as (fee_piastres + gateway_fee_piastres) stored,

  -- **العملةُ محروسةٌ لا موثَّقة**: النطاقُ مصرُ وحدَها (ADR-0011)، وحزمةُ
  -- المغتربين لم تُقرَّر. فعمودٌ بقيدٍ يَصرُخ إن دخلت عملةٌ أخرى، خيرٌ من تعليقٍ
  -- يُقرأ بعد فوات الأوان.
  currency             char(3) not null default 'EGP',

  -- **مرجعُ المزوِّدِ هو مفتاحُ الإيدمبوتنسيّة**: التأكيدُ يصل مرتين — إعادةُ
  -- محاولةٍ من المزوِّد، أو شبكةٌ تقطع بعد الاستلام قبل الردّ. **والفريدُ هنا
  -- يجعل الثانيَ لا أثرَ له بلا منطقٍ يُكتب في التطبيق.** و`null` مسموحٌ قبل أن
  -- يُسمّيه المزوِّد، وPostgres لا يَعدُّ الفراغاتِ متكرّرة.
  provider_reference   text unique,

  created_at           timestamptz not null default now(),
  paid_at              timestamptz,

  constraint payment_fee_positive      check (fee_piastres > 0),
  constraint payment_gateway_fee_sane  check (gateway_fee_piastres >= 0),
  constraint payment_currency_egp      check (currency = 'EGP'),
  -- **المدفوعُ له وقتُ دفعٍ، وغيرُ المدفوعِ ليس له**: حالةٌ ووقتٌ يتناقضان
  -- يجعلان كلَّ تقريرٍ ماليٍّ بعدهما مشكوكاً فيه.
  constraint payment_paid_at_whole     check ((status = 'paid') = (paid_at is not null)),
  -- **والمؤكَّدُ لا يُؤكَّد بلا مرجعٍ من المزوِّد**: وهو تنفيذُ «ما لا يصلُ عنه
  -- تأكيدٌ موقَّعٌ لا يَنشُر إعلاناً» (MELK-0055) في القاعدةِ لا في التطبيق.
  constraint payment_paid_has_reference check (status <> 'paid' or provider_reference is not null)
);

comment on table payments.payment is
  'دفعةُ رسمِ نشرٍ واحدة. تُنشأ بعد قبولِ المراجِع لا قبله (MELK-0010)، '
  'ولا تصير paid إلّا بمرجعٍ من المزوِّد (MELK-0055).';

-- **دفعةٌ مؤكَّدةٌ واحدةٌ لكلِّ إعلان** — تنفيذاً لـMELK-0007: «لا فاتورةَ ثانيةً
-- على من دفع». والمحاولاتُ الفاشلةُ تتعدّد بحرّية، **والمؤكَّدةُ واحدةٌ لا ثانيَ
-- لها** — فلا يُحصَّل الألفُ مرتين عن إعلانٍ واحدٍ بخطأٍ في التطبيق.
create unique index if not exists payment_one_paid_per_listing
  on payments.payment (listing_id) where status = 'paid';

create index if not exists payment_listing_idx on payments.payment (listing_id, created_at desc);
create index if not exists payment_account_idx on payments.payment (account_id, created_at desc);
create index if not exists payment_pending_idx on payments.payment (created_at)
  where status = 'pending';

-- ═════════════ ٤ · حدثُ الدفعة — مُضافٌ فقط ═════════════
-- **ولماذا سجلٌّ أصلاً والحالةُ في الصفّ**: الصفُّ يقول أين انتهت الدفعة،
-- **والسجلُّ يقول كيف وصلت** — ومتى جاء تأكيدُ المزوِّد، وبأيِّ حمولة. وعند الخلاف
-- («دفعتُ ولم تنشروا») **هذا السجلُّ هو الإثبات**، لا ذاكرةُ موظَّف.
create table if not exists payments.payment_event (
  id           bigserial primary key,
  payment_id   uuid not null references payments.payment(id),
  at           timestamptz not null default now(),
  kind         text not null,
  -- **حمولةُ المزوِّدِ كما وصلت**: هي الدليلُ، ولا تُعاد صياغتُها.
  -- **ولا تحمل رقمَ بطاقةٍ كاملاً**: المزوِّدون يرسلون مقنَّعاً، ومن أرسل كاملاً
  -- يُسقَط عند الاستقبال لا هنا — **وهذا التعليقُ ليس حارساً، فالحارسُ في الخدمة**.
  payload      jsonb not null default '{}'::jsonb,
  constraint payment_event_kind_known check (kind in (
    'created', 'provider_confirmed', 'provider_failed', 'expired', 'published'))
);

comment on table payments.payment_event is
  'حدثٌ واحدٌ في حياةِ دفعة. مُضافٌ فقط: المُشغِّل يمنع والصلاحيةُ تمنع — '
  'فسجلُّ المالِ الذي يُعدَّل ليس سجلّاً.';

create index if not exists payment_event_payment_idx on payments.payment_event (payment_id, at);

create or replace function payments.payment_event_is_append_only()
returns trigger
language plpgsql
set search_path = payments, public, pg_temp as $$
begin
  raise exception 'سجلُّ الدفعة مُضاف فقط: لا تعديل ولا حذف';
end $$;

drop trigger if exists payment_event_no_update on payments.payment_event;
create trigger payment_event_no_update before update on payments.payment_event
  for each row execute function payments.payment_event_is_append_only();
drop trigger if exists payment_event_no_delete on payments.payment_event;
create trigger payment_event_no_delete before delete on payments.payment_event
  for each row execute function payments.payment_event_is_append_only();

-- ═════════════ ٥ · حارسُ الدفعة: ثابتٌ بعد الإنشاء، ومتقدِّمٌ لا راجع ═════════════
-- **وهذا هو الحارسُ الذي يَحمي المالَ نفسَه**: RLS تَحكم مَن يقرأ ومَن يكتب،
-- **ولا تَحكم ماذا يتغيّر**. فدورُ الخدمةِ له `update` على الصفّ — يحتاجه ليُحوِّل
-- `pending` إلى `paid` — **وبنفس الصلاحيةِ يستطيع أن يُنقص المبلغَ أو يُحوِّل
-- الدفعةَ إلى إعلانٍ آخر**. فما لا يجوز تغيُّرُه يُمنع هنا، في مكانٍ واحدٍ لا
-- يُنسى في مسارٍ من مسارات التطبيق.
create or replace function payments.payment_guard()
returns trigger
language plpgsql
set search_path = payments, public, pg_temp as $$
begin
  if new.listing_id           is distinct from old.listing_id
  or new.account_id           is distinct from old.account_id
  or new.fee_piastres         is distinct from old.fee_piastres
  or new.gateway_fee_piastres is distinct from old.gateway_fee_piastres
  or new.method               is distinct from old.method
  or new.provider             is distinct from old.provider
  or new.currency             is distinct from old.currency then
    raise exception 'ثوابتُ الدفعةِ لا تُعدَّل بعد الإنشاء: المبلغُ والإعلانُ والمالكُ والطريقةُ والمزوِّدُ والعملة';
  end if;

  -- **ومرجعُ المزوِّدِ يُكتب مرةً**: هو مفتاحُ الإيدمبوتنسيّة، ومن يُبدِّله يفتح
  -- بابَ تأكيدٍ ثانٍ على الدفعةِ نفسِها.
  if old.provider_reference is not null
     and new.provider_reference is distinct from old.provider_reference then
    raise exception 'مرجعُ المزوِّدِ يُكتب مرةً ولا يُبدَّل';
  end if;

  if old.status <> new.status and old.status <> 'pending' then
    raise exception 'الحالةُ تتقدّم ولا ترجع: % نهائيةٌ، والمحاولةُ الجديدةُ صفٌّ جديد', old.status;
  end if;

  return new;
end $$;

drop trigger if exists payment_immutable_core on payments.payment;
create trigger payment_immutable_core before update on payments.payment
  for each row execute function payments.payment_guard();

-- **ولا حذفَ من القاعدة** (`db/README.md` قاعدة ١): الصلاحيةُ لا تُمنح أصلاً في
-- `0001_schema.sql`، والمُشغِّلُ هنا ليحمرَّ الوجهُ لو مُنحت يوماً بيدٍ متعجّلة.
create or replace function payments.payment_no_delete()
returns trigger
language plpgsql
set search_path = payments, public, pg_temp as $$
begin
  raise exception 'لا حذفَ لدفعة: الملغاةُ حالةٌ لا سطرٌ يُمحى';
end $$;

drop trigger if exists payment_no_delete on payments.payment;
create trigger payment_no_delete before delete on payments.payment
  for each row execute function payments.payment_no_delete();

-- ═════════════ ٦ · RLS ═════════════
-- **force لا enable وحدَه**: `enable` لا يسري على مالك الجدول، و`force` يُسريه —
-- وبغيره يبقى بابٌ مفتوحٌ لمن يتّصل بدورِ الهجرات (`0001_schema.sql`).
alter table payments.payment       enable row level security;
alter table payments.payment       force  row level security;
alter table payments.payment_event enable row level security;
alter table payments.payment_event force  row level security;
alter table payments.method_fee    enable row level security;
alter table payments.method_fee    force  row level security;

-- **والمالكُ يقرأ دفعتَه هو**: دفع، فمن حقّه أن يرى أين وصلت. وهذا يفترق عن
-- `analytics` حيث القراءةُ للإدارة وحدَها (MELK-0025) — **لأن ذاك سجلُّ تصفُّحٍ
-- لا يخصُّ صاحبَه، وهذا مالُه هو**.
drop policy if exists payment_read on payments.payment;
create policy payment_read on payments.payment for select
  using (account_id = app_current_user() or app_is_admin());

drop policy if exists payment_write on payments.payment;
create policy payment_write on payments.payment for insert with check (true);

drop policy if exists payment_touch on payments.payment;
create policy payment_touch on payments.payment for update using (true) with check (true);

drop policy if exists payment_event_read on payments.payment_event;
create policy payment_event_read on payments.payment_event for select
  using (app_is_admin() or exists (
    select 1 from payments.payment p
     where p.id = payment_event.payment_id and p.account_id = app_current_user()
  ));

drop policy if exists payment_event_insert on payments.payment_event;
create policy payment_event_insert on payments.payment_event for insert with check (true);

-- **ورسومُ الطرائقِ تُقرأ للجميع**: صفحةُ الدفعِ تعرض إجماليَّ كلِّ طريقةٍ قبل
-- أن يختار المالك — **وهو شرطُ MELK-0055: رسمٌ يظهر بعد الضغطِ رسمٌ خفيّ**.
-- والكتابةُ للإدارةِ وحدَها: هذه أسعارٌ متفاوَضٌ عليها لا بياناتُ تشغيل.
drop policy if exists method_fee_read on payments.method_fee;
create policy method_fee_read on payments.method_fee for select using (true);

drop policy if exists method_fee_write on payments.method_fee;
create policy method_fee_write on payments.method_fee for all
  using (app_is_admin()) with check (app_is_admin());

-- **و`update` يُسحب عن السجل**: أُنشئ بعد الافتراضِ المربوطِ بالمخطط فأخذ منه
-- `update`، والسجلُّ مُضافٌ فقط.
revoke update on payments.payment_event from akar_payments;

-- ═════════════ ٧ · ما يبقى مفتوحاً ═════════════
-- **خليطُ المزوِّدَين** (MELK-0055): النوعُ يحمل الثلاثةَ، والمفعَّلُ منها يُحسَم
--   في `method_fee` بعد سؤالِ Paymob عن تاريخِ إنستاباي.
-- **وحارسُ «لا نشرَ بلا دفعةٍ مؤكَّدة»** ليس هنا: هو نداءٌ من مسار النشر إلى هذه
--   الخدمة (MELK-0022)، ومكانُه الخدمةُ والاختبار — لا قيدُ قاعدة.

commit;
