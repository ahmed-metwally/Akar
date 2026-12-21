-- 0006_tabi_free_text.sql — التابعُ نصٌّ حرٌّ مطبَّعٌ للمطابقة
--
-- تذكرة #146 · MELK-0034 · يُكمِل MELK-0033 (القرية) و MELK-0030 (المركز).
--
-- ═══════════ لماذا لا معجمَ هنا ═══════════
-- `0005` قَبِل معجمَ القرى **لأن عددَه طابق الرقم الرسمي المنشور بالضبط**. وهذا
-- التحقّقُ غيرُ متاحٍ للتوابع أصلاً: لا قائمةَ رسميةً مغلقةً لها، وعددُها بالآلاف.
--
-- **ومعجمٌ ناقصٌ هنا يمنع مالكاً من كتابة عنوانه الصحيح** — وهو منعُ نشرٍ يخالف
-- MELK-0013، لا نقصُ بيانات. فما لا يُحقَّق لا يُكتب قائمةً مغلقة.
--
-- ═══════════ والتطبيعُ شرطُ صحّة القرار لا تحسينٌ عليه ═══════════
-- نصٌّ حرٌّ بلا تطبيع يُعيد عطبَ MELK-0030 من بابٍ آخر: «نجع الشيخ أحمد» و«نجع
-- الشيخ احمد» موضعان في القاعدة، وأحدُهما لا يُرى أبداً.
--
-- **والتشكيلُ يُحذف بأحرفه لا بـ `\uXXXX`**: صيغةُ الهروب هذه ليست من صيغ regex في
-- PostgreSQL، فصنفٌ مكتوبٌ بها **لا يُطابق شيئاً ويمرّ بلا خطأ** — عطبٌ صامتٌ في
-- أداةِ منعِ العطبِ الصامت نفسِها.
--
-- **والعمودُ مُولَّدٌ لا محسوبٌ في التطبيق**: حسابُه في الخدمة يعني أن كاتباً واحداً
-- ينسى التطبيعَ فيُخزَّن صفٌّ لا يُطابَق — والقاعدةُ لا تنسى.

begin;

create or replace function catalog.normalize_arabic(t text)
  returns text
  language sql
  immutable
  returns null on null input
as $$
  select nullif(
    regexp_replace(
      translate(
        translate(lower(trim(t)), 'ًٌٍَُِّْـ', ''),
        'أإآٱةىؤئ', 'ااااهيوي'
      ),
      '\s+', ' ', 'g'
    ),
    ''
  );
$$;

comment on function catalog.normalize_arabic(text) is
  'تطبيعٌ عربيٌّ للمطابقة لا للعرض: همزات ← ا · ة ← ه · ى ← ي · حذف التشكيل والتطويل · طيُّ المسافات (MELK-0034).';

-- **اختياريٌّ كالقرية**: الإلزامية أربعٌ بقرار (MELK-0016)، وكلُّ حقلٍ إلزامي جديد
-- خصمٌ من المؤشر الحاكم.
alter table catalog.property
  add column if not exists tabi text,
  add column if not exists tabi_normalized text
    generated always as (catalog.normalize_arabic(tabi)) stored;

comment on column catalog.property.tabi is
  'التابع (نجع/عزبة/كفر) تحت القرية — نصٌّ حرٌّ يُعرض كما كتبه المالك. ليس وجهَ فلترةٍ ولا وحدةَ قياس (MELK-0034).';

comment on column catalog.property.tabi_normalized is
  'صورةُ tabi المطبَّعة — عليها تجري المطابقةُ والبحث. مُولَّدةٌ في القاعدة كي لا ينساها كاتب.';

-- **وطولٌ محدودٌ لا مفتوح**: الحقلُ الحرُّ بلا حدٍّ يصير صندوقَ ملاحظات، فيُكتب فيه
-- رقمُ هاتفٍ أو وصفُ عقارٍ — ويلتفّ على MELK-0003 (قناةُ التواصل داخل المنصة).
do $$
begin
  if not exists (select 1 from pg_constraint where conname = 'property_tabi_len') then
    alter table catalog.property
      add constraint property_tabi_len check (tabi is null or length(tabi) between 2 and 60);
  end if;
end $$;

-- **والتابعُ لا يُذكر بلا قرية**: نجعٌ بلا قريةٍ عنوانٌ لا يُبلَغ، والمركزُ وحده
-- أخشنُ من أن يحدّده. فيُقيَّد الترتيبُ لا المحتوى.
do $$
begin
  if not exists (select 1 from pg_constraint where conname = 'property_tabi_needs_village') then
    alter table catalog.property
      add constraint property_tabi_needs_village check (tabi is null or village is not null);
  end if;
end $$;

-- البحثُ يجري على المطبَّع وحده، فالفهرسُ عليه.
create index if not exists property_tabi_normalized_idx
  on catalog.property (village, tabi_normalized)
  where tabi_normalized is not null;

commit;
