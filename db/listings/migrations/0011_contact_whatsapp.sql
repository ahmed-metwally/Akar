-- 0011_contact_whatsapp.sql — واتساب المالك على إعلانه (تذكرة 263)
--
-- ═══ لماذا موافقةٌ لا منع ═══
--
-- MELK-0008 حسمها: «خروجُ الصفقة إلى واتساب لا يكلّف المنصة جنيهاً واحداً»،
-- لأن الإيرادَ يُحصَّل عند النشر لا عند البيع (MELK-0010). والمنعُ مكسورٌ
-- أصلاً — الرقمُ يُكتب بالحروف أو يُصوَّر بين صور الوحدة.
--
-- **والدافعُ المحفوظُ أن لا يتصل بالمالك ستون غريباً في منتصف الليل.** وذلك
-- لا يحتاج منعاً، يحتاج **أن لا يُعرض الرقمُ افتراضياً** — ولهذا `default
-- false` وعمودٌ فارغ: الصمتُ ليس إذناً.
--
-- ═══ ولماذا رقمٌ على الإعلان لا رقمُ الحساب ═══
--
-- **ليس نسخاً لرقم `identity`.** رقمُ الدخول يُثبت الهوية، ورقمُ واتساب قناةُ
-- تواصلٍ قد تختلف عنه — خطُّ العمل غيرُ خطِّ الموبايل الشخصيِّ عند كثيرين،
-- والمالكُ قد يريد واتساب على إعلانٍ دون آخر.
--
-- **وهو يُبقي الحدَّ نظيفاً**: جلبُه من `identity` يعني أن تقرأ البوّابةُ
-- خدمتين لتركيب حقلٍ واحد، ويضع رقمَ الدخول في مسارٍ عامٍّ لم يُعطَ له.
-- وهنا يملكه المُعلِنُ على إعلانه، ويمحوه بإلغاء الإذن.
--
-- **ولا يخرج في الفهرس**: الملخَّصُ يحمل الموافقةَ (نعم/لا) لا الرقم — وإرسالُ
-- الرقم إلى كلِّ زائرٍ هو بعينه الخيارُ الذي رفضه MELK-0008: «عرضُ الرقم
-- للجميع عند النشر».

begin;

alter table listings.listing
  add column if not exists contact_whatsapp boolean not null default false,
  add column if not exists contact_whatsapp_phone text;

-- **والإذنُ بلا رقمٍ زرٌّ لا يعمل.** القيدُ يمنع الحالةَ بدل أن تُكتشف في
-- المتصفح: `true` يستلزم رقماً، و`false` يستلزم محوَه — فإلغاءُ الإذن يمحو
-- البيان، ولا يبقى رقمٌ مخزَّنٌ بلا إذنٍ يبرّره.
alter table listings.listing
  drop constraint if exists listing_whatsapp_has_phone;
alter table listings.listing
  add constraint listing_whatsapp_has_phone check (
    (contact_whatsapp and contact_whatsapp_phone is not null)
    or (not contact_whatsapp and contact_whatsapp_phone is null)
  );

comment on column listings.listing.contact_whatsapp is
  'أذِن المالكُ بكشف واتساب لباحثٍ مسجَّل. افتراضُه false: الصمتُ ليس إذناً '
  '(MELK-0008).';
comment on column listings.listing.contact_whatsapp_phone is
  'رقمُ واتساب لهذا الإعلان — ليس رقمَ الدخول. لا يخرج في الفهرس، ولا يُكشف '
  'إلا لمسجَّلٍ على مسار التواصل.';

-- عمودا مسوّدةٍ يملكهما المُعلِن، كصفات عقاره. و`0005` سحب `update` عن
-- الجدول ومنح أعمدةً بعينها، فهذان منها.
grant update (contact_whatsapp, contact_whatsapp_phone)
  on listings.listing to akar_listings;

commit;
