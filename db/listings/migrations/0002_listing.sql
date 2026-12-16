-- 0002_listing.sql — الإعلانُ وصورُه وأحداثُ سعره تنتقل إلى مخططها
--
-- نظيرةُ `db/catalog/migrations/0002_property.sql`: `0001_schema.sql` أنشأ المخطط
-- فارغاً، وهذه تملؤه (MELK-0014 · MELK-0022).
--
-- والترتيبُ مقصود: `db/apply.sh` يطبّق `catalog` قبل `listings`، فمفتاحُ
-- `listing.property_id` يجد `catalog.property` في موضعه الجديد.

begin;

-- ═════════════ ١ · النقل ═════════════
-- `set schema` لا إعادةَ إنشاء: السياساتُ والفهارسُ والمفاتيحُ تنتقل مع الجدول.
do $$
begin
  if exists (select 1 from pg_class c join pg_namespace n on n.oid = c.relnamespace
             where n.nspname = 'public' and c.relname = 'listing') then
    execute 'alter table public.listing set schema listings';
  end if;
  if exists (select 1 from pg_class c join pg_namespace n on n.oid = c.relnamespace
             where n.nspname = 'public' and c.relname = 'listing_photo') then
    execute 'alter table public.listing_photo set schema listings';
  end if;
end $$;

-- `photo_read` تستعلم من `listing`، والجدولان ينتقلان معاً إلى مخططٍ واحد —
-- فلا تعبر السياسةُ حدّاً، بخلاف `property_read` التي عبرته فأُعيدت كتابتها.

-- ═════════════ ٢ · نوعُ البائع: فهرسان لا ترتيبٌ في فهرسٍ واحد ═════════════
-- مشروعٌ واحد بأربعين وحدة يُغرق عشرين إعلانَ مالك في أول شهر، فيصير التطبيقُ
-- قناةَ تسويقِ مشاريع قبل أن يبلغ عشرين مالكاً — وهو الثمنُ نفسه الذي أُضيفت
-- الشريحةُ بشرط تجنّبه (MELK-0012). **والوسمُ وحده لا يمنع الغرق؛ الفصلُ يمنعه**،
-- والفصلُ في الاستعلام لا في الواجهة: أولُ موضعٍ ينسى المرشِّح يفسد الحصن بغير
-- خطأٍ ظاهر.
do $$
begin
  if not exists (select 1 from pg_type t join pg_namespace n on n.oid = t.typnamespace
                 where n.nspname = 'listings' and t.typname = 'seller_type') then
    create type listings.seller_type as enum ('owner','developer');
  end if;
end $$;

alter table listings.listing
  add column if not exists seller_type listings.seller_type not null default 'owner';

comment on column listings.listing.seller_type is
  'مالكٌ أم مطوّر. الافتراضُ `owner`، وقسمُ المشاريع فهرسٌ ثانٍ صريح: وسيطُ '
  'أسعار الملّاك يفسد بوحدةِ مطوّرٍ واحدة تدخله (MELK-0012 الضابط 3).';

-- فهرسُ القائمة الافتراضية: المنشورُ من الملّاك، مرتَّباً بالأحدث نشراً.
create index if not exists listing_feed_idx
  on listings.listing (seller_type, purpose, published_at desc)
  where status = 'published';

-- ═════════════ ٣ · أحداثُ السعر ═════════════
-- **تاريخُ السعر من الملاحَظ لا من المُبلَّغ** (MELK-0007): المنصة لا تجمع سعر
-- البيع الفعلي ولا تسأل عنه — سعرُ العقد في السوق المصري يُسجَّل أقلَّ من الحقيقة
-- لتقليل الرسوم، **وتاريخُ سعرٍ متحيّز أسوأ من لا تاريخ**.
--
-- وكلُّ تعديلٍ **حدثٌ يُضاف**، لا تحديثٌ يمحو القديم. والمنعُ بالصلاحيات
-- والمُشغِّلات لا بالاتفاق بين المطورين — بنمط `event` في `0001_init.sql`.
-- **و`property_id` محمولٌ على الحدث نفسه، لا مُستنتَجٌ من إعلانه.** والسببُ
-- ليس أداءً: سياسةُ `listing_read` تُخفي غيرَ المنشور عن القارئ المجهول — وهو
-- صوابٌ في الإعلان — فاستعلامٌ يمرّ بإعلانٍ منتهٍ ليبلغ عقارَه **يفقد كلَّ
-- حدثٍ سجّله ذلك الإعلان**، فيظهر التاريخُ ناقصاً بلا خطأ. والحدثُ واقعةٌ عن
-- العقار (MELK-0007)، فليحمل معرّفَه.
create table if not exists listings.price_event (
  id          uuid          primary key default gen_random_uuid(),
  listing_id  uuid          not null references listings.listing(id),
  property_id uuid          not null,
  price       numeric(14,2) not null check (price > 0),
  observed_at timestamptz   not null default now()
);

