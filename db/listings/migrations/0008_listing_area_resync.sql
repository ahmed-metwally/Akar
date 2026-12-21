-- 0008_listing_area_resync.sql — إعادةُ مزامنة الإسقاط الجغرافي بعد تغيُّر المفاتيح
--
-- **الإسقاطُ المحليُّ يبلى حين يتغيّر أصلُه.** `catalog/0009` استبدل شجرةَ
-- المناطق بالمصدر الرسمي، **وغيّر كلَّ المفاتيح** (`EG1314` ← `EG007014`)،
-- وأعاد ربطَ العقارات بكود الجهاز. و`listings.listing` تحمل `area_id`
-- و`area_path` نسخةَ قراءةٍ عن العقار (MELK-0022) — فصارت تشير إلى عقدٍ لا
-- وجودَ لها.
--
-- **ولا مفتاحَ أجنبيَّ يكشف ذلك.** لا FK عبر الحدود بالتصميم، فالصفوفُ
-- الفاسدةُ لا تُوقِف شيئاً: تسقط من كلِّ ترشيحٍ جغرافيٍّ **صامتةً**، فتظهر
-- صفحةُ المركز فارغةً وفيها إعلاناتٌ منشورة. وهذا أسوأُ من الانكسار.
--
-- **والمزامنةُ بدور الهجرات**، وهو الوحيدُ الذي يرى المخططين — كما في `0007`.
-- ولا يُقاس عليه مسارُ التشغيل: هناك يكتب الإسقاطَ مسارُ النشر وحدَه.

begin;

-- غيرُ مشروطٍ بـ`is null` — خلافاً لملء `0007`. القيمُ الموجودةُ هي بعينها
-- الفاسدة، فشرطُ «الفارغ وحدَه» كان سيُبقيها على حالها.
update listings.listing l
   set area_id   = p.area_id,
       area_path = p.area_path
  from catalog.property p
 where p.id = l.property_id
   and (l.area_id is distinct from p.area_id
     or l.area_path is distinct from p.area_path);

-- **والمنشورُ لا يكون بلا عقدة** — نفسُ شرط `0006_listing_projection`، ويُعاد
-- فحصُه هنا لأن إعادةَ المزامنة قد تُفرغ ما كان مملوءاً لو فقد العقارُ عقدتَه.
do $$
declare v_broken int;
begin
  select count(*) into v_broken
    from listings.listing
   where status = 'published' and (area_id is null or area_path is null);
  if v_broken > 0 then
    raise exception 'إعلاناتٌ منشورةٌ بلا عقدةٍ جغرافية بعد إعادة المزامنة: %', v_broken
      using detail = 'عقاراتُها فقدت `area_id` عند استبدال الشجرة.',
            hint   = 'ابدأ بقاعدةٍ نظيفة، أو أصلح `catalog.property.area_id` ثم أعِد التشغيل.';
  end if;
end $$;

commit;
