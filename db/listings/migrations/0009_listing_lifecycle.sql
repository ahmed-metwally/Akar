-- 0009_listing_lifecycle.sql — آلةُ حالة الإعلان كما قرّرتها المواصفة
--
-- المرجع: تذكرة ١٠/٠٩ · `spec.md` سطر ٥٧١–٥٨٧ · `SYSTEM.md` §٢ · §ت-٤.
--
-- **والمواصفةُ تخالف التذكرةَ في موضعين، والمواصفةُ هي الأصل**: الحالةُ
-- `under_review` لا `pending_review`، وثمّة حالةٌ تاسعةٌ `suspended` لا تذكرها
-- التذكرة (وهي قائمةٌ في النوع فعلاً منذ `0001_init`).
--
-- ═══ ما كان وما صار ═══
--
--   كان:  draft · pending_payment · published · expired · cancelled · suspended
--   صار:  draft · under_review · rejected · awaiting_payment · published
--         · hidden · archived · suspended
--
-- **ونقلُ الصفوف القائمة قرارٌ مكتوب** (تذكرة ١٠/٠٩ تطلبه صراحةً):
--   · `pending_payment` ← `awaiting_payment`: تسميةٌ تغيّرت والمعنى واحد.
--   · `cancelled` ← `archived` + سبب `withdrawn`: الملغيُّ مسحوبٌ بفعلِ صاحبه.
--   · `expired` ← **`hidden` لا `archived`**. والفرقُ ليس شكلياً: `archived`
--     **نهائيةٌ لا رجعةَ منها** (`spec.md` سطر ٥٨٧)، و`archive_reason` ليس فيه
--     «انتهت المدة» — فيه «اتباع» و«اتسحب» وحدَهما. فأرشفةُ منتهي المدة تدّعي
--     بيعاً أو سحباً لم يقع، وتُغلق الإعلانَ إلى الأبد بلا قرارٍ من أحد.
--     و`hidden` يقول الصدق: لا يُعرض، ويعود **بضغطةٍ واحدة**.
--
-- ═══ ولماذا يُنقل النوعُ من `public` إلى `listings` ═══
--
-- `listing_status` وُلد في `0001_init` في `public`، ولا يقرؤه إلا عمودٌ واحد:
-- `listings.listing.status`. ونوعٌ خاصٌّ بخدمةٍ واحدةٍ في المخطط المشترك دعوةٌ
-- لأن تقرأه خدمةٌ أخرى يوماً. وما دام لا بدَّ من بناء النوع من جديد — فPostgres
-- **لا يحذف قيمةً من تعداد** — فالنقلُ في الطريق بلا كلفةٍ إضافية.

begin;

-- ═══ ١ · سببُ الأرشفة ═══
-- **قيمتان محفوظتان لا نصٌّ حرّ** (`spec.md` سطر ٨٦): «أرخصُ إشارةٍ على واقعية
-- السوق». والتسمياتُ إنجليزيةٌ كسائر التعدادات (`sale|rent`)، والعربيةُ في
-- الواجهة: `sold` = «اتباع» · `withdrawn` = «اتسحب».
do $$ begin
  create type listings.archive_reason as enum ('sold', 'withdrawn');
exception when duplicate_object then null; end $$;

comment on type listings.archive_reason is
  'سببُ إقفال الإعلان نهائياً: sold «اتباع» · withdrawn «اتسحب». '
  'ولا ثالثَ لهما — منتهي المدة يُخفى ولا يُؤرشف.';

alter table listings.listing
  add column if not exists archive_reason listings.archive_reason;

-- ═══ ٢ · الفهارسُ والقيودُ المعتمدةُ على النوع تُسقَط قبل تبديله ═══
-- محمولاتُ الفهارس تحمل `'published'::listing_status` حرفياً، فتمنع حذفَ
-- النوع القديم. وتُعاد بناؤها بعد التبديل بالنوع الجديد.
drop index if exists listings.listing_one_active_idx;
drop index if exists listings.listing_feed_idx;
drop index if exists listings.listing_feed_filter_idx;
drop index if exists listings.listing_feed_type_idx;
drop index if exists listings.listing_feed_rooms_idx;
drop index if exists listings.listing_area_published_idx;
drop index if exists listings.listing_feed_area_idx;
drop index if exists listings.listing_expiry_idx;
-- **وثلاثةُ قيودٍ لا واحد.** كلُّها تحمل `status <> 'published'::listing_status`،
-- وكلُّها تحرس شيئاً مختلفاً: الإثباتَ، وإسقاطَ المركز والنوع، وإسقاطَ المنطقة.
-- وتُعاد بتعريفاتها هي لا بتعريفٍ واحدٍ مكرَّر — فقيدٌ يُعاد بنصِّ غيره يُفقِد
-- حراسةً كاملةً بلا أثرٍ في أيِّ اختبار.
alter table listings.listing drop constraint if exists listing_published_needs_proof;
alter table listings.listing drop constraint if exists listing_published_has_projection;
alter table listings.listing drop constraint if exists listing_published_has_area;

