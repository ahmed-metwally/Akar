# ListingPublished

عقدٌ منشورٌ بحمولته كما في `ARCHITECTURE.md` §6. **عيّنةٌ مودعة يستعملها الناشرُ والمستهلكُ معاً.**

**التصنيفاتُ بقيمها وقت الحدث** (§6)، فالمستهلكُ لا يسأل خدمةً أخرى. **والحقلُ الغائبُ غائبٌ لا صفر**: إعلانٌ بلا وسيطٍ لا يحمل `median` بقيمة 0 — وصفرٌ يدخل الحسابَ وغيابٌ لا يدخله.

## المسارُ العادي

```json
{
  "event_id": "00000000-0000-4000-8000-000000000006",
  "schema_version": 1,
  "listing_id": "44444444-4444-4444-8444-444444444444",
  "property_id": "22222222-2222-4222-8222-222222222222",
  "building_id": "88888888-8888-4888-8888-888888888888",
  "lister_id": "11111111-1111-4111-8111-111111111111",
  "seller_type_at_event": "owner",
  "markaz_at_event": "الزقازيق",
  "purpose": "sale",
  "price": "1850000.00",
  "market_period_id": "99999999-9999-4999-8999-999999999999",
  "on_market_since": "2026-12-24T18:04:00Z",
  "listing_seq": 1,
  "at": "2026-12-24T18:04:00Z"
}
```

## موقعٌ تقريبيٌّ بلا دبوس — `building_id` غائبٌ لا null-محسوب

```json
{
  "event_id": "00000000-0000-4000-8000-000000000007",
  "schema_version": 1,
  "listing_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  "property_id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
  "lister_id": "11111111-1111-4111-8111-111111111111",
  "seller_type_at_event": "owner",
  "markaz_at_event": "أبوكبير",
  "purpose": "sale",
  "price": "900000.00",
  "market_period_id": "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
  "on_market_since": "2026-12-24T18:05:00Z",
  "listing_seq": 1,
  "at": "2026-12-24T18:05:00Z"
}
```

## عقارٌ بخصائصَ اختياريةٍ غائبة — الحقلُ **غائبٌ** لا صفر

```json
{
  "event_id": "00000000-0000-4000-8000-000000000008",
  "schema_version": 1,
  "listing_id": "dddddddd-dddd-4ddd-8ddd-dddddddddddd",
  "property_id": "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee",
  "building_id": "88888888-8888-4888-8888-888888888888",
  "lister_id": "11111111-1111-4111-8111-111111111111",
  "seller_type_at_event": "owner",
  "markaz_at_event": "بلبيس",
  "purpose": "rent",
  "price": "6000.00",
  "market_period_id": "ffffffff-ffff-4fff-8fff-ffffffffffff",
  "on_market_since": "2026-12-24T18:06:00Z",
  "listing_seq": 2,
  "at": "2026-12-24T18:06:00Z"
}
```

## إصدارُ مخططٍ أقدم — يُقرأ من الأرشيف ويُفهَم: بلا building_id ولا market_period_id

```json
{
  "event_id": "00000000-0000-4000-8000-000000000009",
  "schema_version": 1,
  "listing_id": "a1a1a1a1-a1a1-4a1a-8a1a-a1a1a1a1a1a1",
  "property_id": "b1b1b1b1-b1b1-4b1b-8b1b-b1b1b1b1b1b1",
  "lister_id": "11111111-1111-4111-8111-111111111111",
  "seller_type_at_event": "owner",
  "markaz_at_event": "فاقوس",
  "purpose": "sale",
  "price": "700000.00",
  "listing_seq": 1,
  "at": "2026-11-01T10:00:00Z"
}
```
