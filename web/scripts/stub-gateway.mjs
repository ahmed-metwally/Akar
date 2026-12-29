// بوّابةٌ بديلةٌ للفحص: تُجيب نقطتَي القراءة بحمولةٍ على شكل العقد.
//
// **ولمَ لزمت**: فحصُ العرض من الخادم كان يُشغَّل على منفذٍ ميت ويؤكّد **حالةَ
// الانقطاع** وحدها. فكان يمرّ أخضر على انحدارٍ يُرجع `null` دائماً، ويُحمِّر
// البوابةَ على مكدَّسٍ سليم — جُرِّب ببوّابةٍ قائمة فخرج `exit 1`. فلا تُثبَت
// صفحةٌ تعرض إعلاناً إلا بجوابٍ صحيحٍ تُقاس عليه.
//
// والحمولةُ **ليست نسخةً من منطق الواجهة**: حقولُها حقولُ العقد
// (`contracts/openapi.yaml`).
//
// ═══ وكان ذلك دعوى لا حقيقة ═══
//
// بدّل إيداعُ `89b279e` الحقلَ `approx_center` بـ`location` في العقد، **ولم
// يَلمس هذا الملفّ**. فبقيت الحمولةُ هنا تُرسل الاسمَ القديم — وهو بعينه شكلُ
// الافتراق الذي أخفى قسمَ الخريطة ساعةً — **وبقي الفحصُ أخضر**:
//
//   · `check:client` يقارن العقدَ بـ`schema.d.ts` المولَّد، وكلاهما سليم. وهذا
//     الملفُّ مكتوبٌ بيدٍ ولا يدخل تلك المقارنة.
//   · `check:ssr` يُفتّش في المُسلَّم عن «الزقازيق» و«جنيه» — وكلاهما يخرج من
//     `toCardView` لا من `toMapView`، والخريطةُ لم تكن في مساراته أصلاً.
//
// وكُتب في رأس هذا الملف «فإن تغيّر العقد سقط التوليد أولاً في check:client لا
// هنا» — وهو غيرُ صحيح: التوليدُ لا يمرُّ على حمولةٍ مكتوبةٍ بيد. فصارت
// `FIXTURES` تُصدَّر مع اسمِ مخططِ كلٍّ منها، و`check:client` يفحص مفاتيحَها
// في وجه `required` من العقد. **الدعوى صارت فحصاً.**
import { createServer } from "node:http";

export const FIXTURE_LISTING_ID = "2b7c1f4e-0000-4000-8000-00000000f1a1";
const FIXTURE_PROPERTY_ID = "2b7c1f4e-0000-4000-8000-00000000f1a2";

// سعران على العقار نفسه: تاريخُ السعر لا يظهر بنقطةٍ واحدة، وهو أظهرُ ما تميّزه
// هذه الصفحة — فيُفحص على إعلانٍ له تاريخ.
const PRICE_HISTORY = [
  { price: "1600000.00", observed_at: "2026-05-04T09:00:00Z" },
  { price: "1450000.00", observed_at: "2026-12-01T09:00:00Z" },
];

const SUMMARY = {
  listing_id: FIXTURE_LISTING_ID,
  // **ورقمُ الإعلان في `required`**، وكان غائباً عن هذه الحمولة منذ كُتبت: فكانت
  // صفحةُ الإعلان تُسلَّم من الخادم بـ«رقم الإعلان undefined» والفحصُ أخضر.
  reference: "100001",
  property_id: FIXTURE_PROPERTY_ID,
  purpose: "sale",
  price: "1450000.00",
  published_at: "2026-12-01T09:00:00Z",
  markaz: "الزقازيق",
  property_type: "apartment",
  area_size: "160.00",
  area_unit: "sqm",
  // **والأربعُ كلُّها في `required`** وإن كانت `nullable` (MELK-0016 §4): كان
  // المكتوبُ هنا `finish` والعقدُ يقول `finishing`، فكانت صفحةُ الإعلان تعرض
  // «غير متوفر» على تشطيبٍ مُرسَل — وهو كذبٌ لا خطأ.
  attributes: { rooms: 3, bathrooms: 2, finishing: "finished", floor: 4 },
  // الموضعُ الدقيق: `location` منذ قرارِ ٢٤ ديسمبر ٢٠٢٦، ولا `approx_radius_m`.
  location: { lat: 30.5877, lon: 31.5021 },
  // **معرّفُ غلافٍ لا مسارُ ملفّ** (تذكرة 255): البطاقةُ تبني منه عنوانَ
  // `/api/v1/listings/{id}/photos/{photo_id}`.
  cover_photo: "2b7c1f4e-0000-4000-8000-0000000c0ver",
  // أذِن المالكُ: فتظهر البطاقةُ بزرِّ واتساب. **والرقمُ ليس هنا** — يُطلب
  // عند الضغط من مسارٍ خلف المصادقة (تذكرة 263).
  contact_whatsapp: true,
};

