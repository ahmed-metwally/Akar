import { fetchListingPhoto } from "@/lib/api/client";

/**
 * صورةُ إعلانٍ تمرّ من البوّابة إلى المتصفح.
 *
 * **ولا شيءَ يُعاد تشكيله هنا**: البايتاتُ كما هي، والنوعُ من قائمةٍ مغلقةٍ
 * فحصها العميل. و`nosniff` كي لا يستنتج المتصفحُ نوعاً غيرَ المعلن.
 */
export async function GET(
  _request: Request,
  { params }: { params: Promise<{ listingId: string; photoId: string }> },
) {
  const { listingId, photoId } = await params;
  const photo = await fetchListingPhoto(listingId, photoId);
  if (photo === null) {
    return new Response(null, { status: 404 });
  }
  return new Response(photo.body, {
    headers: {
      "content-type": photo.contentType,
      // معرّفُ الصورة لا يتغيّر محتواه، فالتخزينُ الطويلُ أمين.
      "cache-control": "public, max-age=31536000, immutable",
      "x-content-type-options": "nosniff",
    },
  });
}
