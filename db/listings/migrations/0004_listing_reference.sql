-- 0004_listing_reference.sql — رقمٌ قصيرٌ يُقال في التليفون
--
-- المعرّفُ اليوم UUID طوله ستٌّ وثلاثون خانة. وهو صحيحٌ داخل النظام، **ولا
-- يُقال**: في سوقٍ يتعامل بالمكالمة والواتساب، الباحثُ يسأل «رقم الإعلان كام؟»
-- ويكتبه بيده. ورقمٌ لا يُنطَق يعني أن الإعلان لا يُحال إليه إلا بلصق رابط.
--
-- وستُّ خاناتٍ عشرية تُقال في نَفَسٍ واحد وتُكتب بلا خطأ. ويبدأ التسلسلُ من
-- 100000 كي يكون الطولُ ثابتاً — فلا يصير أولُ إعلانٍ «1» والمئةُ «100»،
-- ويختلف شكلُ الرقم باختلاف عمر الإعلان.

begin;

create sequence if not exists listings.listing_reference_seq
  as bigint start with 100000 increment by 1 minvalue 100000 no cycle;

alter table listings.listing
  add column if not exists reference text;

-- للصفوف القائمة إن وُجدت — وهي من تجارب، فتأخذ أرقامَها بالترتيب نفسه.
update listings.listing
   set reference = nextval('listings.listing_reference_seq')::text
 where reference is null;

alter table listings.listing
  alter column reference set default nextval('listings.listing_reference_seq')::text;
alter table listings.listing
  alter column reference set not null;

-- **فريدٌ بقيدٍ لا بعادة**: رقمان متشابهان يجعلان السؤالَ في التليفون بلا جواب.
create unique index if not exists listing_reference_idx
  on listings.listing (reference);

comment on column listings.listing.reference is
  'رقمُ الإعلان المعلن — ستُّ خاناتٍ تُقال في التليفون وتُكتب بلا خطأ. '
  'وهو غيرُ المعرّف: هذا للناس وذاك للنظام.';

-- والتسلسلُ يحتاج `usage` كي يعمل الافتراضُ عند الإدراج.
grant usage, select on sequence listings.listing_reference_seq to akar_listings;

commit;
