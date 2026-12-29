import { afterEach, describe, expect, it, vi } from "vitest";
import { toCardView, toMapView } from "@/lib/listing-view";
import { ContractDrift, CONTRACT_DRIFT_MARKER } from "@/lib/contract-guard";
import type { ListingSummary } from "@/lib/api/listings";

/**
 * **الفرقُ المُختبَرُ هنا واحد**: `location: null` حالةٌ مشروعةٌ تصمت، وغيابُ
 * المفتاح عطبٌ يصيح. وخلطُهما هو بعينه ما أخفى عطبَ `89b279e` ساعةً كاملة.
 */

/** إعلانٌ على شكل العقد تماماً — كلُّ ما في `required` حاضر. */
function summary(over: Partial<ListingSummary> = {}): ListingSummary {
  return {
    listing_id: "2b7c1f4e-0000-4000-8000-00000000f1a1",
    reference: "100001",
    property_id: "2b7c1f4e-0000-4000-8000-00000000f1a2",
    purpose: "sale",
    price: "1450000.00",
    published_at: "2026-12-01T09:00:00Z",
    markaz: "الزقازيق",
    property_type: "apartment",
    area_size: "160.00",
    area_unit: "sqm",
    attributes: { rooms: 3, bathrooms: 2, finishing: "finished", floor: 4 },
    location: { lat: 30.5877, lon: 31.5021 },
    cover_photo: "9f1c0d2e-0000-4000-8000-00000000c0ve",
    contact_whatsapp: true,
    ...over,
  } as ListingSummary;
}

/** الحمولةُ كما تصل قبل `89b279e`: الاسمُ القديم، ولا `location` فيها. */
function driftedSummary() {
  const { location: _dropped, ...rest } = summary();
  return { ...rest, approx_center: { lat: 30.5877, lon: 31.5021 } } as unknown as ListingSummary;
}

afterEach(() => {
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe("toMapView", () => {
  it("يرسم دبوساً حين يحمل العقدُ موضعاً", () => {
    const view = toMapView(summary());
    expect(view).not.toBeNull();
    expect(view?.lat).toBe(30.5877);
    expect(view?.lon).toBe(31.5021);
  });

  it("يصمت على `location: null` — عقارٌ بلا موضعٍ مسجَّل، لا عطب", () => {
    expect(toMapView(summary({ location: null }))).toBeNull();
  });

  it("يصيح حين يغيب المفتاحُ أصلاً — وهذا افتراقُ عقدٍ لا حالةٌ مشروعة", () => {
    expect(() => toMapView(driftedSummary())).toThrowError(ContractDrift);
    expect(() => toMapView(driftedSummary())).toThrowError(/location/);
  });

  it("رسالةُ العطب تحمل الوسمَ الذي يُفتَّش عنه في سجلِّ الخادم", () => {
    expect(() => toMapView(driftedSummary())).toThrowError(
      new RegExp(CONTRACT_DRIFT_MARKER),
    );
  });

  it("في الإنتاج يُسجَّل ولا يُرمى — صفحةٌ ساقطةٌ أغلى من قسمٍ ناقص", () => {
    vi.stubEnv("NODE_ENV", "production");
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});
    expect(toMapView(driftedSummary())).toBeNull();
    expect(logged).toHaveBeenCalledWith(
      expect.stringContaining(CONTRACT_DRIFT_MARKER),
    );
  });
});

describe("toCardView", () => {
  it("يبني البطاقةَ من حمولةٍ مطابقةٍ للعقد", () => {
    const card = toCardView(summary());
    expect(card.markaz).toBe("الزقازيق");
    expect(card.price).toBe(1450000);
    expect(card.rooms).toBe(3);
    expect(card.title).toBe("شقة في الزقازيق");
    expect(card.bathrooms).toBe(2);
    expect(card.coverPhoto).toBe("9f1c0d2e-0000-4000-8000-00000000c0ve");
  });

  it("وإعلانٌ بلا صورةٍ يمرّ: المفتاحُ إلزاميٌّ والقيمةُ `null` حالةٌ مشروعة", () => {
    const card = toCardView(summary({ cover_photo: null }));
    expect(card.coverPhoto).toBeNull();
  });

  it("ويصيح حين يغيب المفتاحُ نفسُه — ذاك انحرافُ عقدٍ لا إعلانٌ بلا صورة", () => {
    const { cover_photo: _gone, ...without } = summary();
    expect(() => toCardView(without as never)).toThrow();
  });

  it("يصمت على خاصيةٍ غائبةِ القيمة — الأربعُ `nullable` في العقد", () => {
    const card = toCardView(
      summary({ attributes: { rooms: null, bathrooms: null, finishing: null, floor: null } }),
    );
    expect(card.rooms).toBeNull();
  });

  it("يصيح حين يغيب حقلٌ إلزاميٌّ بدل أن يكتب «NaN جنيه»", () => {
    const { price: _dropped, ...rest } = summary();
    expect(() => toCardView(rest as unknown as ListingSummary)).toThrowError(
      ContractDrift,
    );
  });

  it("يصيح حين يغيب `purpose` بدل أن يعرض كلَّ إيجارٍ بيعاً", () => {
    const { purpose: _dropped, ...rest } = summary();
    expect(() => toCardView(rest as unknown as ListingSummary)).toThrowError(
      /purpose/,
    );
  });

  it("يصيح حين يغيب `attributes` نفسُه لا قيمةُ خاصيةٍ فيه", () => {
    const { attributes: _dropped, ...rest } = summary();
    expect(() => toCardView(rest as unknown as ListingSummary)).toThrowError(
      /attributes/,
    );
  });
});
