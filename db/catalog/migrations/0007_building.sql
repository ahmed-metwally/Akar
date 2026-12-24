-- 0007_building.sql — كيانُ المبنى، وربطُ العقار به
--
-- **كيانٌ لازمٌ لا تحسين.** قراران يعتمدان عليه: اختيارُ المُعلِن عقارَه **من
-- عقارات المبنى** (MELK-0001)، وحسابُ **وسيط المبنى** (MELK-0011). والمواصفةُ
-- تَعِد بالاختيار من المبنى و`property` بلا رابطٍ يحمله.
--
-- **وأهمُّ مما يبدو**: اختيارُ عقارٍ موجودٍ بدل إنشاء جديدٍ **هو فعلُ إزالة
-- التكرار نفسه**، وهو الأصلُ البيانيُّ الأول (MELK-0015 §2). وبغير المبنى **لا
-- توجد الشاشةُ التي يقع فيها هذا الفعل**.
--
-- ═══ من يُنشئه ومتى يُدمج — القرارُ المفتوح، محسوماً ═══
--
-- **١ · يُنشئه أولُ مُعلِنٍ لا يجد مبناه، ضمنَ إدخال العقار.** لا مسارَ «أنشئ
-- مبنى» منفصل: مبنىً بلا عقارٍ واحدٍ ضوضاءُ بياناتٍ تُفسد البحثَ ووسيطَ المبنى
-- بلا مقابل. والشاشةُ التي يقع فيها فعلُ إزالة التكرار هي شاشةُ **اختيارِ
-- العقار من عقارات المبنى**، لا شاشةُ إنشاءِ مبنى.
--
-- **٢ · والمنصةُ تمنع التكرارَ وتدمجه آلياً — لا مراجِعَ بشري** (قرارُ مالك
-- المنتج، 24 ديسمبر). وبوّابةٌ يحرسها إنسانٌ تُوقف أولَ مُعلِنٍ في منطقةٍ
-- جديدةٍ انتظاراً، وطابورُ المراجعة أضيقُ عنقٍ في المنتج أصلاً (MELK-0006).
--
-- **والآليُّ الآمنُ منعٌ لا دمجٌ بعديّ**: `find_or_create_building` تُطابق قبل
-- أن تُنشئ، فالمكرَّرُ لا يُولَد. وما يفلت تدمجه مهمةٌ دورية.
--
-- **والدمجُ لا يُحرّك عقارَ أحد.** هذا هو ما يجعل الآليَّ مقبولاً: المكرَّرُ
-- يحمل `merged_into` ويبقى، والقراءةُ تتبعه إلى الباقي — ولا يُكتب صفُّ عقارٍ
-- واحد. فدمجٌ خاطئ يُنقض بـ`update` واحدة، ولا شيءَ يُستعاد. **ولو نُقل العقارُ
-- فعلاً لصار النقضُ استعادةَ حالةٍ لا إلغاءَ إشارة** — وهناك يصير الآليُّ خطراً.
--
-- **٣ · والتفرُّد جزئيٌّ بقصد**: على (المبنى، الطابق، رقم الوحدة) **حيث توفّرت
-- الثلاثة**. وعقارٌ بلا رقمِ وحدةٍ ليس مكرَّراً بالضرورة، فقيدٌ مطلقٌ عليه
-- يمنع إدخالاً صحيحاً.

begin;

