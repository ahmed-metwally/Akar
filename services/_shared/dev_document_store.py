"""مخزنُ مستنداتٍ للتطوير — قائمٌ مقامَ المخزن الحقيقي خلف نفس حدِّ الدوالّ.

`verification_document` يقول بنصِّ تعليقه «المخزن خارج Postgres»، **ولا مخزنَ في
المنظومة**: `docker-compose.yml` فيه خدمةُ قاعدةٍ واحدة. فهذا بديلٌ يفتح المسار.

**وما لا يُدَّعى هنا**:

- **لا تعمية.** لا `cryptography` في بيئة المشروع، وتعميةٌ مُخترَعةٌ بـXOR أسوأُ من
  غيابها: يُكتب «مُعمّى» فيُبنى عليه. فالبايتاتُ تُحفظ صريحةً، و`key_ref` يقول ذلك
  بنصِّه، والمجلدُ مُستبعَدٌ من git.
- **ولا مديرَ أسرار.** `wrapped_key` علامةٌ ثابتةٌ لا مفتاحٌ مُغلَّف — وقرارُ المخزن
  السرّي مفتوح (`08/06`).

**والمحروسُ الذي يبقى صحيحاً هو حدُّ الوصول**: لا تُسلَّم ورقةٌ إلا بإذنٍ أُنشئ في
معاملةٍ سابقة واستُهلك، وكلُّ قراءةٍ تُكتب في السجلّ (MELK-0002). وذلك كلُّه في
القاعدة لا هنا، فاستبدالُ هذا الملفِّ بمخزنٍ حقيقيٍّ لا يمسّ من يناديه.
"""
import hashlib
import os
import uuid
from pathlib import Path

#: علامةٌ مكان المفتاح المُغلَّف. **ليست مفتاحاً**، وطولُها يكفي لعمودٍ `bytea`.
DEV_WRAPPED_KEY = b"DEV-NO-KEY-PLAINTEXT-STORE"

#: ويُقرأ في القاعدة فيُعرف أن الصفَّ من بيئة تطوير.
DEV_KEY_REF = "dev:plaintext:no-key-manager"

ROOT = Path(os.environ.get("DEV_DOCUMENT_STORE", ".devstore/documents"))


def put(data: bytes, suffix: str = ".svg") -> dict:
    """يحفظ البايتات ويُرجع ما يطلبه `store_verification_document`."""
    ROOT.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4()}{suffix}"
    (ROOT / name).write_bytes(data)
    return {
        "storage_path": f"dev://documents/{name}",
        "content_hash": hashlib.sha256(data).hexdigest(),
        "wrapped_key": DEV_WRAPPED_KEY,
        "key_ref": DEV_KEY_REF,
        "byte_size": len(data),
    }


def get(storage_path: str) -> bytes:
    """يقرأ بالمسار المُخزَّن. **ولا يفحص إذناً**: الإذنُ شأنُ القاعدة.

    وهذه الدالّةُ لا تُنادى إلا بعد أن تُسلّم `read_verification_document` الصفَّ،
    فهي ذراعُ التسليم لا بوّابتُه. وخلطُهما هو ما يجعل المخزنَ بوّابةً ثانيةً
    تُنسى عند الاستبدال.
    """
    prefix = "dev://documents/"
    if not storage_path.startswith(prefix):
        raise ValueError(f"مسارٌ ليس من مخزن التطوير: {storage_path}")
    return (ROOT / storage_path[len(prefix):]).read_bytes()
