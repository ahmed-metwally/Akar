import type { FooterPlace } from "./SiteFooter";

/**
 * قسمان من رئيسية المرجع، مُكيَّفان لمِلْك.
 *
 * ═══ رقائقُ البحث السريع ═══
 *
 * المرجعُ يضع صفّاً من الرقائق فوق المحتوى («شقق بإطلالة بحرية»…). وهي عنده
 * عباراتُ تسويق؛ وعندنا **روابطُ ترشيحٍ حقيقية** تذهب إلى `/listings` بمعاييرَ
 * مضبوطة. ورقيقةٌ تَعِد بما لا ترشِّحه كذبٌ بزيّ تصفُّح.
 *
 * ═══ ودوائرُ الأماكن ═══
 *
 * المرجعُ يصفّها صوراً دائريةً بحلقةٍ متدرّجة. **ولا صورَ لمراكزنا**، وصورةٌ
 * مُختلَقةٌ لمركزٍ مصريٍّ أسوأُ من غيابها — فالدائرةُ تحمل أولَ حرفٍ من الاسم
 * على أرضيةٍ كحلية. وهي تُقرأ مكاناً بلا دعوى.
 *
 * **والمصدرُ المخزونُ لا قائمةٌ مكتوبةٌ بيد**: ما فيه إعلانٌ فعلاً، مرتَّباً
 * بعدده — فلا رابطَ يفتح على «لا إعلانات معروضة بعد».
 */
const QUICK = [
  { label: "شقق للبيع", href: "/listings?purpose=sale&type=apartment" },
  { label: "شقق للإيجار", href: "/listings?purpose=rent&type=apartment" },
  { label: "فيلات للبيع", href: "/listings?purpose=sale&type=villa" },
  { label: "بيوت للبيع", href: "/listings?purpose=sale&type=house" },
  { label: "أراضٍ", href: "/listings?type=land" },
  { label: "محلات ومكاتب", href: "/listings?type=commercial" },
] as const;

export function QuickChips() {
  return (
    <nav aria-label="بحثٌ سريع" className="flex flex-wrap gap-2.5">
      {QUICK.map((q) => (
        <a
          key={q.href}
          href={q.href}
          className="inline-flex items-center gap-2 border border-edge px-4 py-2 text-small text-muted hover:border-brand hover:text-title hover:no-underline"
        >
          {q.label}
          <span aria-hidden="true" className="text-brand-deep">←</span>
        </a>
      ))}
    </nav>
  );
}

export function PlaceRail({ places }: { places: readonly FooterPlace[] }) {
  if (!places.length) return null;

  return (
    <ul className="flex gap-5 overflow-x-auto pb-2 [scrollbar-width:thin]">
      {places.map((place) => (
        <li key={place.id} className="shrink-0">
          <a
            href={`/listings?area_id=${encodeURIComponent(place.id)}`}
            className="flex w-24 flex-col items-center gap-2.5 text-center hover:no-underline"
          >
            {/* الحلقةُ الذهبيةُ خارج الدائرة بفجوةٍ بيضاء — نسَقُ المرجع. */}
            <span className="rounded-full bg-brand p-[2px]">
              <span className="flex size-[72px] items-center justify-center rounded-full border-2 border-paper bg-shell font-display text-[1.5rem] text-on-dark">
                {place.name_ar.replace(/^(مركز|قسم|مدينة)\s+/u, "").charAt(0)}
              </span>
            </span>
            <span className="text-micro leading-tight text-muted">{place.name_ar}</span>
          </a>
        </li>
      ))}
    </ul>
  );
}
