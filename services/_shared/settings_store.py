"""قراءةُ القيم القابلة للضبط من مخطط الخدمة نفسها — #90 · MELK-0023.

**ولا وسيطَ افتراضيّ في هذه الدالّة، بقصد.** الثابتُ الاحتياطي يعني قيمتين للحقّ
الواحد، وتُقرأ إحداهما حين تُنسى الأخرى — فيعمل النظامُ بقيمةٍ لم يضبطها أحد،
ويبدو أنه يعمل. و`setting(key, default=...)` هو ذلك الثابتُ بصيغةٍ مهذَّبة، فلا
توقيعَ له هنا أصلاً: ما لا يُكتب لا يُنسى.

وغيابُ المفتاح يصل من القاعدة خطأً مرفوعاً (P0001)، فيُترجَم هنا إلى
`SettingMissing` — ويُترك ليصعد. فمسارٌ يبتلعه ليعمل بقيمةٍ من عنده هو الثابتُ
الاحتياطي نفسُه في موضعٍ آخر.
"""
from django.db import connection, ProgrammingError


class SettingMissing(RuntimeError):
    """مفتاحٌ مطلوبٌ غيرُ مضبوطٍ في مخطط الخدمة."""


def setting(schema: str, key: str) -> str:
    """القيمةُ النصّية للمفتاح في مخطط الخدمة. ترفع `SettingMissing` إن غاب.

    و`schema` وسيطٌ لأن الدالّةَ في القاعدة واحدةٌ لكل مخطط: كلُّ خدمةٍ تُمرّر
    مخططَها هي، وصلاحيةُ النداء تمنع أن تُمرّر غيرَه — دورُ الخدمة لا يملك
    `execute` على دالّة مخططٍ آخر، فالوسيطُ الخاطئ يسقط بـ42501 لا يُقرأ بهدوء.
    """
    if not schema.isidentifier():
        raise ValueError(f"اسمُ مخططٍ غيرُ صالح: {schema!r}")
    with connection.cursor() as cur:
        try:
            cur.execute(f'select "{schema}".setting(%s)', [key])
        except ProgrammingError as exc:
            raise SettingMissing(f"{schema}.{key}") from exc
        row = cur.fetchone()
    if row is None or row[0] is None:
        raise SettingMissing(f"{schema}.{key}")
    return row[0]
