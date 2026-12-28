import { describe, expect, it } from "vitest";

import { ACCOUNT_TYPE_LABEL, AUTH_OUTCOME_TEXT } from "./account-text";

describe("نصوصُ صفحة الحساب", () => {
  it("`owner` يُعرض «فرد» — الباحثُ ليس نوعاً، فلا يُقال له «مالك»", () => {
    expect(ACCOUNT_TYPE_LABEL.owner).toBe("فرد");
    expect(ACCOUNT_TYPE_LABEL.developer).toBe("مطوّر");
  });

  it("لكلِّ نتيجةِ عودةٍ من Keycloak نصٌّ — فلا يُعرض رمزٌ خامٌ ولا نصٌّ من الشبكة", () => {
    for (const code of ["cancelled", "expired", "unavailable"]) {
      expect(AUTH_OUTCOME_TEXT[code]?.text).toBeTruthy();
    }
    expect(AUTH_OUTCOME_TEXT.expired?.ok).toBe(false);
    expect(AUTH_OUTCOME_TEXT.unavailable?.ok).toBe(false);
  });

  it("ولا نصَّ عن رمزٍ لمرة ولا رسالةٍ نصّية — MELK-0042 ألغى الـOTP", () => {
    const all = Object.values(AUTH_OUTCOME_TEXT).map((t) => t.text).join(" ");
    for (const word of ["رمز", "رسالة", "SMS"]) expect(all).not.toContain(word);
  });
});
