-- أقسامُ العقارات: عشرون قسماً بدل ستة (MELK-0057 · #284).
--
-- المعجمُ كان ستةَ أنواع (`0001_init.sql`)، والسوقُ يبحث بأقسامٍ أكثر: صيدليةٌ
-- ومكتبٌ وعمارةٌ وكشك… وكلُّ قسمٍ هنا قيمةٌ تُضاف إلى `property_type` لا جدولٌ
-- جديد: النوعُ وسمٌ على العقار، والبحثُ يُرشِّح به كما يُرشِّح بالستة.
--
-- **إضافةٌ لا تعديل**: لا قيمةَ قائمةٌ تُحذف ولا يُعاد تسميتُها، فلا عقارَ قائمٌ
-- يتغيّر ولا إعلانَ يسقط من البحث. و`if not exists` تجعل الإعادةَ آمنة.
--
-- **ولا تُستعمل قيمةٌ جديدةٌ في هذا الملف**: Postgres يمنع استعمالَ قيمةٍ أُضيفت
-- إلى enum قبل إيداع المعاملة التي أضافتها.

alter type property_type add value if not exists 'building';
alter type property_type add value if not exists 'pharmacy';
alter type property_type add value if not exists 'office';
alter type property_type add value if not exists 'studio';
alter type property_type add value if not exists 'room';
alter type property_type add value if not exists 'kiosk';
alter type property_type add value if not exists 'rest_house';
alter type property_type add value if not exists 'warehouse';
alter type property_type add value if not exists 'compound';
alter type property_type add value if not exists 'workshop';
alter type property_type add value if not exists 'farm';
alter type property_type add value if not exists 'factory';
alter type property_type add value if not exists 'station';
alter type property_type add value if not exists 'tower';
