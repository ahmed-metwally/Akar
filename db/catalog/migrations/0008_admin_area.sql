-- 0008_admin_area.sql — شجرةُ مصر الإدارية: الجدولُ وحدوده
--
-- **صفحةٌ لكل محافظةٍ ومركزٍ وقرية، لمصر كلِّها** (قرارُ مالك المنتج، 16
-- ديسمبر 2026). وكان المركزُ عموداً نصّياً حرّاً على العقار — يكفي ستة عشر
-- اسماً مكتوبةً بيد، ولا يكفي ٣٦٥ مركزاً و٥٧١٦ قرية: النصُّ الحرُّ يُكتب
-- «الزقازيق» و«زقازيق» و«الزقازيق » فيصير للمكان ثلاثُ صفحات.
--
-- **وهذا ينقض جغرافيا MELK-0013 لا مقياسَه**: السوقُ كان محافظةً واحدة،
-- وصار مصر. ومقياسُ القتل يبقى سيولةَ الشرقية بقرار المالك نفسِه — فلا
-- يُقاس النجاحُ بعدد الصفحات. والتفصيل في MELK-0031.
--
-- ═══ ولماذا في `catalog` ═══
-- **المعجمُ تملكه القاعدة، والعقارُ يشير إليه بمفتاح** — وهذا قرارٌ قائم. وكان
-- أولَ بنائه في `public` بحجّة أن `listings` و`discovery` تقرآنه أيضاً؛ وتلك
-- الحجّة ساقطة: **كلتاهما تحمل إسقاطاً محلياً** (`area_id` و`area_path` على
-- الإعلان)، ولا تحتاج الاسمَ إلا طبقةُ الإثراء وهي تعمل على اتصال `catalog`
-- أصلاً. فوضعُه في `public` كان يُنشئ جدولاً منصّياً بلا موجب.
--
-- **والكتابةُ للهجرات وحدَها**: شجرةُ مصر الإدارية لا يغيّرها تطبيق، ومنحُ
-- الكتابة يعني أن سكربتَ استيرادٍ يستطيع أن يُنشئ «مركزاً» لا وجودَ له فتُفهرَس
-- صفحتُه. والتصحيحُ صفٌّ في هجرة.
--

begin;

create table if not exists catalog.admin_area (
  id        text primary key,
  level     smallint not null check (level between 1 and 4),
  parent_id text references catalog.admin_area(id),
  name_ar   text not null check (btrim(name_ar) <> ''),
  name_en   text not null check (btrim(name_en) <> ''),
  slug      text not null check (slug ~ '^[a-z0-9-]+$'),
  lat       numeric(9,6),
  lon       numeric(9,6)
);

comment on table catalog.admin_area is
  'شجرةُ مصر الإدارية: محافظة ← مركز/قسم ← قرية/شياخة ← تابع (لم يُملأ بعد). '
  'بياناتٌ مرجعية من Open Admin Data بترخيص CC-BY-4.0.';

-- **الفرادةُ داخل الأب لا في الشجرة كلِّها.** «الرياض» قريةٌ في أبوكبير
-- وقريةٌ في مركزٍ آخر، ولا تعارضَ بينهما: المسارُ `/eg/sharkia/abu-kabir/riyad`
-- يفصلهما. وفرادةٌ عامةٌ كانت ستُجبرنا على لواحقَ قبيحةٍ في ٥٧١٦ رابطاً.
create unique index if not exists admin_area_slug_idx
  on catalog.admin_area (coalesce(parent_id, ''), slug);

create index if not exists admin_area_parent_idx on catalog.admin_area (parent_id, name_ar);
create index if not exists admin_area_level_idx  on catalog.admin_area (level);

-- **والمستوى يوافق أباه.** قريةٌ أبوها محافظةٌ تكسر كلَّ مسارٍ يُبنى من
-- الشجرة، ولا يظهر ذلك إلا حين تُفتح صفحةٌ ناقصةُ الجذر.
create or replace function catalog.admin_area_level_follows_parent()
returns trigger language plpgsql as $$
declare v_parent_level smallint;
begin
  if new.parent_id is null then
    if new.level <> 1 then
      raise exception 'عقدةٌ بلا أبٍ يجب أن تكون محافظة (level=1)، لا %', new.level;
    end if;
    return new;
  end if;
  select level into v_parent_level from catalog.admin_area where id = new.parent_id;
  if v_parent_level is null then
    raise exception 'أبٌ غيرُ موجود: %', new.parent_id;
  end if;
  if new.level <> v_parent_level + 1 then
    raise exception 'المستوى % لا يتبع أباً مستواه %', new.level, v_parent_level;
  end if;
  return new;
end $$;

drop trigger if exists admin_area_level_check on catalog.admin_area;
create trigger admin_area_level_check
  before insert or update on catalog.admin_area
  for each row execute function catalog.admin_area_level_follows_parent();

-- ═════════════ الحدود ═════════════
-- **مرجعٌ مفتوحُ القراءة.** لا RLS: لا صفَّ يخصّ شخصاً، وأسماءُ قرى مصر ليست
-- سرّاً. و`rls_enforcement_problems()` يُبلّغ عن جدولٍ بلا RLS، فيُستثنى هذا
-- صراحةً في الفاحص بدل أن يُلبَس سياسةً لا معنى لها.
-- **لدور `catalog` وحدَه.** وكان يُمنح لكل أدوار الخدمات حين كان في `public`؛
-- وبعد انتقاله إلى مخطط مالكه صار ذلك المنحُ هو بعينه العبورَ الذي يمنعه
-- MELK-0022 — فسقط، وسقط معه استثناؤه في الفاحص.
-- **والسحبُ صريحٌ قبل المنح، وهو اللازم لا الزائد.** `alter default privileges`
-- في سلسلة الخدمة يمنح `insert, update` لكل جدولٍ جديدٍ في المخطط تلقائياً —
-- فالمرجعُ **وُلد قابلاً للكتابة**، وكتب فيه دورُ الخدمة صفّاً وهمياً فعلاً في
-- أول تشغيلٍ للفحص. ولولا فحصٌ يحاول الكتابة لمرّ ذلك صامتاً: سكربتُ استيرادٍ
-- يُنشئ «مركزاً» لا وجودَ له، فتُفهرَس صفحتُه ويُسنَد إليه عقار.
revoke insert, update, delete, truncate on catalog.admin_area from akar_catalog;
grant select on catalog.admin_area to akar_catalog;

commit;