const SECOND = {
  ...SUMMARY,
  listing_id: "2b7c1f4e-0000-4000-8000-00000000f1b1",
  reference: "100002",
  property_id: "2b7c1f4e-0000-4000-8000-00000000f1b2",
  purpose: "rent",
  price: "7500.00",
  markaz: "بلبيس",
  property_type: "house",
  // **و`location: null` قصداً**: المفتاحُ حاضرٌ وقيمتُه خاوية — وهي الحالةُ
  // المشروعةُ التي يجب أن يصمت عليها `toMapView`. فالجولةُ الحيّةُ تُثبت
  // الفرعين معاً: دبوسٌ لهذا الإعلان ولا دبوسَ لذاك، والقسمُ معروضٌ في الحالين.
  location: null,
  // **و`cover_photo: null` قصداً**: إعلانٌ بلا صورة حالةٌ مشروعة، والبطاقةُ
  // ترسم إطاراً بلا صورة. فالجولةُ تُثبت الفرعين: بطاقةٌ بغلافٍ وأخرى بغيره.
  cover_photo: null,
  // ولم يأذن: فالجولةُ تُثبت الفرعين — بطاقةٌ بزرِّ واتساب وأخرى بـ«التفاصيل».
  contact_whatsapp: false,
};

const AREA_COUNTS = [
  {
    id: "EG007", level: 1, parent_id: null, name_ar: "الشرقية",
    name_en: "Sharqia", slug: "sharqia", listing_count: 12,
    level_name: "محافظة",
  },
  {
    // **وواحدةٌ بصفر**: الشبكةُ تُسقطها، فالجولةُ تُثبت الإسقاطَ لا تدّعيه.
    id: "EG099", level: 1, parent_id: null, name_ar: "مطروح",
    name_en: "Matrouh", slug: "matrouh", listing_count: 0,
    level_name: "محافظة",
  },
];

const DETAIL = { ...SUMMARY, photos: [], price_history: PRICE_HISTORY };

function send(res, status, body) {
  const payload = JSON.stringify(body);
  res.writeHead(status, {
    "content-type": "application/json; charset=utf-8",
    "content-length": Buffer.byteLength(payload),
  });
  res.end(payload);
}

export function startStubGateway(port = 0) {
  const server = createServer((req, res) => {
    const url = new URL(req.url ?? "/", "http://127.0.0.1");

    if (url.pathname === "/api/v1/listings/search") {
      // المرشِّحُ غيرُ المدعوم يُرَدّ بـ400 كما ينصّ العقد، فيُفحص أنّ الواجهة
      // تفرّق بين «بحثُك غيرُ مدعوم» و«الخللُ عندنا».
      const type = url.searchParams.get("property_type");
      if (type !== null && !["apartment", "house", "villa", "building_land", "farm_land", "shop"].includes(type)) {
        return send(res, 400, { detail: "مرشِّحٌ لا تدعمه هذه الطبقة" });
      }
      const purpose = url.searchParams.get("purpose");
      const items = purpose ? [SUMMARY, SECOND].filter((i) => i.purpose === purpose) : [SUMMARY, SECOND];
      return send(res, 200, { page: 1, page_size: 20, has_next: false, items });
    }

    // **شجرةُ المناطق بعددها**: الرئيسيةُ تبني منها شبكتَها، وبغيرها يسقط
    // القسمُ من المُسلَّم فيمرّ حارسُه على صفحةٍ لا قسمَ فيها (تذكرة 257).
    if (url.pathname === "/api/v1/areas/with-listings") {
      return send(res, 200, { items: AREA_COUNTS });
    }

    const one = url.pathname.match(/^\/api\/v1\/listings\/([^/]+)$/);
    if (one) {
      if (one[1] === FIXTURE_LISTING_ID) return send(res, 200, DETAIL);
      return send(res, 404, { detail: "غير موجود" });
    }

    return send(res, 404, { detail: "لا مسار" });
  });

  return new Promise((resolve) => {
    server.listen(port, "127.0.0.1", () => {
      resolve({ server, port: server.address().port });
    });
  });
}

/**
 * الحمولاتُ المكتوبةُ بيدٍ، كلٌّ باسم مخططِها في العقد.
 *
 * **ولمَ تُصدَّر؟** لأن ما لا يُفحص يفترق. `check-client-current.sh` يقرأ هذه
 * القائمةَ ويقارن مفاتيحَ كلِّ حمولةٍ بـ`required` من `contracts/openapi.yaml`،
 * فإضافةُ حقلٍ إلى العقد أو إعادةُ تسميتِه تُحمِّر الفحصَ هنا كما تُحمِّره في
 * العميل المولَّد.
 */
export const FIXTURES = [
  { name: "SUMMARY", schema: "ListingSummary", value: SUMMARY },
  { name: "SECOND", schema: "ListingSummary", value: SECOND },
  { name: "DETAIL", schema: "ListingDetail", value: DETAIL },
];

// يُشغَّل مباشرةً: يطبع المنفذ على سطرٍ واحد ثم يبقى قائماً حتى يُقتَل.
if (process.argv[1] && process.argv[1].endsWith("stub-gateway.mjs")) {
  const { port } = await startStubGateway(Number(process.env.STUB_PORT ?? 0));
  process.stdout.write(`${port}\n`);
}
