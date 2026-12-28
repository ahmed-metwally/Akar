import type { Account } from "@/lib/api/client";

/**
 * **الاسمُ للإنسان والقيمةُ للقاعدة**: `owner` يُعرض «فرد» لأن الباحثَ ليس نوعاً
 * (MELK-0012) — من سجّل ليحفظ بحثَه ومن سجّل ليعرض عقارَه حسابٌ واحد، ودورُه
 * يُعرف من فعله.
 */
export const ACCOUNT_TYPE_LABEL: Record<Account["accountType"], string> = {
  owner: "فرد",
  developer: "مطوّر",
};

/** نتيجةُ الرفع رمزٌ في الرابط، ونصُّها من هنا لا من الشبكة. */
export const UPLOAD_TEXT: Record<string, { ok: boolean; text: string }> = {
  ok: { ok: true, text: "وصل المستند، وينتظر مراجِعاً. لا يُنشر شيءٌ قبل المراجعة." },
  no_consent: { ok: false, text: "لا يُحفظ مستندٌ بلا موافقتك على حفظه. علِّم خانةَ الموافقة ثم أعد." },
  empty: { ok: false, text: "لم يصل ملف. اختر الملفَّ ثم أعد." },
  too_large: { ok: false, text: "الملفُّ أكبرُ من ٨ ميجابايت. صوِّره بدقّةٍ أقل أو اختر PDF أصغر." },
  bad_type: { ok: false, text: "نوعُ الملف غيرُ مقبول. المقبول: صورة JPG أو PNG، أو PDF." },
  bad_kind: { ok: false, text: "اختر نوعَ المستند ثم أعد." },
  signed_out: { ok: false, text: "انتهت جلستك قبل الرفع. ادخل ثانيةً ثم أعد." },
  unavailable: { ok: false, text: "تعذّر الرفعُ الآن. حاول بعد قليل." },
};

export const DOCUMENT_KINDS = [
  { value: "ownership_proof", label: "مستندُ ملكية", hint: "سندٌ مسجّل، حكمُ صحةٍ ونفاذ، إعلامُ وراثة، عقدٌ عرفي، أو توكيلٌ خاصّ بالعقار" },
  { value: "national_id_front", label: "البطاقةُ — الوجه", hint: "مرةً واحدةً للحساب كلِّه" },
  { value: "national_id_back", label: "البطاقةُ — الظهر", hint: "مرةً واحدةً للحساب كلِّه" },
] as const;