-- ═════════════ ١ · الكيان ═════════════
create table if not exists catalog.building (
  id           uuid primary key default gen_random_uuid(),

  -- **المركزُ من المعجم لا نصّاً حرّاً** (0004): المبنى عنوانٌ، وعنوانٌ بمركزٍ
  -- مكتوبٍ بيدٍ لا يُجمَع عليه وسيطٌ ولا تُبنى عليه صفحة.
  markaz       text        not null references catalog.markaz(name) on update cascade,

  -- عنوانٌ نصّيٌّ كما يقوله أهلُ المكان: «برج النيل» · «عمارة ٧ شارع الجلاء».
  -- ولا معجمَ له: أسماءُ المباني في مصر لا تُحصى، وقائمةٌ مغلقةٌ تمنع الصواب.
  address_text text        not null check (btrim(address_text) <> ''),

  -- الدبوسُ نقطةٌ لا مضلَّع: المبنى يُعرَّف بموضعه لا بحدوده، والمضلّعُ يحتاج
  -- مسحاً لا يملكه مُعلِن.
  pin          geography(Point, 4326) not null,

  -- **المدموجُ يبقى ولا يُحذف** (القرار ٢). و`null` تعني مبنىً قائماً بذاته.
  merged_into  uuid        references catalog.building(id),
  merged_at    timestamptz,
  -- **ومَن دمج يُكتب كما هو**: إنسانٌ بعينه، أو المنصةُ آلياً. ولا صفَّ
  -- مستخدمٍ وهميٍّ يُخترع للنظام — صفٌّ كهذا يظهر في كل عدٍّ وكل بحث، ويُقرأ
  -- بعد سنةٍ على أنه إنسان.
  merged_by    uuid        references identity.app_user(id),
  merged_by_system boolean not null default false,

  created_by   uuid        not null references identity.app_user(id),
  created_at   timestamptz not null default now(),

  -- والدمجُ إمّا تامٌّ بأطرافه الثلاثة أو لم يقع: نصفُ دمجٍ أثرٌ لا يُقرأ.
  constraint building_merge_complete check (
    (merged_into is null and merged_at is null
     and merged_by is null and merged_by_system is false)
    or (merged_into is not null and merged_at is not null
        -- فاعلٌ واحدٌ لا صفرٌ ولا اثنان: إنسانٌ **أو** المنصة.
        and (merged_by is not null) <> merged_by_system)
  ),
  -- ولا يُدمج المبنى في نفسه.
  constraint building_merge_not_self check (merged_into is distinct from id)
);

comment on table catalog.building is
  'المبنى: دبوسٌ وعنوانٌ نصّيٌّ ومركز. يُنشئه أولُ مُعلِنٍ لا يجده ضمنَ إدخال '
  'عقاره، والمنصةُ تمنع تكرارَه قبل الإنشاء وتدمج ما يفلت آلياً — بلا تحريكِ '
  'صفِّ عقارٍ واحد، فالنقضُ update واحدة (merged_into · merged_by_system).';

-- **فهرسٌ مكانيٌّ على الدبوس**: البحثُ عن مبنىً قريبٍ من دبوسِ المُعلِن هو
-- الطريقُ الوحيدُ إلى شاشة إزالة التكرار.
create index if not exists building_pin_gix on catalog.building using gist (pin);

-- والبحثُ بالمركز يسبق البحثَ بالقرب في أكثر الحالات.
create index if not exists building_markaz_idx on catalog.building (markaz);

-- ═════════════ ٢ · ربطُ العقار ═════════════
alter table catalog.property
  add column if not exists building_id uuid references catalog.building(id),
  add column if not exists floor_number integer,
  add column if not exists unit_number  text;

comment on column catalog.property.building_id is
  'المبنى الذي يقع فيه العقار، إن عُرف. و`null` مقصودةٌ لا ناقصة: '
  'فيلّا أو أرضٌ أو عقارٌ لم يجد صاحبُه مبناه بعد.';

-- **والعقاراتُ القائمةُ تبقى بلا مبنىً، بقرارٍ مكتوب لا بصمت.** إسنادُها إلى
-- مبانٍ مُستنتَجةٍ من القرب يصنع تكراراً بدل أن يزيله — وهو عكسُ غرض الكيان.
-- فتُترك `null`، ويُسنَد العقارُ حين يفتح صاحبُه شاشةَ المبنى.

