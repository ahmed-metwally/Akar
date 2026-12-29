"""بايتاتُ صورِ الإعلانات.

**ولماذا لا يخرج `storage_path` في العقد.** مكانُ الملفات تفصيلٌ داخليٌّ في
`listings`؛ لو خرج لبنى المتصفحُ عنوانَه منه، فصار نقلُ المخزن كسراً للعميل.
فالعقدُ يحمل معرّفاً مبهماً، وهذه الوحدةُ وحدها تترجمه إلى بايتات.

**والصلاحيةُ ليست هنا بل في القاعدة**: سياسةُ `photo_read` (هجرة `0009`) لا
تُرجع صورةَ إعلانٍ غيرِ منشور للقارئ المجهول — فصورةُ مسوّدةٍ لا تُسرَّب ولو
عُرف معرّفُها. وغيابُ الصفِّ هنا هو نفسُه «غيرُ موجود»، ولا يُفرَّق عن «غيرُ
منشور»: الفرقُ نفسُه معلومة.
"""
import os
from pathlib import Path

from catalog_listings.api.models import ListingPhoto

# **أنواعٌ مسموحةٌ بقائمةٍ مغلقة، لا بما يستنتجه المتصفح.** و`svg` ليست فيها
# عمداً: ملفُّ SVG يحمل سكربتاً، ويُنفَّذ في أصل الصفحة لو خُدم كما هو — فصورةٌ
# يرفعها بائعٌ تصير شفرةً تعمل عند كلِّ من يتصفّح الفهرس.
TYPES = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".png": "image/png", ".webp": "image/webp",
}


def media_root() -> Path:
    return Path(os.environ.get("LISTING_MEDIA_ROOT", ".media/listings")).resolve()


def photo_bytes(listing_id: str, photo_id: str) -> tuple[str, bytes] | None:
    row = (
        ListingPhoto.objects.filter(id=photo_id, listing_id=listing_id)
        .values_list("storage_path", flat=True)
        .first()
    )
    if row is None:
        return None

    root = media_root()
    # **ويُتحقَّق أن الملفَّ تحت الجذر بعد الحلّ، لا قبله.** `storage_path` قيمةٌ
    # في القاعدة لا ثابتٌ في الشفرة: صفٌّ فيه `../../etc/passwd` — بعطبٍ في
    # الكتابة أو بحقنٍ — يقرأ خارجَ المخزن لو وُثق به. والحلُّ يكشف الروابط
    # الرمزية أيضاً، وهي الطريقُ الثاني إلى الخارج.
    target = (root / row).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        return None

    content_type = TYPES.get(target.suffix.lower())
    if content_type is None:
        return None
    return content_type, target.read_bytes()
