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

/**
 * نتيجةُ العودة من Keycloak رمزٌ في الرابط (`?auth=`)، ونصُّها من هنا لا من الشبكة.
 * **ورمزٌ مرفوضٌ ومنتهٍ واحد**: لا يفعل الزائرُ بالفرق شيئاً — يبدأ من جديد.
 */
export const AUTH_OUTCOME_TEXT: Record<string, { ok: boolean; text: string }> = {
  cancelled: { ok: true, text: "لم يكتمل الدخول. ابدأ من جديد متى شئت." },
  expired: { ok: false, text: "انتهت صلاحيةُ محاولة الدخول. ابدأ من جديد." },
  unavailable: { ok: false, text: "تعذّر إتمامُ الدخول الآن. حاول بعد قليل." },
};