-- ═════════════ ٣ · التفرُّد الجزئي ═════════════
--
-- **جزئيٌّ لأن الثلاثةَ قد لا تتوفّر**: `where` يجعل القيدَ صامتاً عن الصفوف
-- التي ينقصها أحدُها، فلا يمنع إدخالاً صحيحاً ولا يسمح بتكرارٍ تامّ.
--
-- **وقياسٌ يقول إن `where` هنا لا يغيّر القبول**: حذفُه يُبقي الطقمَ أخضر، لأن
-- `nulls distinct` الافتراضية في PostgreSQL تعتبر صفّين فيهما `null` مختلفين
-- أصلاً — فالعقارُ بلا رقمِ وحدةٍ يُقبل مرتين بالحالتين. فبقاؤه **لصِغَر الفهرس
-- وللإفصاح عن النية**، لا لأن القبولَ يتغيّر بدونه. وكُتب هذا لئلا يُقرأ
-- حذفُه يوماً بأنه لا يكسر شيئاً فيُحذف معه القصد — **ولئلا يُضاف
-- `nulls not distinct` ظنّاً أنه يشدّ القيد**، وهو يمنع عقاراتٍ صحيحةً بلا
-- رقمِ وحدة.
create unique index if not exists property_unit_in_building_uidx
  on catalog.property (building_id, floor_number, unit_number)
  where building_id is not null
    and floor_number is not null
    and unit_number is not null;

-- ═════════════ ٤ · RLS ═════════════
--
-- **المبنى عنوانٌ عامّ لا ملكٌ لأحد**: يقرؤه الجميع لأن شاشةَ إزالة التكرار
-- تعرض مبانيَ لم يُنشئها القارئ. والكتابةُ لمن أنشأه أو لإداريّ.
alter table catalog.building enable row level security;
alter table catalog.building force row level security;

drop policy if exists building_read on catalog.building;
create policy building_read on catalog.building for select using (true);

drop policy if exists building_insert on catalog.building;
create policy building_insert on catalog.building for insert
  with check (created_by = app_current_user());

drop policy if exists building_update on catalog.building;
create policy building_update on catalog.building for update
  using (created_by = app_current_user() or public.app_is_admin());

grant select, insert, update on catalog.building to akar_catalog;
-- **ولا حذف**: المدموجُ يبقى (القرار ٢)، والحذفُ ينقض ذلك بطريقٍ آخر.
revoke delete on catalog.building from akar_catalog;

-- ═════════════ ٥ · التطبيعُ للمطابقة ═════════════
--
-- **واسمُ المبنى يُطبَّع فوق التطبيع العربي**: «برج النيل» و«النيل» و«عمارة
-- النيل» مبنىً واحدٌ في كلام الناس، والبادئةُ نوعٌ لا اسم. فتُحذف قبل المطابقة
-- ولا تُحذف من العرض.
create or replace function catalog.normalize_building_name(t text)
  returns text language sql immutable returns null on null input as $$
  select nullif(btrim(regexp_replace(
           catalog.normalize_arabic(t),
           '^(برج|عماره|عمارة|مبنى|مبني|بيت|بلوك|عقار|كمبوند|كومبوند)\s+', '', 'g'
         )), '');
$$;

comment on function catalog.normalize_building_name(text) is
  'للمطابقة لا للعرض: تطبيعٌ عربيٌّ ثم حذفُ بادئة النوع (برج/عمارة/بلوك…). '
  'فـ«برج النيل» و«النيل» يتطابقان، ويبقى الاسمُ كما كتبه صاحبُه في العرض.';

alter table catalog.building
  add column if not exists name_normalized text
  generated always as (catalog.normalize_building_name(address_text)) stored;

create index if not exists building_name_norm_idx
  on catalog.building (markaz, name_normalized);

