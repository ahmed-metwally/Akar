-- 0006_listing_projection.sql — صفاتُ العقار إسقاطاً على الإعلان
--
-- **المرشِّحُ كان يُبنى على قائمةِ معرّفات.** المركزُ والنوعُ صفتا عقارٍ يملكها
-- `catalog`، فكان مسارُ القراءة يقرأ معرّفاتِ كلِّ عقارٍ يوافق المركزَ على
-- اتصال `catalog` ثم يُرشِّح بها الإعلاناتِ بـ `property_id in (...)`.
--
-- وهذا يعمل على ستة عشر مركزاً وبضع مئاتٍ من العقارات، **ويسقط على سوقٍ
-- حقيقية**: «الزقازيق» وحدها قد تحمل عشرةَ آلاف عقار، فتُبنى قائمةٌ من عشرة
-- آلاف معرّف وتُرسَل في كل طلب — في الذاكرة وفي الشبكة وفي مُحلِّل Postgres.
-- وهو ليس بطئاً يُحتمل: هو سقوطٌ عند أول نجاح.
--
-- **والعلاجُ ليس انضماماً عبر الحدّ**: ذاك ممنوعٌ بالصلاحيات لا بالاتفاق
-- (MELK-0022). العلاجُ أن يكون الإسقاطُ **كاملاً**: الصفتان اللتان يُرشَّح بهما
-- تُحفظان على الإعلان نفسه، فيقع الترشيحُ كلُّه داخل `listings`.
--
-- والعقارُ يبقى المصدرَ (MELK-0001): هاتان نسختان للقراءة، تُكتبان مع الإعلان
-- وتُصحَّحان بحلقة استدراك. والمعروضُ على البطاقة يبقى من العقار.

begin;

alter table listings.listing
  add column if not exists markaz text,
  add column if not exists property_type text,
  -- والخصائصُ الأربع الإلزامية (MELK-0016) والمساحة: يُرشَّح بها على شريط
  -- البحث، فتلزم هنا للسبب نفسه الذي ألزم المركزَ والنوع.
  add column if not exists rooms smallint,
  add column if not exists bathrooms smallint,
  add column if not exists finishing text,
  add column if not exists floor smallint,
  add column if not exists area_size numeric(12,2),
  add column if not exists area_unit text;

comment on column listings.listing.markaz is
  'إسقاطٌ محليّ لمركز العقار (MELK-0022). يُكتب مع الإعلان ويُصحَّح بالاستدراك. '
  'وجودُه هنا هو ما يجعل الترشيحَ بالمركز استعلاماً واحداً داخل `listings` بدل '
  'قائمةِ معرّفاتٍ تُبنى في كل طلب.';

comment on column listings.listing.property_type is
  'إسقاطٌ محليّ لنوع العقار (MELK-0022). كالمركز.';

comment on column listings.listing.area_size is
  'إسقاطٌ محليّ لمساحة العقار (MELK-0022). والمعروضُ على البطاقة من العقار؛ '
  'هذا للترشيح والترتيب وحدَهما.';

-- للصفوف القائمة: تُملأ من `catalog` **مرةً واحدةً هنا بدور الهجرات**، وهو
-- الدورُ الوحيد الذي يرى المخططين. وما بعدها يكتبه مسارُ الإدخال.
update listings.listing l
   set markaz        = p.markaz,
       property_type = p.type::text,
       rooms         = nullif(p.attributes ->> 'rooms', '')::smallint,
       bathrooms     = nullif(p.attributes ->> 'bathrooms', '')::smallint,
       finishing     = nullif(p.attributes ->> 'finishing', ''),
       floor         = nullif(p.attributes ->> 'floor', '')::smallint,
       area_size     = p.area_size,
       area_unit     = p.area_unit::text
  from catalog.property p
 where p.id = l.property_id
   and (l.markaz is null or l.property_type is null);

-- الفهرسُ الذي يخدم الخلاصةَ ومرشِّحاتِها: الحالةُ أولاً لأنها تُرشِّح أكثر،
-- ثم المركزُ والغرض، ثم تاريخُ النشر للترتيب الافتراضي.
create index if not exists listing_feed_filter_idx
  on listings.listing (status, purpose, markaz, published_at desc);

create index if not exists listing_feed_type_idx
  on listings.listing (status, property_type, published_at desc);

-- والترتيبُ بالمساحة صار ممكناً بهذا الإسقاط، وكان متعذّراً: فرزُها كان يستلزم
-- قراءةَ كلِّ المطابق من المخططين ثم فرزَه في الذاكرة. وهذا الفهرسُ يجعله
-- استعلاماً مرتَّباً كغيره (MELK-0030 — يُصحَّح سطرُه هناك).
create index if not exists listing_feed_area_idx
  on listings.listing (status, area_size);

-- والخصائصُ: فهرسٌ جزئيٌّ على المنشور وحدَه، فهو ما يُرشَّح.
create index if not exists listing_feed_rooms_idx
  on listings.listing (rooms, bathrooms) where status = 'published';

-- **والمنشورُ لا يكون بلا إسقاط.** مسوّدةٌ ناقصةُ الإسقاط تُصحَّح بالاستدراك،
-- أمّا المنشورُ فيُقرأ في الخلاصة — وصفٌّ بلا مركزٍ يختفي من كل مرشِّحٍ بلا
-- خطأٍ ظاهر، وهو أسوأ من خطأ.
do $$
declare stale int;
begin
  select count(*) into stale from listings.listing
   where status = 'published' and (markaz is null or property_type is null);

  if stale > 0 then
    raise exception using
      message = format('توقّفت الهجرة: %s إعلاناً منشوراً بلا إسقاطِ مركزٍ أو نوع.', stale),
      detail  = 'الملءُ أعلاه يقرأ `catalog.property`، وهذه الصفوف لا عقارَ لها هناك.',
      hint    = 'ابدأ بقاعدةٍ نظيفة، أو أصلح `property_id` لتلك الصفوف قبل الهجرة.';
  end if;
end $$;

alter table listings.listing
  drop constraint if exists listing_published_has_projection;
alter table listings.listing
  add constraint listing_published_has_projection
  check (status <> 'published' or (markaz is not null and property_type is not null));

-- والأعمدةُ الجديدة تدخل ما يُسمح للتطبيق بكتابته: `0005` سحب `update` عن
-- الجدول ومنح أعمدةَ المسوّدة، وهذان منها — المُعلِنُ يغيّر عقارَ مسوّدته
-- فيتبعه الإسقاط.
grant update (markaz, property_type, rooms, bathrooms, finishing, floor,
              area_size, area_unit)
  on listings.listing to akar_listings;

commit;
