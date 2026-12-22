/** الشريطُ العلويُّ الرفيع — **ذهبيٌّ بنصٍّ كحليّ**، وفي طرفه كتلةٌ كحليةٌ تقطعه.
 *
 *  هذه أولُ علامةٍ في نسَق المرجع: شريطٌ ذهبيٌّ مصمتٌ فوق الهيدر الكحلي،
 *  فالصفحةُ تبدأ بالذهبي لا بالكحلي. والعنواينُ فيه بخطٍّ عريضٍ والقيمُ عادية،
 *  يفصل بينها شَرطٌ رأسيّ.
 *
 *  **والكتلةُ الكحليةُ في الطرف** تكسر الشريطَ الذهبيّ وتُثبّت الطرفَ بصرياً.
 *  وفي المرجع تحمل مُبدِّلَ اللغة؛ وعندنا المنصةُ عربيةٌ وحدَها، فوضعُ «EN»
 *  وعدٌ بما لا نملك — فتحمل مواعيدَ العمل، وهي معلومةٌ حقيقيةٌ تملأ نفسَ
 *  الموضع البصري.
 *
 *  **وأيقوناتُ التواصل حاضرةٌ بروابطَ فارغة** (قرارُ مالك المنتج): تُرى ولا
 *  تُنقر حتى تُفتح الحسابات — انظر `SocialRow`.
 */
import { LangSwitch } from "./LangSwitch";
import { SocialRow } from "./SocialRow";
import { ThemeToggle } from "./ThemeToggle";

export function UtilityBar() {
  const CONTACT = [
    { label: "البريد", value: "hello@melk.eg", href: "mailto:hello@melk.eg" },
    { label: "الهاتف", value: "+20 2 5551234", href: "tel:+2025551234", ltr: true },
  ];

  return (
    <div className="w-full bg-navy-deep text-on-dark">
      <div className="mx-auto flex max-w-[1180px] items-stretch justify-between gap-4 ps-6">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 py-2 text-micro">
          {CONTACT.map((item, i) => (
            <span key={item.label} className="flex items-center gap-3">
              {i > 0 ? (
                <span className="text-on-dark/35" aria-hidden="true">
                  |
                </span>
              ) : null}
              <span>
                <span className="font-semibold">{item.label}:</span>{" "}
                <a
                  href={item.href}
                  dir={item.ltr ? "ltr" : undefined}
                  className={`text-on-dark hover:underline ${item.ltr ? "inline-block tabular-nums" : ""}`}
                >
                  {item.value}
                </a>
              </span>
            </span>
          ))}
        </div>

        <div className="flex items-stretch gap-4">
          <div className="hidden items-center pe-2 sm:flex">
            <SocialRow />
          </div>
          {/* **الكتلةُ الكحليةُ تحمل أدواتِ الواجهة** — اللغةَ والوضعَ
              ومواعيدَ العمل — كما تحمل في المرجع مُبدِّلَ اللغة. وهي تقطع
              الشريطَ الذهبيَّ فتُثبّت طرفَه بصرياً. */}
          <div className="flex items-center gap-4 bg-gold px-5 text-navy-deep">
            <LangSwitch />
            <span className="h-4 w-px bg-navy-deep/25" aria-hidden="true" />
            <ThemeToggle />
            <span className="hidden h-4 w-px bg-navy-deep/25 lg:block" aria-hidden="true" />
            <span className="hidden text-micro font-semibold text-navy-deep lg:block">
              الإثنين — السبت · 9ص إلى 5م
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
