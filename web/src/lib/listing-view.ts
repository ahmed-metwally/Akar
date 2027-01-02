import type { Locale } from "@/lib/i18n/locale";
import { translate } from "@/lib/i18n/translate";
import type { ListingSummary } from "@/lib/api/listings";
import type { MapListing } from "@/components/ResultsMap";
import { compactPrice, formatArea, formatPrice } from "@/lib/display";
import type { Purpose } from "@/lib/display";
import type { ListingCardView } from "@/components/ListingCard";
import { requiredField } from "@/lib/contract-guard";
import { FINISHING_KINDS, PROPERTY_TYPES } from "@/lib/search-filters";

// **من القائمة نفسِها لا نسخةٌ ثانية**: كانت ستَّ كلماتٍ مكتوبةً هنا وفي المرشِّحات،
// فقسمٌ يُضاف هناك يظهر هنا بقيمته الإنجليزية («pharmacy في الزقازيق»).
const TYPE_LABEL: Record<string, string> = Object.fromEntries(
  PROPERTY_TYPES.map((t) => [t.value, t.label]),
);

const UNIT_LABEL: Record<string, string> = { sqm: "م²", feddan: "فدان" };

export function typeLabel(value: string) {
  return TYPE_LABEL[value] ?? value;
}

/** «finished» ← «تشطيب كامل». وقيمةٌ خارج المعجم تُكتب كما هي لا تُخفى. */
export function finishingLabel(value: string | null | undefined) {
  if (!value) return null;
  return FINISHING_KINDS.find((f) => f.value === value)?.label ?? value;
}

export function unitLabel(value: string) {
  return UNIT_LABEL[value] ?? value;
}

/**
 * عنوانُ الإعلان **مُشتقٌّ لا مكتوب**: «شقة في الزقازيق».
 *
 * ولا حقلَ عنوانٍ في العقد بقصد: عنوانٌ يكتبه المُعلِن هو أولُ موضعٍ يدخل منه
 * ما مُنع في غيره — رقمُ تليفونٍ، ودعوى «موثَّق»، ونصُّ تسويق. والمُشتقُّ يصف
 * ولا يَعِد.
 */
export function listingTitle(listing: ListingSummary, locale: Locale = "ar") {
  const type = requiredField(listing, "property_type", "listingTitle");
  const markaz = requiredField(listing, "markaz", "listingTitle");
  // «شقة في الزقازيق» / «Apartment in الزقازيق» — والمركزُ نصُّ الإعلان كما هو (MELK-0058).
  return translate(locale, "{type} في {markaz}", {
    type: translate(locale, typeLabel(type)),
    markaz,
  });
}

/**
 * الإعلانُ كما تحتاجه البطاقة.
 *
 * **وحقولُه تُقرأ بالحارس** (`requiredField`): كلُّها في `required` من العقد،
 * وغيابُ أيٍّ منها لا يُسقط البطاقةَ بل يُفسدها بهدوء — `Number(undefined)`
 * تساوي `NaN` فيُكتب «NaN جنيه»، و`undefined` في العنوان تُكتب «undefined في
 * undefined». وفسادٌ معروضٌ أسوأُ من عطبٍ معلَن.
 *
 * **ولمَ لم يُمسَك عطبُ الخريطة هنا؟** لأن هذه الحقولَ تُعرض **نصّاً**، فحارسُها
 * قائمٌ بالصدفة: `check-server-rendered.sh` يُفتّش عن «الزقازيق» و«جنيه» في
 * المُسلَّم، فإعادةُ تسميةِ `markaz` أو `price` تُحمِّره. و`location` يُعرض
 * **هندسةً لا نصّاً**، فلا إبرةَ تُمسكه — وهذا كلُّ الفرق بين حقلٍ كان محروساً
 * وحقلٍ لم يكن.
 */
