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
 *  **ولا أيقوناتِ تواصلٍ اجتماعي**: لا حسابات لنا بعد، وأيقونةٌ لا تنقر
 *  زينةٌ تكذب — وهي القاعدةُ نفسُها التي يحرسها اختبارُ الذيل. تعود يومَ
 *  تصير الحساباتُ حقيقية.
 */
export function UtilityBar() {
  const CONTACT = [
    { label: "البريد", value: "hello@melk.eg", href: "mailto:hello@melk.eg" },
    { label: "الهاتف", value: "+20 2 5551234", href: "tel:+2025551234", ltr: true },
  ];

  return (
    <div className="w-full bg-gold text-navy-deep">
      <div className="mx-auto flex max-w-[1180px] items-stretch justify-between gap-4 ps-6">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 py-2 text-micro">
          {CONTACT.map((item, i) => (
            <span key={item.label} className="flex items-center gap-3">
              {i > 0 ? (
                <span className="text-navy-deep/40" aria-hidden="true">
                  |
                </span>
              ) : null}
              <span>
                <span className="font-semibold">{item.label}:</span>{" "}
                <a
                  href={item.href}
                  dir={item.ltr ? "ltr" : undefined}
                  className={`text-navy-deep hover:underline ${item.ltr ? "inline-block tabular-nums" : ""}`}
                >
                  {item.value}
                </a>
              </span>
            </span>
          ))}
        </div>

        <span className="flex items-center bg-navy-deep px-5 text-micro font-semibold text-gold">
          الإثنين — السبت · ٩ص إلى ٥م
        </span>
      </div>
    </div>
  );
}
