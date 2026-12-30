/**
 * وجهةُ العودة بعد الدخول (`?next=`) — مسارٌ داخليٌّ وحدَه، وإلا فلا شيء.
 *
 * **ولماذا يُحرس**: `next` يأتي من رابطٍ يملكه أيُّ أحد. وعودةٌ إلى ما فيه بلا فحصٍ
 * تجعل صفحةَ دخولِنا بابَ تحويلٍ مفتوحاً (open redirect): رابطٌ عليه اسمُ المنصة،
 * يدخل به الزائرُ بحسابه الحقيقي، ثم يُرمى إلى موقعٍ يُقلّدها ويطلب كلمةَ المرور ثانية.
 *
 * **والمقبول**: يبدأ بـ`/` واحدة. **والمرفوض**: `//host` و`/\host` (المتصفحاتُ تقرأهما
 * عنواناً خارجياً)، وكلُّ ما فيه مخطَّط (`https:` · `javascript:`)، ومحارفُ التحكّم.
 */
export function safeNext(raw: string | null | undefined): string | null {
  if (typeof raw !== "string" || raw.length === 0 || raw.length > 2000) return null;
  if (!raw.startsWith("/") || raw.startsWith("//") || raw.includes("\\")) return null;
  // eslint-disable-next-line no-control-regex
  if (/[\u0000-\u001f\u007f]/.test(raw)) return null;
  try {
    // يُحلَّل على أصلٍ وهميٍّ بمخطَّطٍ ليس للويب: إن خرج المضيفُ عنه فالمسارُ يشير إلى خارج.
    const url = new URL(raw, "melk://internal");
    if (url.host !== "internal" || url.protocol !== "melk:") return null;
    return url.pathname + url.search + url.hash;
  } catch {
    return null;
  }
}
