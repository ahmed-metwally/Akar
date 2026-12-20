-- 0005_property_area.sql — العقارُ يُعلَّق على شجرة مصر الإدارية
--
-- **المركزُ كان نصّاً حرّاً.** يكفي ستةَ عشر اسماً يكتبها مُدخِلٌ واحد، ويسقط
-- على ٣٦٥ مركزاً و٥٧١٦ قرية: النصُّ الحرُّ يُكتب «الزقازيق» و«زقازيق»
-- و«الزقازيق‌» بمسافةٍ لاصقة — فيصير للمكان الواحد ثلاثُ صفحات، ولا تجمعها
-- مطابقةٌ نصّية لأنها ثلاثةُ نصوصٍ مختلفة فعلاً.
--
-- وصفحةٌ لكل محافظةٍ ومركزٍ وقرية (MELK-0031) لا تُبنى على نصٍّ حر: الرابطُ
-- الثابت يحتاج معرّفاً ثابتاً.
--
-- ═══ عمودان لا أربعة: `area_id` و`area_path` ═══
--
-- جُرِّبت ثلاثةُ أشكال:
--
-- ١) `governorate_id` و`markaz_id` و`village_id` أعمدةً ثلاثة. مقروءةٌ ومُفهرَسةٌ
--    ببساطة، **وتسقط على المستوى الرابع**: التوابعُ والعزب (MELK-0031) تحتاج
--    عموداً رابعاً وهجرةً تمسّ كلَّ استعلام. والترشيحُ «العقدةُ وما تحتها» يصير
--    `where X in (a, b, c)` — ثلاثةَ فهارس و`BitmapOr` في كل طلب.
--
-- ٢) `area_id` وحدَه، والأسلافُ تُحسب باستعلامٍ تكراريّ على `admin_area` وقتَ
--    القراءة. أنظفُ شكلاً، **وأغلى في المسار الحرج**: كلُّ صفحةِ بحثٍ تدفع
--    `WITH RECURSIVE` على ستة آلاف صفٍّ قبل أن تلمس إعلاناً واحداً.
--
-- ٣) **المختار**: `area_id` للعقدة نفسِها — وهو ما يُعرض ويُربط به — و
--    `area_path text[]` يحمل العقدةَ وأسلافَها، بفهرس GIN. فيصير الترشيحُ
--    شرطاً واحداً `area_path @> array['EG13']`، ويمتدّ إلى المستوى الرابع بلا
--    عمودٍ جديد ولا تغييرِ استعلام.
--
-- **والمسارُ مُشتقٌّ لا مُدخَل**: يملؤه المحفِّزُ من `admin_area`، فلا يكتبه أحدٌ
-- بيده ولا ينحرف عن الشجرة.
--
-- و`markaz` النصّيُّ **يبقى مهجوراً**: حذفُه في هذه الجولة يكسر مسارَ القراءة
-- وأمرَ الإدخال معاً، وهجرةٌ تكسر ما يعمل ليست تحسيناً. يُحذف حين لا يقرؤه أحد.

begin;

-- ═════════════ ١ · العمودان ═════════════
alter table catalog.property
  add column if not exists area_id   text references catalog.admin_area(id),
  add column if not exists area_path text[];

comment on column catalog.property.area_id is
  'العقدةُ التي يقع فيها العقار في شجرة مصر الإدارية — أعمقُ ما يُعرف: قريةٌ '
  'إن عُرفت، وإلا فالمركز. تحلّ محلّ `markaz` النصّي (MELK-0031).';

comment on column catalog.property.area_path is
  'العقدةُ وأسلافُها، مُشتقّةً بمحفِّزٍ من `admin_area`. وجودُها هو ما يجعل '
  '«إعلاناتُ هذه المحافظة» شرطاً واحداً بفهرس GIN بدل استعلامٍ تكراريٍّ في كل '
  'طلب. ولا تُكتب بيد.';

comment on column catalog.property.markaz is
  'مهجور (MELK-0031): يحلّ محلّه `area_id`. يبقى حتى لا يقرأه أحدٌ ثم يُحذف.';

create index if not exists property_area_path_idx
  on catalog.property using gin (area_path);

create index if not exists property_area_idx
  on catalog.property (area_id);

