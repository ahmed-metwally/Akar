-- 0002_visit.sql — قياسُ الزيارة: الزائرُ والجلسةُ والحدث
--
-- **ما يُجيب عنه هذا المخطط**: من دخل المنصة، ومن أين، وماذا تصفَّح — للزائر
-- المشترك وغيرِ المشترك معاً، لأغراض التسويق المستهدف (MELK-0051).
--
-- **والإشارةُ التسويقيةُ الأقوى ليست مكانَ جلوسه بل مكانَ بحثه.** IP يُعطي
-- محافظةً أو مدينة، **ويَنكسر على محمول مصر**: مشغّلو المحمول يَخرجون من بوّاباتٍ
-- مشتركة (CGNAT)، فآلافُ المشتركين من عنوانٍ واحدٍ قد يُنسب إلى القاهرة وهم في
-- الشرقية. أما `area_id` الذي تصفَّحه الزائر فهو **نيّةُ شراءٍ معلنة** — ويُقرأ
-- مباشرةً بلا تخمين. فالحقلان كلاهما هنا، **ولا يُخلط بينهما في القراءة**.
--
-- **ولا انضمامَ عبر الحدّ** (MELK-0022 · `0001_schema.sql` §الصلاحيات):
-- `account_id` إسقاطٌ محليٌّ بلا مفتاحٍ أجنبيٍّ إلى `identity` — فلا `references`
-- ولا `usage` عابرة، والربطُ يُكتب وقتَ تسجيلِ الدخول لا بانضمامٍ وقتَ القراءة.
--
-- **ولا عنوانَ IP خاماً**: ما يفيد التسويقَ هو الجغرافيا المشتقّةُ منه وتمييزُ
-- الزائر المتكرّر، وكلاهما يعمل ببصمةٍ مملّحة. والعنوانُ الخام لا يضيف قيمةً
-- تسويقيةً بعد الاشتقاق، **ويضيف أكبرَ عمودٍ خطراً في تسريب**. والقرارُ قابلٌ
-- للعكس بعمودٍ واحد إن لزم.
--
-- MELK-0025: لا سطحَ إداريٍّ على الـ Gateway العام — فالقراءةُ هنا لكونسول
-- الإدارة لا لبوّابة الزوار، والسياساتُ أدناه تُنفّذ ذلك بـ`app_is_admin()`.

begin;

-- ═════════════ ١ · الأنواع ═════════════
-- **مصدرُ الموضع يُسجَّل مع الموضع لا بجانبه**: دقةُ `ip` محافظةٌ أو مدينة،
-- ودقةُ `granted` أمتار. وقراءةٌ تخلطهما تبني حملةً على دقّةٍ لا وجودَ لها.
do $$ begin
  create type analytics.geo_source as enum ('ip', 'granted');
exception when duplicate_object then null; end $$;

comment on type analytics.geo_source is
  'كيف عُرف الموضع: ip مشتقٌّ من العنوان (محافظة/مدينة، ويَنكسر على CGNAT)، '
  'granted من متصفّح الزائر بإذنه الصريح (أمتار).';

do $$ begin
  create type analytics.visit_kind as enum (
    'page_view', 'search', 'listing_view', 'save_search',
    'contact_click', 'signup', 'publish_start');
exception when duplicate_object then null; end $$;

comment on type analytics.visit_kind is
  'نوعُ الحدث. والترتيبُ من التصفّح إلى النيّة: فتحُ صفحة، بحث، فتحُ إعلان، '
  'حفظُ بحث، ضغطُ مراسلة، تسجيل، بدءُ نشر.';