export function toCardView(listing: ListingSummary): ListingCardView {
  // والخصائصُ الأربعُ كلُّها `nullable` في العقد، فغرفةٌ غائبةُ القيمة حالةٌ
  // مشروعة — والإلزاميُّ هو **وجودُ `attributes` نفسِها** (MELK-0016 §4).
  const attributes = requiredField(listing, "attributes", "toCardView");
  const rooms = attributes?.rooms;
  const bathrooms = attributes?.bathrooms;
  // **الغلافُ ليس إلزامياً في القيمة وإن كان في المفتاح**: `cover_photo` في
  // `required` من العقد وقيمتُه `null` حين لا صورة — فالحارسُ يمسك غيابَ
  // المفتاح (انحرافُ عقد) ولا يُحمِّر إعلاناً بلا صورةٍ وهي حالةٌ مشروعة.
  const cover = requiredField(listing, "cover_photo", "toCardView");
  // **الموافقةُ بالحارس**: غيابُ المفتاح انحرافُ عقد، و`undefined` تُقرأ
  // «لم يأذن» صامتةً — فيختفي زرُّ واتساب من كلِّ بطاقةٍ بلا رسالة.
  const whatsapp = requiredField(listing, "contact_whatsapp", "toCardView");
  return {
    id: String(requiredField(listing, "listing_id", "toCardView")),
    reference: requiredField(listing, "reference", "toCardView"),
    title: listingTitle(listing),
    propertyType: listing.property_type,
    markaz: requiredField(listing, "markaz", "toCardView"),
    // **والغرضُ بالحارس كذلك**: غيابُه لا يُفرَّق عن «بيع» في الشرط أدناه، فكلُّ
    // إيجارٍ يُعرض بيعاً — خطأٌ يُقرأ صحيحاً، وهو أسوأُ ما يقع في بطاقة.
    purpose: (requiredField(listing, "purpose", "toCardView") === "rent"
      ? "rent"
      : "sale") as Purpose,
    price: Number(requiredField(listing, "price", "toCardView")),
    rooms: typeof rooms === "number" ? rooms : null,
    areaSize: Number(requiredField(listing, "area_size", "toCardView")),
    areaUnit: unitLabel(requiredField(listing, "area_unit", "toCardView")),
    bathrooms: typeof bathrooms === "number" ? bathrooms : null,
    coverPhoto: typeof cover === "string" ? cover : null,
    whatsapp: whatsapp === true,
  };
}

/**
 * الإعلانُ كما تحتاجه الخريطة، أو `null` حين لا موضعَ له.
 *
 * ═══ `null` حالتان لا حالة ═══
 *
 * العقدُ يُدرج `location` في `required` **و**يجعله `nullable: true`:
 *
 *   · `location: null` — **مشروعٌ ويصمت**: عقارٌ لا موضعَ مسجَّلٌ له، فلا دبوسَ.
 *     ولا يُخترع له موضع: دبوسٌ على مركز المركز الإداريِّ يقول «المبنى هنا»
 *     وهو لا يعرف، ودائرةٌ حوله كانت الصادقةَ يومَ كان العقدُ مُزاحاً (تذكرة 01)
 *     — وقد نُقض ذلك، فالموضعُ اليومَ دقيقٌ أو لا شيء.
 *   · **المفتاحُ غائبٌ أصلاً** — عطبٌ، ويصيح. وهو ما وقع يومَ `89b279e`:
 *     بناءٌ جامدٌ يقرأ `approx_center` وبوّابةٌ تُرسل `location`، فرجع `null`
 *     لكلِّ إعلان و`ResultsMap` تُرجع `null` على قائمةٍ خاوية — **فاختفى قسمُ
 *     الخريطة بالكامل بلا سطرٍ واحدٍ في الكونسول**.
 *
 * و`if (!c) return null` كانت تُسوّي الحالتين. فصار المفتاحُ يُفحص بالحارس
 * **قبل** قيمتِه: التفصيلُ في `contract-guard.ts`.
 *
 * **والحارسُ يحمي من العطب نفسِه مستقبَلاً لا من أثرِه**: بناءٌ جامدٌ يحمل هذا
 * الحارسَ ويقرأ اسماً قديماً يُعلن غيابَ **الاسم الذي يقرؤه هو** — فالصياحُ لا
 * يحتاج أن يعرف الاسمَ الجديد.
 */
export function toMapView(listing: ListingSummary, locale: Locale = "ar"): MapListing | null {
  const c = requiredField(listing, "location", "toMapView");
  if (!c) return null;
  const attrs = requiredField(listing, "attributes", "toMapView");
  return {
    id: requiredField(listing, "listing_id", "toMapView"),
    reference: requiredField(listing, "reference", "toMapView"),
    title: listingTitle(listing, locale),
    markaz: requiredField(listing, "markaz", "toMapView"),
    priceLabel: `${formatPrice(Number(requiredField(listing, "price", "toMapView")))} ${translate(
      locale,
      requiredField(listing, "purpose", "toMapView") === "rent" ? "جنيه / شهر" : "جنيه",
    )}`,
    priceShort: compactPrice(Number(requiredField(listing, "price", "toMapView")), locale),
    lat: c.lat,
    lon: c.lon,
    // ما تعرضه البطاقةُ المختصرة على الخريطة (تذكرة 269). كلُّها اختيارية:
    // الغائبُ لا يُرسَم خانةً فارغة.
    coverPhoto: (() => {
      const cover = requiredField(listing, "cover_photo", "toMapView");
      return typeof cover === "string" ? cover : null;
    })(),
    rooms: typeof attrs?.rooms === "number" ? attrs.rooms : null,
    bathrooms: typeof attrs?.bathrooms === "number" ? attrs.bathrooms : null,
    areaLabel: (() => {
      const size = requiredField(listing, "area_size", "toMapView");
      if (typeof size !== "number") return null;
      return `${formatArea(size)} ${translate(
        locale,
        unitLabel(requiredField(listing, "area_unit", "toMapView")),
      )}`;
    })(),
  };
}
