-- 0007_listing_area.sql — العقدةُ ومسارُها إسقاطاً على الإعلان
--
-- `0006` نقل المركزَ النصّي والنوعَ والخصائصَ إلى الإعلان ليقع الترشيحُ داخل
-- `listings` (MELK-0022). وهذا يُكمله بما حلّ محلّ المركز: **عقدةُ الشجرة**.
--
-- والسببُ هو السببُ نفسُه، وقد صار أحدَّ: صفحةُ «عقاراتٌ للبيع في قرية
-- القراموص» تقرأ `listings` وحدَها، ولو احتاجت عقدةَ العقار لقرأت `catalog`
-- في كل طلب — وهي ٥٧١٦ صفحةً محتملة.
--
-- **والمسارُ لا العقدةُ وحدَها**: صفحةُ المحافظة تعرض إعلاناتِ مراكزها وقراها
-- جميعاً، وصفحةُ المركز تعرض قراه. وبعمودِ عقدةٍ واحدٍ يصير ذلك استعلاماً
-- تكرارياً على الشجرة في كل طلب؛ وبـ`area_path` يصير `@> array['EG13']` —
-- شرطاً واحداً بفهرس GIN، يمتدّ إلى المستوى الرابع بلا تغيير.

begin;

alter table listings.listing
  -- **بلا مفتاحٍ أجنبي، كـ`property_id` تماماً.** الشجرةُ في مخطط `catalog`
  -- خلف الحدّ (MELK-0022)، ومفتاحٌ إليها يمنح `akar_listings` حقَّ الإشارة إلى
  -- جدولٍ لا يملكه — وهو ما يُحمِّر فاحصُ الحدّ بحقّ. والثابتُ محفوظٌ هنا
  -- إسقاطاً، والتحققُ من وجود العقدة يقع في `catalog` عند الإدخال.
  add column if not exists area_id   text,
  add column if not exists area_path text[];

comment on column listings.listing.area_id is
  'إسقاطٌ محليّ لعقدة العقار في شجرة مصر الإدارية (MELK-0022 · MELK-0031). '
  'والمصدرُ `catalog.property.area_id`؛ هذه نسخةُ قراءةٍ تُكتب مع الإعلان.';

comment on column listings.listing.area_path is
  'العقدةُ وأسلافُها. وجودُها هنا هو ما يجعل صفحةَ المحافظة وصفحةَ المركز '
  'وصفحةَ القرية استعلاماً واحداً داخل `listings` بلا عبورِ حدّ.';

comment on column listings.listing.markaz is
  'مهجور (MELK-0031): يحلّ محلّه `area_id` و`area_path`.';

-- ═════════════ الملءُ من المصدر ═════════════
-- بدور الهجرات، وهو الوحيد الذي يرى المخططين. وما بعدها يكتبه مسارُ الإدخال.
update listings.listing l
   set area_id   = p.area_id,
       area_path = p.area_path
  from catalog.property p
 where p.id = l.property_id
   and l.area_id is null;

-- ═════════════ الفهارس ═════════════
-- **GIN على المسار**: هو المرشِّحُ الذي تقوم عليه كلُّ صفحةٍ جغرافية.
create index if not exists listing_area_path_idx
  on listings.listing using gin (area_path);

-- وفهرسٌ للعقدة نفسِها: صفحةُ القرية تسأل عن العقدة بعينها كثيراً، و`@>`
-- على عنصرٍ واحدٍ أغلى من مساواة.
create index if not exists listing_area_published_idx
  on listings.listing (area_id, published_at desc) where status = 'published';

-- **والمنشورُ لا يكون بلا عقدة.** إعلانٌ منشورٌ بلا `area_id` لا يظهر في أيِّ
-- صفحةٍ جغرافية — لا في محافظته ولا في مركزه ولا في قريته — **ولا يُخطئ**.
-- يظهر في الخلاصة العامة وحدَها، فيبدو السوقُ أصغرَ مما هو، ولا شيءَ يقول.
do $$
declare stale int;
begin
  select count(*) into stale from listings.listing
   where status = 'published' and (area_id is null or area_path is null);

  if stale > 0 then
    raise exception using
      message = format('توقّفت الهجرة: %s إعلاناً منشوراً بلا عقدةٍ جغرافية.', stale),
      detail  = 'الملءُ أعلاه يقرأ `catalog.property.area_id`، وهذه الصفوف لا '
                'عقارَ لها هناك أو عقارُها بلا عقدة.',
      hint    = 'ابدأ بقاعدةٍ نظيفة، أو أصلح `area_id` على عقاراتها أولاً.';
  end if;
end $$;

alter table listings.listing
  drop constraint if exists listing_published_has_area;
alter table listings.listing
  add constraint listing_published_has_area
  check (status <> 'published' or (area_id is not null and area_path is not null));

-- و`0005` سحب `update` عن الجدول ومنح أعمدةَ المسوّدة. وهذان منها: المُعلِنُ
-- يغيّر عقارَ مسوّدته فيتبعه الإسقاط.
grant update (area_id, area_path) on listings.listing to akar_listings;

commit;