create index if not exists price_event_property_idx
  on listings.price_event (property_id, observed_at);

create or replace function listings.price_event_is_append_only() returns trigger
language plpgsql as $$
begin
  raise exception 'تاريخُ السعر مُضاف فقط: لا تعديل ولا حذف';
end $$;

drop trigger if exists price_event_no_update on listings.price_event;
create trigger price_event_no_update before update on listings.price_event
  for each row execute function listings.price_event_is_append_only();
drop trigger if exists price_event_no_delete on listings.price_event;
create trigger price_event_no_delete before delete on listings.price_event
  for each row execute function listings.price_event_is_append_only();

-- والتسجيلُ لا يُترك لنيّة الكاتب: أولُ سعرٍ عند النشر، وكلُّ تغييرٍ بعده.
-- كودُ التطبيق ينسى؛ والمُشغِّل لا ينسى.
create or replace function listings.record_price_event() returns trigger
language plpgsql as $$
begin
  if tg_op = 'INSERT' then
    if new.status = 'published' then
      insert into listings.price_event (listing_id, property_id, price, observed_at)
        values (new.id, new.property_id, new.price, coalesce(new.published_at, now()));
    end if;
  elsif new.price is distinct from old.price and new.status = 'published' then
    insert into listings.price_event (listing_id, property_id, price)
      values (new.id, new.property_id, new.price);
  elsif new.status = 'published' and old.status is distinct from 'published' then
    insert into listings.price_event (listing_id, property_id, price, observed_at)
      values (new.id, new.property_id, new.price, coalesce(new.published_at, now()));
  end if;
  return new;
end $$;

drop trigger if exists listing_record_price on listings.listing;
create trigger listing_record_price
  after insert or update on listings.listing
  for each row execute function listings.record_price_event();

alter table listings.price_event enable row level security;
alter table listings.price_event force row level security;

-- **التاريخُ للعقار لا للإعلان** (MELK-0001 · MELK-0007)، فشرطُ قراءته أن يكون
-- للعقار إعلانٌ منشورٌ الآن — لا أن يكون هذا الإعلانُ بعينه منشوراً.
--
-- وشرطُ الإعلان كان خطأً صامتاً: وحدةٌ عُرضت مرةً بسعرٍ ثم انتهى إعلانُها ثم
-- أُعيد عرضُها بسعرٍ أقل، يختفي منها السعرُ الأول — **فيبدو التاريخُ كأنّ السعر
-- لم ينخفض قطّ**، وهو عكسُ ما أُنشئ التاريخُ ليُظهره. وأمسكه اختبارُ «تاريخُ
-- السعر عبر إعلاناتٍ متعاقبة» في `tests/test_listing_read.py`.
drop policy if exists price_event_read on listings.price_event;
create policy price_event_read on listings.price_event for select
  using (exists (
    select 1 from listings.listing l
    where l.property_id = price_event.property_id
      and (l.status = 'published' or l.owner_id = app_current_user())
  ) or app_is_admin());
drop policy if exists price_event_insert on listings.price_event;
create policy price_event_insert on listings.price_event for insert
  with check (exists (
    select 1 from listings.listing l
    where l.id = price_event.listing_id
      and l.property_id = price_event.property_id
      and l.owner_id = app_current_user()
  ));

-- ═════════════ ٤ · الصلاحيات ═════════════
-- المنقولُ يحمل صلاحياتِه القديمة، و`alter default privileges` لا تمسّه.
grant select, insert, update on listings.listing       to akar_listings;
grant select, insert, update on listings.listing_photo to akar_listings;
revoke all on listings.listing       from akar_app;
revoke all on listings.listing_photo from akar_app;

-- و`price_event` أُنشئ هنا فأخذ الافتراضَ — ومنه `update`. **ويُسحب**: السجلُّ
-- مُضاف فقط، والمُشغِّل يمنع والصلاحيةُ تمنع، فلا يبقى الحدُّ على حارسٍ واحد.
revoke update on listings.price_event from akar_listings;

commit;
