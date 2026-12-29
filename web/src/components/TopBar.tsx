import {
  DocIcon,
  GridIcon,
  HeartIcon,
  PinIcon,
  HomeIcon,
  InfoIcon,
  SearchIcon,
  SupportIcon,
  UserIcon,
} from "./icons";

const NAV = [
  { href: "/", label: "الرئيسية", Icon: HomeIcon },
  { href: "/listings", label: "بحث متقدم", Icon: SearchIcon },
  // **الخريطةُ وجهةٌ لا عرض** (تذكرة 269): من يبدأ بالمكان يبدأ منها —
  // يمسح حيّاً ويوازن أسعاراً قبل أن يعرف ما يبحث عنه. فموضعُها بعد البحث
  // مباشرةً، لا وسيطاً داخل صفحته.
  { href: "/map", label: "الخريطة", Icon: PinIcon },
  { href: "/about", label: "عن مِلْك", Icon: InfoIcon },
  { href: "/services", label: "خدماتنا", Icon: GridIcon },
  { href: "/blog", label: "المدوّنة", Icon: DocIcon },
  { href: "/contact", label: "تواصل معنا", Icon: SupportIcon },
] as const;

/** الشريطُ الرئيسيّ — **لوحٌ أبيضُ عائمٌ بزوايا مستديرة**، على نموذج مالك
 *  المنتج (٢٤ ديسمبر ٢٠٢٦).
 *
 *  **ولمَ لوحٌ عائمٌ لا شريطٌ ملتصق؟** الشريطُ الممتدُّ بعرض الشاشة يلتحم
 *  بالبانر تحته فيصيران كتلةً واحدة. واللوحُ المنفصلُ بظلٍّ خفيفٍ يفصل
 *  التنقُّلَ عن المشهد، فتُقرأ الصفحةُ طبقتين لا طبقة.
 *
 *  **ولكلِّ بندٍ أيقونة** كما في النموذج: الأيقونةُ تُقرأ قبل النصّ في
 *  المسح السريع، وتُثبّت عرضَ البند فلا يقفز الشريطُ باختلاف طول الكلمة.
 */
export function TopBar({ current }: { current: string }) {
  return (
    <header data-topnav className="sticky top-0 z-40 bg-mist px-3 pb-2 pt-2">
      <div className="mx-auto flex max-w-[1560px] items-center gap-4 rounded-[14px] border border-hair bg-paper px-4 shadow-[0_6px_22px_-12px_rgb(17_24_39/0.28)] min-h-(--topbar-h)">
        {/* ═══ العلامة ═══
            أيقونةٌ بنفسجيةٌ ثم خيطٌ ذهبيٌّ ثم الاسمُ بشِقَّيه، وتحته الشعار.
            **والخيطُ الذهبيُّ هو ما يربط الشِّقَّين** عربياً ولاتينياً: بغيره
            يُقرأ «مِلْك MELK» اسمين لا اسماً بلغتين. */}
        <a className="flex shrink-0 items-center gap-2.5 hover:no-underline" href="/">
          <span className="text-brand" aria-hidden="true"><HomeIcon size={30} /></span>
          <span className="flex flex-col">
            <span className="flex items-center gap-2 leading-none">
              <span className="font-display text-[1.45rem] font-bold text-brand">مِلْك</span>
              <span className="h-5 w-px bg-amber-deep" aria-hidden="true" />
              <span className="font-display text-[1.45rem] font-bold tracking-wide text-title">
                MELK
              </span>
            </span>
            <span className="mt-1 text-[0.6875rem] font-medium text-faint">
              عقارك .. من صاحبه
            </span>
          </span>
        </a>

        {/* `mx-auto` على القائمة وحدَها تدفعها إلى الوسط وتترك العلامةَ
            والأزرارَ على الطرفين — بلا عنصرٍ فارغٍ للمباعدة. */}
        <nav
          className="mx-auto hidden min-w-0 items-center gap-x-1 lg:flex"
          aria-label="التنقّل الرئيسي"
        >
          {NAV.map((item) => (
            <NavLink key={item.href} {...item} current={item.href === current} />
          ))}
        </nav>

        <div className="flex shrink-0 items-center gap-2.5">
          <a
            className="inline-flex min-h-10 items-center gap-2 rounded-full border border-hair px-4 text-small font-medium text-muted hover:border-brand hover:bg-brand-wash hover:text-brand hover:no-underline"
            href="/saved"
          >
            <HeartIcon size={17} />
            <span className="hidden sm:inline">المفضّلة</span>
          </a>
          <a
            className="inline-flex min-h-10 items-center gap-2 rounded-full bg-brand px-5 text-small font-semibold text-on-dark hover:bg-brand-lift hover:no-underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
            href="/account"
          >
            <UserIcon size={17} />
            <span className="hidden sm:inline">دخول / تسجيل</span>
          </a>
        </div>
      </div>
    </header>
  );
}

/** رابطُ تنقُّلٍ بأيقونته.
 *
 *  **الحدُّ السفليُّ موجودٌ دائماً وشفّافٌ في غير الحالي** — ولو أُضيف عند
 *  الحالي وحدَه لقفز الشريطُ بكسلين كلَّما انتقل المستخدم.
 */
function NavLink({
  href,
  label,
  Icon,
  current,
}: {
  href: string;
  label: string;
  Icon: (p: { size?: number }) => React.ReactElement;
  current: boolean;
}) {
  return (
    <a
      href={href}
      aria-current={current ? "page" : undefined}
      className={[
        "inline-flex items-center gap-2 border-b-2 px-3 py-4 text-small whitespace-nowrap",
        "hover:text-brand hover:no-underline",
        current
          ? "border-brand font-semibold text-brand"
          : "border-transparent text-muted",
      ].join(" ")}
    >
      <Icon size={17} />
      {label}
    </a>
  );
}
