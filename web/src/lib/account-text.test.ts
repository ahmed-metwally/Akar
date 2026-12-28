import { describe, expect, it } from "vitest";

import type { UploadFailure } from "./api/client";
import { ACCOUNT_TYPE_LABEL, DOCUMENT_KINDS, UPLOAD_TEXT } from "./account-text";

describe("نصوصُ صفحة الحساب", () => {
  it("`owner` يُعرض «فرد» — الباحثُ ليس نوعاً، فلا يُقال له «مالك»", () => {
    expect(ACCOUNT_TYPE_LABEL.owner).toBe("فرد");
    expect(ACCOUNT_TYPE_LABEL.developer).toBe("مطوّر");
  });

  it("لكلِّ رمزِ رفضٍ من العميل نصٌّ — فلا يُعرض رمزٌ خامٌ ولا نصٌّ من الشبكة", () => {
    const failures: UploadFailure[] = [
      "signed_out",
      "too_large",
      "bad_type",
      "empty",
      "unavailable",
    ];
    for (const code of failures) {
      expect(UPLOAD_TEXT[code]?.ok).toBe(false);
    }
    // وما يرفضه المُعالِجُ قبل الشبكة.
    for (const code of ["no_consent", "bad_kind"]) {
      expect(UPLOAD_TEXT[code]?.ok).toBe(false);
    }
    expect(UPLOAD_TEXT.ok?.ok).toBe(true);
  });

  it("أنواعُ المستند هي أنواعُ العقد الثلاثة، لا أكثر", () => {
    expect(DOCUMENT_KINDS.map((k) => k.value)).toEqual([
      "ownership_proof",
      "national_id_front",
      "national_id_back",
    ]);
  });
});