-- ═════════════ ٢ · الزائر ═════════════
-- **معرّفٌ مستعارٌ من أول زيارة**: لا اسمَ ولا هاتفَ ولا بريد. وقيمتُه أنه
-- يجمع زياراتِ الشخص الواحد عبر الأيام — وبغيره يصير كلُّ دخولٍ شخصاً جديداً،
-- فيُقرأ مئةُ عودةٍ لواحدٍ مئةَ مهتمّين.
create table if not exists analytics.visitor (
  id            uuid primary key default gen_random_uuid(),
  first_seen_at timestamptz not null default now(),
  last_seen_at  timestamptz not null default now(),
  -- **إسقاطٌ محليٌّ لا مفتاحٌ أجنبيّ** (MELK-0022): يُكتب عند تسجيل الدخول،
  -- فيَصل تصفُّحَ ما قبل الاشتراك بما بعده — وهو ما يجعل بيانات المتصفّحين
  -- وبيانات المشتركين قابلةً للقراءة معاً.
  account_id    uuid,
  linked_at     timestamptz,
  constraint visitor_link_whole check (
    (account_id is null and linked_at is null)
    or (account_id is not null and linked_at is not null))
);

comment on table analytics.visitor is
  'الزائرُ بمعرّفٍ مستعار، مشتركاً كان أو متصفّحاً. ولا بيانةَ تعريفٍ شخصيةً '
  'فيه: الربطُ بالحساب عمودٌ واحدٌ يُكتب عند تسجيل الدخول (MELK-0051).';

create index if not exists visitor_account_idx
  on analytics.visitor (account_id) where account_id is not null;

-- ═════════════ ٣ · الجلسة ═════════════
create table if not exists analytics.visit (
  id              uuid primary key default gen_random_uuid(),
  visitor_id      uuid not null references analytics.visitor(id),
  started_at      timestamptz not null default now(),
  last_event_at   timestamptz not null default now(),
  -- **من أين جاء**: المصدرُ هو ما يُقاس عليه عائدُ الحملة.
  entry_path      text,
  referrer_host   text,
  utm_source      text,
  utm_medium      text,
  utm_campaign    text,
  device          text,
  locale          text,
  -- **الجغرافيا**: الرمزُ الإداريُّ يتبع معجمَ `catalog` نصّاً لا مفتاحاً —
  -- فلا انضمامَ عبر الحدّ، والمطابقةُ وقتَ التقرير.
  country         text,
  admin_area_code text,
  city            text,
  geo_source      analytics.geo_source,
  geo_accuracy_m  integer,
  -- بصمةٌ مملّحة: تُميّز العائدَ ولا تُرجِع العنوان.
  ip_hash         bytea,
  constraint visit_geo_whole check (
    (geo_source is null and country is null and admin_area_code is null
     and city is null and geo_accuracy_m is null)
    or geo_source is not null),
  constraint visit_accuracy_sane check (geo_accuracy_m is null or geo_accuracy_m > 0)
);

comment on table analytics.visit is
  'جلسةُ تصفُّحٍ واحدة: مصدرُها وجهازُها وجغرافيتُها. والجغرافيا كلُّها اختيارية '
  'لأن الزيارةَ تُسجَّل ولو تعذّر اشتقاقُها — وزيارةٌ بلا موضعٍ خيرٌ من موضعٍ مخترَع.';

create index if not exists visit_visitor_idx on analytics.visit (visitor_id, started_at desc);
create index if not exists visit_area_idx on analytics.visit (admin_area_code, started_at desc)
  where admin_area_code is not null;
create index if not exists visit_campaign_idx on analytics.visit (utm_campaign, started_at desc)
  where utm_campaign is not null;

-- ═════════════ ٤ · الحدث — مُضافٌ فقط ═════════════
-- **الأبعادُ التسويقيةُ أعمدةٌ، والباقي `detail`**: البعدُ الذي تُبنى عليه حملةٌ
-- يحتاج فهرساً وقيداً، والبقيةُ تتغيّر بتغيُّر الواجهة فلا تُقيَّد بهجرةٍ لكلِّ حقل.
create table if not exists analytics.visit_event (
  id                bigserial primary key,
  visit_id          uuid not null references analytics.visit(id),
  at                timestamptz not null default now(),
  kind              analytics.visit_kind not null,
  -- **ما تصفَّحه، لا ما هو فيه**: هذه هي النيّة.
  area_id           text,
  purpose           text,
  property_type     text,
  price_min         numeric(14,2),
  price_max         numeric(14,2),
  listing_reference text,
  detail            jsonb not null default '{}'::jsonb,
  constraint visit_event_price_order check (
    price_min is null or price_max is null or price_min <= price_max)
);

