import { cookies } from "next/headers";
import { fetchListingContact } from "@/lib/api/client";

/**
 * رقمُ واتساب للإعلان — يمرّ من البوّابة إلى المتصفح.
 *
 * **والجلسةُ تُقرأ من كعكةٍ httpOnly**: الرمزُ لا يصل حزمةَ المتصفح، فلا
 * يُرسله العميلُ بنفسه — يُرسله هذا الطرفُ عنه.
 */
export async function GET(
  _request: Request,
  { params }: { params: Promise<{ listingId: string }> },
) {
  const { listingId } = await params;
  const token = (await cookies()).get("melk_session")?.value;
  if (!token) {
    return Response.json({ detail: "unauthenticated" }, { status: 401 });
  }
  const found = await fetchListingContact(listingId, token);
  if (found === null) {
    return Response.json({ detail: "not found" }, { status: 404 });
  }
  return Response.json(found, {
    // رقمٌ شخصيٌّ لا يُخزَّن في وسيطٍ ولا في المتصفح.
    headers: { "cache-control": "no-store, private" },
  });
}
