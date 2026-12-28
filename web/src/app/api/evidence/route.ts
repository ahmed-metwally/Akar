import { NextRequest, NextResponse } from "next/server";

import { type DocumentKind, uploadEvidenceDocument } from "@/lib/api/client";
import { SESSION_COOKIE } from "@/lib/session";

/**
 * رفعُ مستند الإثبات من صفحة الحساب — الخادمُ وحدَه.
 *
 * **والمالكُ من الجلسة لا من النموذج** (تذكرة #244): النموذجُ لا يحمل معرّفاً،
 * والبوّابةُ تأخذه من الرمز. **والموافقةُ شرطٌ هنا قبل الشبكة**: حفظُ مستندِ
 * هويةٍ أساسُه القانونيُّ موافقةُ صاحبه، والخدمةُ تُسجِّلها عند الحفظ — فلا
 * يُرسَل ملفٌّ لم يوافق صاحبُه على حفظه.
 */
const KINDS = new Set<DocumentKind>([
  "ownership_proof",
  "national_id_front",
  "national_id_back",
]);

export async function POST(request: NextRequest) {
  const back = new URL("/account", request.url);
  const fail = (code: string) => {
    back.searchParams.set("upload", code);
    return NextResponse.redirect(back, 303);
  };

  const token = request.cookies.get(SESSION_COOKIE)?.value;
  if (!token) return fail("signed_out");

  const form = await request.formData();
  const kind = String(form.get("kind") ?? "") as DocumentKind;
  const file = form.get("file");

  if (!KINDS.has(kind)) return fail("bad_kind");
  if (form.get("consent") !== "yes") return fail("no_consent");
  if (!(file instanceof Blob) || file.size === 0) return fail("empty");

  const name = file instanceof File ? file.name : "document";
  const result = await uploadEvidenceDocument(token, kind, file, name);
  if (!result.ok) return fail(result.failure);

  back.searchParams.set("upload", "ok");
  back.searchParams.set("kind", kind);
  return NextResponse.redirect(back, 303);
}
