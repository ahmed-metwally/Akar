/**
 * كعكةُ الجلسة — مكانٌ واحدٌ لاسمها وعمرها.
 *
 * كانت معرَّفةً في مُعالِج التسجيل وحدَه؛ والآن تقرؤها صفحةُ الحساب ويمسحها
 * الخروجُ ويحملها الرفع. **واسمٌ يُكتب في ثلاثة أماكن يفترق عند أول تغيير.**
 *
 * **ورمزُ الوصول لا يصل المتصفحَ قطّ**: الكعكةُ `httpOnly`، فلا يقرؤها سكربتٌ
 * في الصفحة. **وهذا أقلُّ ما يُغلق الفجوة لا تصميمُ جلساتٍ نهائي**: MELK-0042
 * يُحيل الجلساتِ إلى Keycloak (#195–#200)، فتُستبدل هذه الكعكةُ كلُّها.
 */
export const SESSION_COOKIE = "melk_session";

/** يُطابق عمرَ الرمز الافتراضيَّ في `_shared/session_token.py` (٩٠٠ ثانية). */
export const SESSION_MAX_AGE = 900;

export const sessionCookieOptions = {
  httpOnly: true,
  sameSite: "lax" as const,
  secure: process.env.NODE_ENV === "production",
  path: "/",
  maxAge: SESSION_MAX_AGE,
};