-- ═════════════ ٢ · المسارُ يُشتقّ، ولا يُكتب ═════════════
-- **بـ`security definer`**: المحفِّزُ يقرأ `catalog.admin_area`، ودورُ الخدمة
-- يملك `select` عليها — لكنّ المحفِّزَ يعمل بصلاحية **مُنفِّذ الجملة**، ودورُ
-- الهجرات هو من سيُشغّله في الملء أدناه. والتأهيلُ `public.` لازمٌ لأن
-- `search_path` مضبوطٌ على `pg_catalog` وحده في الخدمات.
create or replace function catalog.property_area_path()
returns trigger language plpgsql security definer
set search_path = catalog, public, pg_temp as $$
declare
  v_path text[] := '{}';
  v_node text := new.area_id;
  v_guard int := 0;
begin
  if v_node is null then
    new.area_path := null;
    return new;
  end if;

  -- **بحارسِ عمقٍ لا بثقةٍ في الشجرة.** حلقةٌ في `parent_id` — عقدةٌ أبوها
  -- حفيدُها — تُعلِّق الإدراجَ إلى الأبد بلا خطأ. والشجرةُ اليوم ثلاثةُ
  -- مستويات وقد تصير أربعة، فستٌّ سقفٌ واسعٌ وآمن.
  while v_node is not null and v_guard < 6 loop
    v_path := v_path || v_node;
    select parent_id into v_node from catalog.admin_area where id = v_node;
    v_guard := v_guard + 1;
  end loop;

  if v_guard >= 6 then
    raise exception 'حلقةٌ في شجرة المناطق عند العقدة %', new.area_id;
  end if;

  new.area_path := v_path;
  return new;
end $$;

drop trigger if exists property_area_path_fill on catalog.property;
create trigger property_area_path_fill
  before insert or update of area_id on catalog.property
  for each row execute function catalog.property_area_path();

-- ═════════════ ٣ · ملءُ ما هو قائم ═════════════
-- **المطابقةُ بالاسم مرةً واحدةً هنا، ولا تتكرر**: ما بعد هذه الهجرة يُدخَل
-- بـ`area_id` مباشرةً. والمطابقةُ تُجرَّد من بادئتي «مركز» و«قسم» لأن الاسمَ
-- في الشجرة «مركز أبوكبير» وفي العمود النصّي «أبوكبير».
--
-- ومحصورةٌ في الشرقية (`EG13`) بقصد: العمودُ النصّيُّ وُلد تحت MELK-0013 حين
-- كان السوقُ محافظةً واحدة، فكلُّ صفٍّ فيه من الشرقية. وتوسيعُ المطابقة إلى
-- مصر كلِّها يجعل «الزقازيق» تُطابق مركزاً في محافظةٍ أخرى يحمل اسماً قريباً.
update catalog.property p
   set area_id = a.id
  from catalog.admin_area a
 where p.area_id is null
   and a.level = 2
   and a.parent_id = 'EG13'
   and btrim(regexp_replace(a.name_ar, '^(مركز|قسم)\s+', '')) = btrim(p.markaz);

-- **ويفشل بصوتٍ على ما لم يُطابَق.** صفٌّ بلا عقدةٍ يختفي من كل صفحةٍ جغرافية
-- بلا خطأ — وهو أسوأ من خطأ، لأنه يُقرأ «لا إعلاناتِ هنا» لا «عطبٌ عندنا».
do $$
declare orphan int; sample text;
begin
  select count(*), min(markaz) into orphan, sample
    from catalog.property where area_id is null;

  if orphan > 0 then
    raise exception using
      message = format('توقّفت الهجرة: %s عقاراً بلا عقدةٍ في شجرة المناطق.', orphan),
      detail  = format('أولُها مركزُه «%s»، ولا يوافق اسماً في مراكز الشرقية.', sample),
      hint    = 'ابدأ بقاعدةٍ نظيفة، أو أضف `area_id` لتلك الصفوف بيدك قبل الهجرة.';
  end if;
end $$;

-- والعقارُ لا يكون بلا عقدةٍ بعد اليوم.
alter table catalog.property
  alter column area_id set not null;

-- وصلاحيةُ الكتابة على العمودين: `0002` منح الجدولَ كاملاً لدور `catalog`،
-- فلا يلزم منحٌ جديد. و`area_path` يملؤه المحفِّز، فلا يُمنع منعاً صريحاً —
-- المحفِّزُ يدهس ما يُكتب فيه على كل حال.

commit;
