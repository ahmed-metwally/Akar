import { postVisitEvent, type VisitAck } from "@/lib/api/client";

/**
 * قياسُ الزيارة في المتصفح — المعرّفان والكعكتان (MELK-0051).
 *
 * **ولا نداءَ شبكيٍّ هنا**: موضعُه `lib/api/client.ts` وحدَه، وهذا الملفُّ
 * يُقرّر *ماذا* يُرسَل لا *كيف* يَصل.
 *
 * **والمعرّفان يأتيان من الخادم لا يُولَّدان هنا**: أولُ حدثٍ يُرسَل بلا معرّف،
 * فيردّ الخادمُ بواحدٍ ويُحفَظ. ولو وُلّد في المتصفح لصار على كل زائرٍ أن يَختلق
 * معرّفاً قبل أن تَعرف المنظومةُ شكلَه — ولا يُقبل معرّفٌ مُنتحَلٌ يُفيد منتحِلَه
 * شيئاً أصلاً: لا قراءةَ تُستخرج به (`capture.py`).
 */
const VISITOR = "melk_vid";
const VISIT = "melk_sid";

/** عمرُ كعكة الزائر: سنةٌ — تمييزُ العائد عبر الأيام هو قيمتُها كلُّها. */
const VISITOR_DAYS = 365;

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const found = document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${name}=`));
  return found ? decodeURIComponent(found.slice(name.length + 1)) : null;
}

function writeCookie(name: string, value: string, maxAgeSeconds: number): void {
  if (typeof document === "undefined") return;
  // **`SameSite=Lax` لا `None`**: لا يُرسَل في طلبٍ من موقعٍ آخر، فلا يصير
  // أداةَ تتبُّعٍ عبر المواقع. و`Secure` يُترك للنشرة: على أصلٍ غيرِ مُؤمَّن
  // يُسقِط المتصفحُ الكعكةَ بها، فيعمل القياسُ في الإنتاج ويصمت في التطوير.
  document.cookie =
    `${name}=${encodeURIComponent(value)}; path=/; max-age=${maxAgeSeconds}` +
    "; samesite=lax";
}

export type VisitDimensions = {
  kind?: string;
  entry_path?: string;
  area_id?: string;
  purpose?: string;
  property_type?: string;
  price_min?: string;
  price_max?: string;
  listing_reference?: string;
};

/** يُرسل حدثاً، ويحفظ ما يردّه الخادم. ولا يرمي بحال. */
export async function track(dimensions: VisitDimensions = {}): Promise<void> {
  if (typeof window === "undefined") return;

  const params = new URLSearchParams(window.location.search);
  const referrerHost = (() => {
    // **المضيفُ لا الرابطُ كاملاً**: الرابطُ قد يحمل في مساره ما لا شأنَ لنا به،
    // والمصدرُ هو ما يُقاس عليه عائدُ الحملة.
    try {
      return document.referrer ? new URL(document.referrer).host : undefined;
    } catch {
      return undefined;
    }
  })();

  const ack: VisitAck | null = await postVisitEvent({
    visitor_id: readCookie(VISITOR) ?? undefined,
    visit_id: readCookie(VISIT) ?? undefined,
    kind: dimensions.kind ?? "page_view",
    entry_path: dimensions.entry_path ?? window.location.pathname,
    referrer_host: referrerHost,
    utm_source: params.get("utm_source") ?? undefined,
    utm_medium: params.get("utm_medium") ?? undefined,
    utm_campaign: params.get("utm_campaign") ?? undefined,
    locale: navigator.language,
    area_id: dimensions.area_id,
    purpose: dimensions.purpose,
    property_type: dimensions.property_type,
    price_min: dimensions.price_min,
    price_max: dimensions.price_max,
    listing_reference: dimensions.listing_reference,
  });

  if (!ack) return;
  writeCookie(VISITOR, ack.visitor_id, VISITOR_DAYS * 24 * 60 * 60);
  // **وعمرُ كعكة الجلسة من الخادم لا من رقمٍ هنا**: المصدرُ واحدٌ — قيمةٌ في
  // مخطط الخدمة (MELK-0023) — فلا ينجرف طولُ الجلسة بين الواجهة والقاعدة.
  writeCookie(VISIT, ack.visit_id, ack.session_gap_minutes * 60);
}
