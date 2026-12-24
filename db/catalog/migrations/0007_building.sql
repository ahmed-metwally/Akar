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
-- **٢ · ولا يُدمج مبنيان آلياً أبداً.** الدمجُ فعلُ مراجِع، لأن دمجاً خاطئاً
-- **ينقل عقارَ إنسانٍ تحت مبنى غيرِه** ولا يملك المالكُ ردَّه. وتشابهُ الاسم
-- والقربُ المكانيُّ أمارتان لا دليلان: برجان متلاصقان باسمٍ واحدٍ شائعٌ في
-- مصر. **والمدموجُ لا يُحذف**: يحمل `merged_into` ويبقى، فتبقى إحالاتُه صالحةً
-- ويبقى الدمجُ قابلاً للنقض.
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
  merged_by    uuid        references identity.app_user(id),

  created_by   uuid        not null references identity.app_user(id),
  created_at   timestamptz not null default now(),

  -- والدمجُ إمّا تامٌّ بأطرافه الثلاثة أو لم يقع: نصفُ دمجٍ أثرٌ لا يُقرأ.
  constraint building_merge_complete check (
    (merged_into is null and merged_at is null and merged_by is null)
    or (merged_into is not null and merged_at is not null and merged_by is not null)
  ),
  -- ولا يُدمج المبنى في نفسه.
  constraint building_merge_not_self check (merged_into is distinct from id)
);

comment on table catalog.building is
  'المبنى: دبوسٌ وعنوانٌ نصّيٌّ ومركز. يُنشئه أولُ مُعلِنٍ لا يجده ضمنَ إدخال '
  'عقاره، ولا يُدمج آلياً — الدمجُ فعلُ مراجِعٍ قابلٌ للنقض (merged_into).';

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

commit;
