-- 0019_markaz_derived_from_area.sql — اسمُ المركز يُشتقّ من العقدة، ومصرُ كلُّها تُنشَر
--
-- MELK-0038 (الجغرافيا مصرُ كلُّها) · MELK-0030 (المعجمُ في القاعدة) · MELK-0031.
--
-- ═══ ما كان ═══
--
-- `0004` قيّد `property.markaz` بمفتاحٍ أجنبيٍّ إلى `catalog.markaz` — معجمِ
-- الشرقية وحدَها (17 مركزاً). وعلّتُه صحيحة: كان `markaz` نصّاً حرّاً، و«أبو كبير»
-- بمسافةٍ تُخزَّن بلا شكوى ثم لا تُرى أبداً.
--
-- ═══ وما صار ═══
--
-- **MELK-0038 نقض النطاقَ ونصّ على العلّة نفسِها**: «ومعجمٌ محصورٌ يمنع نشراً…
-- يمنع مالكاً خارجها من الإعلان أصلاً». والقيدُ بقي، فكلُّ عقارٍ في ستٍّ وعشرين
-- محافظةً يسقط بـ`property_markaz_fk` — والشجرةُ فيها 380 مركزاً و5843 قرية.
--
-- **والضمانُ انتقل إلى العقدة قبل هذه الهجرة**: `area_id` إلزاميٌّ ومقيَّدٌ بـ
-- `catalog.admin_area` (`0010`)، والاسمُ يُشتقّ منه في الكود (`resolve_area`).
-- فالمفتاحُ النصّيُّ لم يعد يحرس شيئاً — إلا أنه يمنع ما قرّر المنتجُ فتحَه.
--
-- ═══ وما تفعله ═══
--
-- 1. تُسقط `property_markaz_fk`.
-- 2. **ولا تُرخي الضمان بل تُشدّده**: المُحفِّزُ الذي يملأ `area_path` من العقدة
--    يشتقّ اسمَ المركز منها أيضاً — عقدةُ المستوى الثاني في المسار، مجرَّدةً من
--    «مركز» و«قسم»، **بنفس قاعدة `resolve_area`**. فإن غاب الاسمُ مُلئ، وإن خالف
--    المشتقَّ **رُفض الإدراج** لا خُزِّن. فالخطأُ يبقى مستحيلاً لا مُكتشَفاً —
--    في مصر كلِّها لا في محافظةٍ واحدة.
-- 3. وتفشل بصوتٍ إن وُجد صفٌّ قائمٌ يخالف المشتقّ.
--
-- **و`catalog.markaz` يبقى**: `catalog.village` يشير إليه (`0005`)، ومعجمُ القرى
-- النصّيُّ خارج هذه الهجرة. و`property_village_fk` مركّبٌ على (markaz, village)،
-- فلا يُفحص حين تغيب القرية — وهي غائبةٌ خارج الشرقية.

begin;

alter table catalog.property drop constraint if exists property_markaz_fk;

create or replace function catalog.property_area_path()
returns trigger language plpgsql security definer
set search_path = catalog, public, pg_temp as $$
declare
  v_path text[] := '{}';
  v_node text := new.area_id;
  v_guard int := 0;
  v_markaz text;
begin
  if v_node is null then
    new.area_path := null;
    return new;
  end if;

  -- **بحارسِ عمقٍ لا بثقةٍ في الشجرة** (`0010`): حلقةٌ في `parent_id` تُعلِّق
  -- الإدراجَ إلى الأبد بلا خطأ.
  while v_node is not null and v_guard < 6 loop
    v_path := v_path || v_node;
    select parent_id into v_node from catalog.admin_area where id = v_node;
    v_guard := v_guard + 1;
  end loop;

  if v_guard >= 6 then
    raise exception 'حلقةٌ في شجرة المناطق عند العقدة %', new.area_id;
  end if;

  new.area_path := v_path;

  -- **اسمُ المركز من العقدة لا من المُنادي.** عقدةُ المستوى الثاني في المسار،
  -- وإلا فالعقدةُ نفسُها — كـ`resolve_area` حرفاً بحرف.
  select btrim(regexp_replace(a.name_ar, '^(مركز|قسم)\s+', ''))
    into v_markaz
    from catalog.admin_area a
   where a.id = any(v_path)
   order by (a.level = 2) desc, a.level desc
   limit 1;

  if new.markaz is null or btrim(new.markaz) = '' then
    new.markaz := v_markaz;
  elsif btrim(new.markaz) <> v_markaz then
    raise exception using
      errcode = '23514',
      message = format('المركزُ «%s» لا يوافق العقدة %s، ومركزُها «%s»',
                       new.markaz, new.area_id, v_markaz);
  end if;

  return new;
end $$;

-- **ويُطلَق على تعديل الاسم أيضاً**: `update ... set markaz` بلا `area_id` كان
-- يمرّ بلا فحص، فيصير الاسمُ والعقدةُ قصّتين.
drop trigger if exists property_area_path_fill on catalog.property;
create trigger property_area_path_fill
  before insert or update of area_id, markaz on catalog.property
  for each row execute function catalog.property_area_path();

-- ═════════════ ما هو قائم ═════════════
-- **يفشل بصوتٍ لا يُصلح بصمت**: صفٌّ يخالف اسمُه عقدتَه عطبٌ سبق هذه الهجرة،
-- وتصحيحُه بلا سؤالٍ يُخفي من أين جاء.
do $$
declare bad int; sample text;
begin
  select count(*), min(p.id::text || ' «' || p.markaz || '»')
    into bad, sample
    from catalog.property p
   where p.markaz is distinct from (
     select btrim(regexp_replace(a.name_ar, '^(مركز|قسم)\s+', ''))
       from catalog.admin_area a
      where a.id = any(p.area_path)
      order by (a.level = 2) desc, a.level desc
      limit 1);

  if bad > 0 then
    raise exception 'عقاراتٌ يخالف مركزُها عقدتَها: % (مثلاً %)', bad, sample;
  end if;
end $$;

comment on column catalog.property.markaz is
  'اسمُ المركز — **مُشتقٌّ من `area_id`** بالمُحفِّز (0019)، ويُرفض ما يخالفه. '
  'وكان مقيَّداً بمعجم الشرقية `catalog.markaz` حتى نقض MELK-0038 النطاق.';

commit;
