-- 0003_admin_entry.sql — أثرُ الإدخال الإداري، وبوابةُ الملكية في القاعدة
--
-- تذكرة 02. ومالكُ المنتج يُدخل إعلاناتِ ملّاكٍ **حقيقيين** بيده قبل أن تكتمل
-- شاشاتُ المُعلِن، لأن الجانب المجاني من السوق يُختبر بإعلاناتٍ يراها الباحث.
--
-- **والفرقُ في مَن يملأ النموذج لا في ما يُشترط** (MELK-0004): الإدخالُ الإداري
-- **لا يَنشر**. يُنشئ إعلاناً ينتظر المراجعةَ كما ينتظرها إعلانُ مالكٍ ملأ
-- نموذجَه بنفسه، والدليلُ يُجمع ويُراجَع في مساره.

begin;

-- ═════════════ ١ · أثرُ المُدخِل ═════════════
-- **ولا يُترك الأثرُ للتجميع ليستنتجه**: إعلانٌ أدخلته يدٌ إدارية يدخل وسيطَ
-- الأسعار ومدةَ العرض كأنه إعلانُ مالك، فيُفسد القياسَ الذي بُني عليه تاريخُ
-- السعر (MELK-0007 · MELK-0013). فالعمودُ شرطُ أن يكون الاستبعادُ ممكناً أصلاً.
alter table listings.listing
  add column if not exists entered_by uuid references identity.app_user(id),
  add column if not exists entered_at timestamptz;

comment on column listings.listing.entered_by is
  'مَن أدخل هذا الإعلان إدارياً. و`null` تعني أن المُعلِن أدخله بنفسه — '
  'وهو الفرقُ الذي يُستبعد به المُدخَلُ إدارياً من أي تجميع (تذكرة 02).';

-- والأثرُ كاملٌ أو غائب: مُدخِلٌ بلا وقتٍ أو وقتٌ بلا مُدخِل أثرٌ نصفُه مفقود،
-- وهو أسوأ من لا أثر لأنه يُقرأ أثراً.
alter table listings.listing
  drop constraint if exists listing_admin_trace_whole;
alter table listings.listing
  add constraint listing_admin_trace_whole
  check ((entered_by is null) = (entered_at is null));

create index if not exists listing_admin_entered_idx
  on listings.listing (entered_by, entered_at) where entered_by is not null;

-- ═════════════ ٢ · بوابةُ الملكية، في القاعدة لا في الكود ═════════════
-- **لا يُنشر إعلانٌ بلا دليلِ ملكيةٍ مقبول، أياً كان مَن أدخله** (MELK-0004).
--
-- والدليلُ تملكه `verification` خلف حدٍّ لا يُعبر، فالحقيقةُ تصل هنا **إسقاطاً
-- محلياً** كما يوجب MELK-0022 — لا استعلاماً وقت النشر. والقيدُ على العمود
-- المُسقَط: فمهما كُتب من كودٍ لاحقاً، لا تصير الحالةُ `published` وهذا كاذب.
alter table listings.listing
  add column if not exists ownership_proven boolean not null default false;

-- ومرجعُ القرار محفوظٌ كي يكون الادّعاءُ قابلاً للمراجعة بعد وقوعه: عمودٌ
-- منطقيٌّ وحدَه يقول «نعم» ولا يقول «بأيِّ قرار».
alter table listings.listing
  add column if not exists ownership_decision uuid;

comment on column listings.listing.ownership_proven is
  'إسقاطٌ محليّ لقرار `verification` بقبول دليل الملكية (MELK-0004 · MELK-0022). '
  'تضبطه طبقةُ النشر بعد القبول، ولا يضبطه الإدخالُ الإداري.';

-- **وفحصٌ مسبقٌ يقول للمشغّل ما يفعل.** قاعدةٌ فيها إعلانٌ منشورٌ من تجاربَ
-- سابقة تُسقِط إضافةَ القيد بخطأ Postgres «check constraint is violated by some
-- row» — ولا يقول أيَّ صفّ ولا ماذا يُفعل به، فيُقرأ عطباً في الهجرة لا حالةً
-- في البيانات. والرسالةُ هنا تسمّي العدد وتسمّي المخرجين.
do $$
declare
  stale integer;