comment on table analytics.visit_event is
  'حدثُ تصفُّحٍ واحد. مُضافٌ فقط: المُشغِّل يمنع والصلاحيةُ تمنع، فلا يبقى الحدُّ '
  'على حارسٍ واحد — وحملةٌ تُبنى على سجلٍّ يُعدَّل تُبنى على رمل.';

create index if not exists visit_event_visit_idx on analytics.visit_event (visit_id, at);
create index if not exists visit_event_kind_idx on analytics.visit_event (kind, at desc);
create index if not exists visit_event_area_idx on analytics.visit_event (area_id, at desc)
  where area_id is not null;

create or replace function analytics.visit_event_is_append_only()
returns trigger
language plpgsql
set search_path = analytics, public, pg_temp as $$
begin
  raise exception 'سجلُّ الزيارة مُضاف فقط: لا تعديل ولا حذف';
end $$;

drop trigger if exists visit_event_no_update on analytics.visit_event;
create trigger visit_event_no_update before update on analytics.visit_event
  for each row execute function analytics.visit_event_is_append_only();
drop trigger if exists visit_event_no_delete on analytics.visit_event;
create trigger visit_event_no_delete before delete on analytics.visit_event
  for each row execute function analytics.visit_event_is_append_only();

-- ═════════════ ٥ · RLS: الكتابةُ للخدمة، والقراءةُ للإدارة ═════════════
-- **force لا enable وحدَه**: `enable` لا يسري على مالك الجدول، و`force` يُسريه —
-- وبغيره يبقى بابٌ مفتوحٌ لمن يتّصل بدورِ الهجرات (`0001_schema.sql`).
alter table analytics.visitor      enable row level security;
alter table analytics.visitor      force  row level security;
alter table analytics.visit        enable row level security;
alter table analytics.visit        force  row level security;
alter table analytics.visit_event  enable row level security;
alter table analytics.visit_event  force  row level security;

-- **والقراءةُ للإدارة وحدَها** (MELK-0025): سجلُّ التصفّح ليس من سطح الزوار،
-- ولا نقطةَ HTTP عليه في البوّابة العامة.
drop policy if exists visitor_read on analytics.visitor;
create policy visitor_read on analytics.visitor for select using (app_is_admin());
drop policy if exists visitor_write on analytics.visitor;
create policy visitor_write on analytics.visitor for insert with check (true);
drop policy if exists visitor_touch on analytics.visitor;
create policy visitor_touch on analytics.visitor for update using (true) with check (true);

drop policy if exists visit_read on analytics.visit;
create policy visit_read on analytics.visit for select using (app_is_admin());
drop policy if exists visit_write on analytics.visit;
create policy visit_write on analytics.visit for insert with check (true);
drop policy if exists visit_touch on analytics.visit;
create policy visit_touch on analytics.visit for update using (true) with check (true);

drop policy if exists visit_event_read on analytics.visit_event;
create policy visit_event_read on analytics.visit_event for select using (app_is_admin());
drop policy if exists visit_event_insert on analytics.visit_event;
create policy visit_event_insert on analytics.visit_event for insert with check (true);

-- **و`update` يُسحب عن السجل**: أُنشئ بعد الافتراض المربوط بالمخطط فأخذ منه
-- `update`، والسجلُّ مُضافٌ فقط.
revoke update on analytics.visit_event from akar_analytics;

-- ═════════════ ٦ · ما يبقى مفتوحاً ═════════════
-- **مدةُ الاحتفاظ**: `docs/adr/0004-data-retention.md` يحكم الاحتفاظ، **ولم
-- تُحدَّد مدةٌ لهذا السجلّ بعد** — ولا تُخترع هنا. والحذفُ ممنوعٌ بالصلاحيات
-- (`db/README.md` قاعدة 1)، فالتقليمُ حين يُقرَّر يقع بدور الهجرات لا بدور الخدمة.

commit;
