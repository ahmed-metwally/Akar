"""أيُّ نموذجٍ يُقرأ على أيِّ اتصال.

الموجِّهُ ليس تيسيراً: الاتصالان بدورين، ودورُ `catalog` لا `usage` له على
`listings` ولا العكس. فنموذجٌ يُقرأ على الاتصال الخطأ لا يُرجع صفوفاً ناقصة —
يرفع «permission denied for schema». وهذا مقصود: الخطأُ صريحٌ عند أول طلبٍ
في التطوير، لا تسريبٌ صامتٌ في الإنتاج.
"""


class SchemaRouter:
    """يوجّه بالاتصال المعلَن على الموديل نفسه (`DB_ALIAS`)."""

    @staticmethod
    def _alias(model):
        return getattr(model, "DB_ALIAS", None)

    def db_for_read(self, model, **hints):
        return self._alias(model)

    def db_for_write(self, model, **hints):
        return self._alias(model)

    def allow_relation(self, obj1, obj2, **hints):
        # علاقةٌ بين موديلين على اتصالين مختلفين **لا تُسمح**: لو سُمحت لحاول
        # Django انضماماً عبر الحدّ، وهو ما يمنعه MELK-0022. والقراءةُ عبر الحدّ
        # إسقاطٌ محلي يكتبه الكود صراحةً، لا انضمامٌ يحدث بالصدفة.
        a, b = self._alias(type(obj1)), self._alias(type(obj2))
        return True if a == b else None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        # لا هجراتِ Django بحال: السكيمةُ يملكها SQL المكتوب بيد، والموديلات
        # `managed = False` (`.scratch/00-product-spec/spec.md` §ت-2).
        return False