begin
  select count(*) into stale
  from listings.listing
  where status = 'published' and not coalesce(ownership_proven, false);

  if stale > 0 then
    raise exception using
      message = format(
        'توقّفت الهجرة: %s إعلاناً منشوراً بلا دليل ملكية.', stale),
      detail = 'القيدُ الذي تُضيفه هذه الهجرة يمنع النشر بلا دليل (MELK-0004)، '
               'وهذه الصفوف تخالفه. وهي من تجاربَ سابقة لا من مستخدمين.',
      hint = 'إمّا أن تبدأ بقاعدةٍ نظيفة، وإمّا أن تُقرّ بالدليل صراحةً لتلك '
             'الصفوف: update listings.listing set ownership_proven = true '
             'where status = ''published''; — ولا تفعل الثانية على بياناتٍ '
             'حقيقية، فهي ادّعاءُ دليلٍ لم يُراجَع.';
  end if;
end $$;

alter table listings.listing
  drop constraint if exists listing_published_needs_proof;
alter table listings.listing
  add constraint listing_published_needs_proof
  check (status <> 'published' or ownership_proven);

-- ═════════════ ٣ · الأثرُ شرطُ الكتابة، لا عادةٌ حسنة ═════════════
-- `listing_write` كانت تحصر الكتابة في المالك، فلا يستطيع مُدخِلٌ إداريٌّ شيئاً.
-- وتوسيعُها إلى `app_is_admin()` وحدَها يفتح كتابةً **بلا أثر**، فيصير الوسمُ
-- اتفاقاً ينساه أولُ سكربتِ استيرادٍ متعجّل.
--
-- فالسماحُ مشروطٌ بأن يسِمَ المُدخِلُ نفسَه: **صفٌّ إداريٌّ بلا أثرٍ يرفضه RLS**.
drop policy if exists listing_write on listings.listing;
create policy listing_write on listings.listing for all
  using (owner_id = app_current_user()
         or (app_is_admin() and entered_by = app_current_user()))
  with check (owner_id = app_current_user()
              or (app_is_admin() and entered_by = app_current_user()));

-- ═════════════ ٤ · سجلُّ الأحداث داخل الحدّ ═════════════
-- `public.event` لا تصله أدوارُ الخدمات ولا يجوز أن تصله: منحُها عليه يفتح
-- طريقاً عبر الحدّ. فالسجلُّ هنا، ويُقرأ مع ما يصفه في استعلامٍ واحد.
create table if not exists listings.listing_event (
  id          bigserial     primary key,
  listing_id  uuid          not null references listings.listing(id),
  type        text          not null check (type <> ''),
  actor_id    uuid          references identity.app_user(id),
  payload     jsonb         not null default '{}',
  occurred_at timestamptz   not null default now()
);

create index if not exists listing_event_listing_idx
  on listings.listing_event (listing_id, occurred_at);
create index if not exists listing_event_type_idx
  on listings.listing_event (type, occurred_at);

-- مُضافٌ فقط، بحارسين: مُشغِّلٌ وصلاحية. وسجلٌّ يُعدَّل ليس سجلاً.
create or replace function listings.listing_event_is_append_only() returns trigger
language plpgsql as $$
begin
  raise exception 'سجلُّ الإعلانات مُضاف فقط: لا تعديل ولا حذف';
end $$;

drop trigger if exists listing_event_no_update on listings.listing_event;
create trigger listing_event_no_update before update on listings.listing_event
  for each row execute function listings.listing_event_is_append_only();
drop trigger if exists listing_event_no_delete on listings.listing_event;
create trigger listing_event_no_delete before delete on listings.listing_event
  for each row execute function listings.listing_event_is_append_only();

alter table listings.listing_event enable row level security;
alter table listings.listing_event force row level security;

-- **والسجلُّ ليس للباحث.** يقرؤه صاحبُ الإعلان عن إعلانه، والإدارةُ عن الكل.
-- وعرضُه على الباحث يُفشي مَن أدخل ماذا ومتى، وهو داخلُ المنصة لا سوقُها.
drop policy if exists listing_event_read on listings.listing_event;
create policy listing_event_read on listings.listing_event for select
  using (app_is_admin() or exists (
    select 1 from listings.listing l
    where l.id = listing_event.listing_id and l.owner_id = app_current_user()
  ));

drop policy if exists listing_event_insert on listings.listing_event;
create policy listing_event_insert on listings.listing_event for insert
  with check (app_is_admin() or exists (
    select 1 from listings.listing l
    where l.id = listing_event.listing_id and l.owner_id = app_current_user()
  ));

grant select, insert on listings.listing_event to akar_listings;
grant usage, select on sequence listings.listing_event_id_seq to akar_listings;
revoke update on listings.listing_event from akar_listings;

commit;
