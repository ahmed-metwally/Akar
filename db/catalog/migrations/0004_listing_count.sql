-- 0004_listing_count.sql — صيانةُ الإسقاط المحلي لعدد الإعلانات المنشورة
--
-- `public_listing_count` أُنشئ في `0002` ليحلّ محلّ سياسةٍ كانت تستعلم جدولَ
-- `listing` عبر الحدّ (MELK-0022). **وأُنشئ بلا ما يضبطه**: يبقى صفراً، فلا
-- يُقرأ العقارُ ولو نُشر إعلانُه — فتظهر البطاقةُ بلا مركزٍ ولا نوعٍ ولا مساحة.
--
-- وهذه الدالّةُ هي ما يضبطه. والقيمةُ تُحسب على اتصال `listings` ثم تُكتب هنا:
-- الخدمةُ واحدةٌ بمخططين (MELK-0022)، والمخططان لا ينضمّان.
--
-- ولماذا دالّة لا `update` مباشر: `property_write` تحصر الكتابة في المالك أو
-- في مُدخِلٍ إداريٍّ يسِم نفسَه — ولا أحدَ منهما حاضرٌ في مسار النشر. وإرخاءُ
-- السياسة ليَمرّ الإسقاط يفتح كتابةَ العقار كلِّه؛ والدالّةُ تكتب عموداً واحداً.

begin;

create or replace function catalog.set_public_listing_count(
  p_property uuid,
  p_count    int
) returns void
language plpgsql security definer set search_path = catalog, public, pg_temp as $$
begin
  if p_count is null or p_count < 0 then
    raise exception 'عددُ الإعلانات المنشورة لا يكون سالباً ولا فارغاً: %', p_count;
  end if;

  update catalog.property
     set public_listing_count = p_count
   where id = p_property;

  if not found then
    raise exception 'لا عقارَ بهذا المعرّف: %', p_property;
  end if;
end $$;

comment on function catalog.set_public_listing_count(uuid, int) is
  'تضبط الإسقاطَ المحلي وحدَه. تندَى من مسار النشر بعد حساب العدد على اتصال '
  '`listings` — فالمخططان لا ينضمّان (MELK-0022).';

revoke execute on function catalog.set_public_listing_count(uuid, int) from public;
grant execute on function catalog.set_public_listing_count(uuid, int) to akar_catalog;

commit;