-- ═════════════ ٦ · عتبةُ المطابقة قيمةٌ مضبوطة لا ثابتٌ في الكود ═════════════
--
-- **رقمٌ في الكودِ هنا قرارُ منتجٍ مُخبَّأ**: نصفُ القطر يُشدّ أو يُرخى بالقياس
-- على السوق لا بإعادة نشر. و`setting` (#90) هو موضعُه.
--
-- **وبذرتُه في `db/migrations/0010` لا هنا**: `catalog.setting` يُنشَأ في
-- `0008_tunable_values` وهو في `POST_SERVICE_SERIES` — أي **بعد** سلاسل
-- الخدمات. فالبذرةُ هنا تسقط على جدولٍ لم يُخلق بعد.

-- ═════════════ ٧ · المطابقةُ قبل الإنشاء ═════════════
--
-- **هنا يقع منعُ التكرار**، لا في مهمةٍ بعدية. والمُعلِن لا يُسأل ولا ينتظر:
-- يكتب اسمَ مبناه ويضع دبوسَه، فإن كان المبنى موجوداً استُعمل، وإلا أُنشئ.
create or replace function catalog.find_or_create_building(
  p_markaz       text,
  p_address_text text,
  p_lon          double precision,
  p_lat          double precision
) returns uuid
language plpgsql
as $$
declare
  v_pin    geography(Point, 4326) := st_point(p_lon, p_lat)::geography;
  v_norm   text := catalog.normalize_building_name(p_address_text);
  v_radius numeric := catalog.setting('building_match_radius_m')::numeric;
  v_id     uuid;
begin
  -- **الاسمُ والقربُ معاً، لا أحدُهما.** القربُ وحدَه يجمع برجين متلاصقين،
  -- والاسمُ وحدَه يجمع «برج النيل» في الزقازيق بآخرَ في بلبيس.
  select b.id into v_id
    from catalog.building b
   where b.markaz = p_markaz
     and b.name_normalized = v_norm
     and b.merged_into is null
     and st_dwithin(b.pin, v_pin, v_radius)
   order by b.pin <-> v_pin
   limit 1;

  if v_id is not null then
    return v_id;
  end if;

  insert into catalog.building (markaz, address_text, pin, created_by)
  values (p_markaz, p_address_text, v_pin, app_current_user())
  returning id into v_id;
  return v_id;
end $$;

grant execute on function catalog.find_or_create_building(text, text, double precision, double precision)
  to akar_catalog;

-- ═════════════ ٨ · ودمجُ ما يفلت، آلياً ═════════════
--
-- يفلت المكرَّرُ حين يُكتب الاسمُ بصيغةٍ لا يجمعها التطبيع («النيل» و«النيل
-- الجديد»)، أو حين يسبق دبوسان بأكثر من نصف القطر ثم يُصحَّح أحدُهما.
--
-- **والباقي أقدمُهما إنشاءً** لا أكثرُهما عقارات: الأقدمُ له إحالاتٌ أكثرُ في
-- العالم خارج القاعدة — روابطُ ومحادثاتٌ ولقطاتُ شاشة.
create or replace function catalog.merge_duplicate_buildings()
  -- **بترتيب ما يُرجَع لا بعكسه**: `returning b.id, b.merged_into` يُعطي
  -- المدموجَ ثم الباقي. واسمُ عمودٍ يكذب على قارئه أسوأُ من غيابه.
  returns table (merged uuid, survivor uuid)
language plpgsql
as $$
declare
  v_radius numeric := catalog.setting('building_match_radius_m')::numeric;
begin
  return query
  with pairs as (
    select b.id as dup, keep.id as keep_id
      from catalog.building b
      join lateral (
        select k.id
          from catalog.building k
         where k.markaz = b.markaz
           and k.name_normalized = b.name_normalized
           and k.merged_into is null
           and k.created_at < b.created_at
           and st_dwithin(k.pin, b.pin, v_radius)
         order by k.created_at
         limit 1
      ) keep on true
     where b.merged_into is null
  )
  update catalog.building b
     set merged_into = p.keep_id,
         merged_at   = now(),
         -- فيُقرأ السجلُّ بعد سنةٍ فيُعرف أن المنصةَ دمجت لا إنسان.
         merged_by_system = true
    from pairs p
   where b.id = p.dup
  returning b.id, b.merged_into;
end $$;

grant execute on function catalog.merge_duplicate_buildings() to akar_catalog;

-- ═════════════ ٩ · والقراءةُ تتبع الدمج ═════════════
--
-- **فلا يُحرَّك صفُّ عقارٍ واحد.** العقارُ يبقى مشيراً إلى المبنى الذي أُنشئ
-- عليه، والقراءةُ تتبع `merged_into` إلى الباقي. وهذا ما يجعل النقضَ
-- `update` واحدةً لا استعادةَ حالة.
create or replace function catalog.building_canonical(p_id uuid) returns uuid
language sql stable as $$
  with recursive chain as (
    select id, merged_into, 1 as depth from catalog.building where id = p_id
    union all
    select b.id, b.merged_into, c.depth + 1
      from catalog.building b join chain c on b.id = c.merged_into
     where c.merged_into is not null and c.depth < 16
  )
  select id from chain where merged_into is null limit 1;
$$;

grant execute on function catalog.building_canonical(uuid) to akar_catalog;

commit;