-- **والسياساتُ كذلك — وهي ثلاثٌ لا واحدة.** كلُّ سياسةٍ تقرأ `status` تمنع
-- تبديلَ النوع، ومنها اثنتان على جدولين آخرين تصلان إليه بجملةٍ فرعية.
-- وتُعاد كلُّها كما كانت حرفاً بحرف بعد التبديل — فأيُّ تغييرٍ فيها هنا تغييرٌ
-- أمنيٌّ يمرّ متخفّياً داخل هجرةِ حالات.
drop policy if exists listing_read on listings.listing;
drop policy if exists photo_read on listings.listing_photo;
drop policy if exists price_event_read on listings.price_event;

-- ═══ ٣ · النوعُ الجديد، ونقلُ الصفوف ═══
create type listings.listing_status as enum (
  'draft', 'under_review', 'rejected', 'awaiting_payment',
  'published', 'hidden', 'archived', 'suspended'
);

comment on type listings.listing_status is
  'حالاتُ الإعلان (spec.md §٥٧١). و`archived` و`rejected` نهائيتان: '
  'إعادةُ العرض إعلانٌ جديدٌ على نفس العقار.';

-- السببُ يُكتب **قبل** تحويل الحالة: القيدُ أدناه يوجب سبباً لكل مؤرشف،
-- ولو أُضيف القيدُ أولاً لرفض الصفوفَ التي ما زالت بلا سبب.
update listings.listing set archive_reason = 'withdrawn'
 where status::text = 'cancelled' and archive_reason is null;

alter table listings.listing
  alter column status drop default,
  alter column status type listings.listing_status using (
    case status::text
      when 'pending_payment' then 'awaiting_payment'
      when 'cancelled'       then 'archived'
      when 'expired'         then 'hidden'
      else status::text
    end::listings.listing_status),
  alter column status set default 'draft';

drop type if exists public.listing_status;

-- ═══ ٤ · المؤرشفُ له سببٌ دائماً، وغيرُ المؤرشف بلا سبب ═══
-- **التكافؤُ في الاتجاهين.** سببٌ على إعلانٍ منشورٍ يعني أن أحدَهم كتب السبب
-- ثم لم يُغيّر الحالة — وهو إعلانٌ يبدو حيّاً ومعه شهادةُ وفاة.
alter table listings.listing
  drop constraint if exists listing_archived_has_reason;
alter table listings.listing
  add constraint listing_archived_has_reason
  check ((status = 'archived') = (archive_reason is not null));

-- ═══ ٥ · الفهارسُ من جديد على الحالات الجديدة ═══
-- **«إعلانٌ منشورٌ واحدٌ لكل وحدةٍ لكل غرض»** (بند التذكرة الأخير): المتخفّي
-- خارجَ الفهرس عمداً — فهو يعود بضغطةٍ واحدة، ولا يصحّ أن يمنع إعلاناً جديداً
-- على الوحدة نفسِها بينما هو غيرُ ظاهرٍ لأحد.
create unique index listing_one_active_idx
  on listings.listing (property_id, purpose) where status = 'published';
create index listing_feed_idx
  on listings.listing (seller_type, purpose, published_at desc) where status = 'published';
create index listing_feed_filter_idx
  on listings.listing (status, purpose, markaz, published_at desc);
create index listing_feed_type_idx
  on listings.listing (status, property_type, published_at desc);
create index listing_feed_rooms_idx
  on listings.listing (rooms, bathrooms) where status = 'published';
create index listing_area_published_idx
  on listings.listing (area_id, published_at desc) where status = 'published';
create index listing_feed_area_idx
  on listings.listing (status, area_size, published_at desc);
create index listing_expiry_idx
  on listings.listing (status, expires_at) where status = 'published';

alter table listings.listing
  add constraint listing_published_needs_proof
  check (status <> 'published' or ownership_proven);
alter table listings.listing
  add constraint listing_published_has_projection
  check (status <> 'published' or (markaz is not null and property_type is not null));
alter table listings.listing
  add constraint listing_published_has_area
  check (status <> 'published' or (area_id is not null and area_path is not null));

-- السياساتُ الثلاثُ كما كانت: المنشورُ للجميع، وغيرُ المنشور لصاحبه وللإدارة.
-- (`listing_write` لا تمسّ `status` فلم تُسقَط.)
create policy listing_read on listings.listing for select
  using (status = 'published'
      or owner_id = app_current_user()
      or app_is_admin());

create policy photo_read on listings.listing_photo for select
  using (exists (
    select 1 from listings.listing l
     where l.id = listing_photo.listing_id
       and (l.status = 'published'
         or l.owner_id = app_current_user()
         or app_is_admin())));

create policy price_event_read on listings.price_event for select
  using (exists (
    select 1 from listings.listing l
     where l.property_id = price_event.property_id
       and (l.status = 'published' or l.owner_id = app_current_user()))
    or app_is_admin());

commit;
