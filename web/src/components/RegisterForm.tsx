import { btnClass } from "./Btn";

/**
 * شاشتا التسجيل (تذكرة #252 · #65) — خطوتان على نفس الصفحة.
 *
 * **ونموذجٌ يُرسَل إلى مُعالِجٍ على أصلنا**، فتعمل الشاشةُ بلا جافاسكربت: لا
 * حالةَ في المتصفح، والخطوةُ في الرابط. و«إعادةُ الإرسال» نداءٌ ثانٍ للخطوة
 * الأولى — **وهو يُبطِل التحدّيَ السابق**، فالتحدّي يأتي من المُعالِج في كل
 * مرةٍ ولا يُحتفَظ به هنا.
 */

/**
 * **قيمتان لا ثلاث.** والباحثُ ليس نوعاً (MELK-0012): يتصفّح بلا حساب
 * (MELK-0011)، ومن سجّل ليحفظ بحثَه فحسابُه `owner` كمن يعرض عقارَه — الدورُ
 * يُعرف من الفعل. **فالقيمةُ تُسمّى «فرد» لا «مالك»**: «مالك» كان يقول للباحث
 * إن الحسابَ ليس له.
 */
export const ACCOUNT_TYPES = [
  { value: "owner", label: "فرد", hint: "أبحث عن عقار، أو أعرض عقاراً أملكه" },
  { value: "developer", label: "مطوّر", hint: "أعرض وحداتِ مشروع" },
] as const;

/**
 * نصُّ الرفض من عندنا لا من الشبكة.
 *
 * **والتفريقُ الذي يلزم باقٍ**: حدُّ الرقم غيرُ حدِّ الجهاز — الثاني يعني أن
 * هذا المتصفّحَ جرّب أرقاماً عدة. وتعطُّلُ المزوّد **ليس خطأَ المستخدم**، فلا
 * يُقال له «تحقّق من الرقم».
 *
 * **ورسالةُ الرمز واحدةٌ للخاطئ والمنتهي والمُستهلَك** بقصد: تفريقُها يقول
 * للمحاوِل أيَّ طرفٍ أصاب.
 */
export const FAILURE_TEXT: Record<string, string> = {
  bad_phone: "رقمُ الموبايل غيرُ صالح. اكتبه بأرقامٍ بلا مسافات.",
  rate_phone: "جُرِّب هذا الرقمُ مراتٍ كثيرةً في وقتٍ قصير. انتظر قليلاً ثم أعد.",
  rate_device:
    "بلغ هذا الجهازُ حدَّ المحاولات. انتظر قليلاً، أو أكمل من جهازٍ آخر.",
  provider_down:
    "إرسالُ الرموز متوقفٌ الآن، فلا يمكن إنشاءُ حسابٍ جديد. حاول لاحقاً — وليس في رقمك خطأ.",
  invalid_code: "الرمزُ غيرُ صالح. اطلب رمزاً جديداً وأعد المحاولة.",
  unavailable: "تعذّر إتمامُ الطلب الآن. حاول بعد قليل.",
};

function Failure({ code }: { code?: string }) {
  if (!code) return null;
  const text = FAILURE_TEXT[code] ?? FAILURE_TEXT.unavailable;
  return (
    <p role="alert" className="form__error">
      {text}
    </p>
  );
}

export function PhoneStep({ error, phone }: { error?: string; phone?: string }) {
  return (
    <form method="post" action="/api/registration/start" className="form">
      <Failure code={error} />
      <label className="form__label" htmlFor="phone">
        رقمُ الموبايل
      </label>
      <input
        id="phone"
        name="phone"
        type="tel"
        inputMode="numeric"
        autoComplete="tel"
        required
        defaultValue={phone}
        className="form__input"
        placeholder="01xxxxxxxxx"
      />
      <p className="form__hint">يصلك رمزٌ في رسالةٍ نصّية. ولا نعرض رقمك لأحد.</p>
      <button type="submit" className={btnClass("accent", "lg")}>
        أرسِل الرمز
      </button>
    </form>
  );
}

export function CodeStep({
  challengeId,
  error,
}: {
  challengeId: string;
  error?: string;
}) {
  return (
    <>
      <form method="post" action="/api/registration/verify" className="form">
        <Failure code={error} />
        <input type="hidden" name="challenge_id" value={challengeId} />

        <label className="form__label" htmlFor="code">
          الرمزُ الذي وصلك
        </label>
        <input
          id="code"
          name="code"
          inputMode="numeric"
          autoComplete="one-time-code"
          required
          className="form__input"
        />

        {/*
          **أربعةُ حقولٍ لا حقلٌ واحد**: `display_name` عمودٌ مولَّدٌ في القاعدة،
          فاسمٌ كاملٌ يُرسَل نصّاً واحداً يسقط عند الإدخال. وهذا ما يجعل
          الأربعةَ شكلَ الشاشة لا تفصيلاً في الخلفية.
        */}
        <fieldset className="form__set">
          <legend className="form__legend">الاسمُ الرباعيُّ كما في البطاقة</legend>
          {[
            ["given_name", "الاسمُ الأول"],
            ["father_name", "اسمُ الأب"],
            ["grandfather_name", "اسمُ الجدّ"],
            ["family_name", "اسمُ العائلة"],
          ].map(([name, label]) => (
            <span key={name} className="form__cell">
              <label className="form__label" htmlFor={name}>
                {label}
              </label>
              <input id={name} name={name} required className="form__input" />
            </span>
          ))}
        </fieldset>

        <fieldset className="form__set">
          <legend className="form__legend">نوعُ الحساب</legend>
          {ACCOUNT_TYPES.map((type, index) => (
            <label key={type.value} className="form__radio">
              <input
                type="radio"
                name="account_type"
                value={type.value}
                defaultChecked={index === 0}
                required
              />
              <b>{type.label}</b>
              <span className="form__hint">{type.hint}</span>
            </label>
          ))}
        </fieldset>

        <button type="submit" className={btnClass("accent", "lg")}>
          أنشِئ الحساب
        </button>
      </form>

      {/*
        **وإعادةُ الإرسال نموذجٌ مستقل**: نداءُ الخطوة الأولى ثانيةً **يُبطِل
        التحدّيَ السابق**، فلا يبقى رمزان صالحين. ولذلك لا يُحتفَظ بالتحدّي
        القديم: المُعالِجُ يُعيد التحويلَ بتحدٍّ جديد.
      */}
      <form method="post" action="/api/registration/start" className="form form--inline">
        <p className="form__hint">لم يصلك الرمز؟</p>
        <button type="submit" className={btnClass("outline", "sm")}>
          أرسِل رمزاً جديداً
        </button>
      </form>
    </>
  );
}
