// بوّابةٌ بديلةٌ للفحص: تُجيب نقطتَي القراءة بحمولةٍ على شكل العقد.
//
// **ولمَ لزمت**: فحصُ العرض من الخادم كان يُشغَّل على منفذٍ ميت ويؤكّد **حالةَ
// الانقطاع** وحدها. فكان يمرّ أخضر على انحدارٍ يُرجع `null` دائماً، ويُحمِّر
// البوابةَ على مكدَّسٍ سليم — جُرِّب ببوّابةٍ قائمة فخرج `exit 1`. فلا تُثبَت
// صفحةٌ تعرض إعلاناً إلا بجوابٍ صحيحٍ تُقاس عليه.
//
// والحمولةُ **ليست نسخةً من منطق الواجهة**: حقولُها حقولُ العقد
// (`contracts/openapi.yaml`)، فإن تغيّر العقد سقط التوليد أولاً في
// `check:client` لا هنا.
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
  property_id: FIXTURE_PROPERTY_ID,
  purpose: "sale",
  price: "1450000.00",
  published_at: "2026-12-01T09:00:00Z",
  markaz: "الزقازيق",
  property_type: "apartment",
  area_size: "160.00",
  area_unit: "sqm",
  attributes: { rooms: 3, bathrooms: 2, floor: 4, finish: "finished" },
  approx_center: { lat: 30.5877, lon: 31.5021 },
  approx_radius_m: 500,
};

const SECOND = {
  ...SUMMARY,
  listing_id: "2b7c1f4e-0000-4000-8000-00000000f1b1",
  property_id: "2b7c1f4e-0000-4000-8000-00000000f1b2",
  purpose: "rent",
  price: "7500.00",
  markaz: "بلبيس",
  property_type: "house",
};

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

// يُشغَّل مباشرةً: يطبع المنفذ على سطرٍ واحد ثم يبقى قائماً حتى يُقتَل.
if (process.argv[1] && process.argv[1].endsWith("stub-gateway.mjs")) {
  const { port } = await startStubGateway(Number(process.env.STUB_PORT ?? 0));
  process.stdout.write(`${port}\n`);
}
