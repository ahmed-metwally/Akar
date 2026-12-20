"""المطابقةُ الآلية لأسماء حاملي العدّادات.

**ولا رفضَ آليَّ هنا بالمرة** (MELK-0005). المخرجُ قيمتان: `matched` و
`unresolved` — ولا ثالثة. والسببُ أن عدم نقل العداد في مصر هو القاعدةُ لا
الاستثناء: رفضٌ آليٌّ على عدم تطابق الاسم يرفض معه تاجرَ العقارات وكتلةً كبيرة
من الملّاك الصادقين، ولأجل واحدٍ يكذب. فالآلةُ تُمرِّق الواضحَ وتُحيل ما عداه
إلى بشر.

والمخرجُ الثاني أهمُّ من الأول: **السببُ المكتوب** — أيُّ قاعدةٍ طابقت وكيف.
المراجِعُ يقرؤه ولا يُعيد العملَ بعينه، وهو ما يجعل الآلةَ تُخفِّف عنه بدل أن
تضيف شاشةً أخرى يراجعها.
"""

import re
import unicodedata

# ═════════════ التطبيع ═════════════
# الاسمُ المصريُّ يُكتب بصورٍ شتّى: «إبراهيم» و«ابراهيم» و«آبراهيم»، و«يحيى»
# و«يحيي»، و«فاطمة» و«فاطمه». والمقارنةُ قبل التطبيع تُحيل كلَّ هؤلاء إلى بشر
# بلا داعٍ — وطابورُ المراجِع أضيقُ عنقٍ في المنتج (MELK-0002).
_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_FOLD = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ى": "ي", "ئ": "ي",
    "ة": "ه",
    "ؤ": "و",
})

# ألقابٌ تُسبق الاسمَ ولا تُميّزه. حذفُها قبل المقارنة لا بعدها: «الحاج محمد
# أحمد علي» و«محمد أحمد علي» شخصٌ واحد، ولا يُحالان إلى المراجِع لأجل لقب.
_TITLES = {"السيد", "السيده", "الشيخ", "الحاج", "الحاجه", "الدكتور", "الاستاذ",
           "المهندس", "مدام", "الانسه"}


def fold(name):
    """الاسمُ إلى صورةٍ واحدة تُقارَن."""
    if not name:
        return []
    text = unicodedata.normalize("NFKC", str(name))
    text = _DIACRITICS.sub("", text).translate(_FOLD)
    parts = [p for p in re.split(r"[^\w]+", text) if p]
    # اللقبُ يُحذف من المقدمة وحدَها: «محمد الحاج» اسمٌ، و«الحاج محمد» لقبٌ واسم.
    while parts and parts[0] in _TITLES:
        parts.pop(0)
    return parts


# ═════════════ القواعد ═════════════
MATCHED = "matched"
UNRESOLVED = "unresolved"


def _tail(parts, n=3):
    return parts[-n:] if len(parts) >= n else parts


def _head(parts, n=3):
    return parts[:n] if len(parts) >= n else parts


def match(lister_name, holder_name, relation):
    """ترجع `(result, basis)`.

    و`basis` نصٌّ للمراجِع لا للسجلّ: يقول أيَّ قاعدةٍ طُبِّقت وعلى أيِّ جزءٍ
    من الاسمين — فيحكم على المطابقة لا يُعيدها.
    """
    lister = fold(lister_name)
    holder = fold(holder_name)

    if not lister or not holder:
        return UNRESOLVED, "أحدُ الاسمين ناقص، فلا مقارنة."

    if relation == "self":
        if lister == holder:
            return MATCHED, "العدّادُ باسم المُعلِن نفسِه، والاسمان متطابقان بعد التطبيع."
        return UNRESOLVED, (
            "الصلةُ المُعلَنة «نفسه» والاسمان مختلفان: "
            f"«{' '.join(lister)}» مقابل «{' '.join(holder)}»."
        )

    if relation == "father":
        # اسمُ الأب = الثلاثةُ الأخيرة من اسم المُعلِن الرباعي.
        if len(lister) >= 4 and _tail(holder) == _tail(lister):
            return MATCHED, (
                "قاعدةُ الأب: الثلاثةُ الأخيرة من اسم المُعلِن "
                f"«{' '.join(_tail(lister))}» توافق اسمَ حامل العداد."
            )
        return UNRESOLVED, "قاعدةُ الأب لم تنطبق على الاسمين كما كُتبا."

    if relation == "brother":
        if len(lister) >= 4 and len(holder) >= 4 and _tail(holder) == _tail(lister):
            return MATCHED, (
                "قاعدةُ الأخ: الاسمان يشتركان في الثلاثة الأخيرة "
                f"«{' '.join(_tail(lister))}»."
            )
        return UNRESOLVED, "قاعدةُ الأخ لم تنطبق على الاسمين كما كُتبا."

    if relation == "son":
        if len(holder) >= 4 and _head(holder[1:]) == _head(lister):
            return MATCHED, (
                "قاعدةُ الابن: اسمُ حامل العداد يحمل الثلاثة الأولى من اسم المُعلِن "
                f"«{' '.join(_head(lister))}» بعد اسمه الأول."
            )
        return UNRESOLVED, "قاعدةُ الابن لم تنطبق على الاسمين كما كُتبا."

    if relation == "mother":
        # **`unresolved` دائماً، وليس عطباً.** سلسلةُ اسم الأم من ناحية أبيها،
        # فلا تُستخرج من بطاقة المُعلِن أصلاً. وادّعاءُ مطابقةٍ هنا ادّعاءُ
        # تحقُّقٍ لا أساسَ له (MELK-0005).
        return UNRESOLVED, (
            "صلةُ الأم لا تُطابَق آلياً: سلسلةُ اسمها من ناحية أبيها ولا تظهر "
            "في بطاقة المُعلِن. والحكمُ للمراجِع."
        )

    if relation == "principal":
        return UNRESOLVED, (
            "صلةُ الموكِّل لا تُطابَق آلياً: اسمُه في ورقة التوكيل وحدها ولا "
            "يظهر في بطاقة المُعلِن. والحكمُ للمراجِع مع التوكيل."
        )

    return UNRESOLVED, f"صلةٌ غيرُ معروفة: {relation}."
