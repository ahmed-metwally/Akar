-- 0011_identity_verification_level.sql — «هوية» مستوى تحقّق، كما تكتبه 0009
--
-- **مسارُ رفع المالك كان يسقط عند أول مستند.** `open_identity_verification`
-- (`0009`) تفتح سجلَّ التحقق بـ`level = 'identity'`، و`verification_level` لا
-- يعرف إلا مستوياتِ الملكية الأربعة (`db/migrations/0001_init.sql:30`). فكان كلُّ
-- رفعٍ يرجع 400 «invalid input value for enum» — **ولم يُمسكه اختبار**:
-- `test_owner_upload` يقرأ نصَّ الدالّة ولا يناديها، وPL/pgSQL لا يفحص القيمةَ
-- عند الإنشاء. فظهر أولَ مرةٍ حين رُفع مستندٌ من صفحة الحساب على قاعدةٍ حيّة.
--
-- **والقيمةُ هي المقصودةُ لا الدالّة**: `db/fixtures/seed_documents.py` يكتب
-- `'identity'` بعينها، وسجلُّ تحقّقِ الهوية بلا عقار (`property_id` فارغ) — بطاقةٌ
-- وتحقّقٌ حيٌّ مرةً للحساب كلِّه، بخلاف مستوياتِ الملكية التي تقع على عقار.
--
-- **ورقمُها 0011 لا 0010**: `0010_publish_evidence_approved.sql` في فرع
-- `feat/68-ownership-evidence` غيرِ المدموج.
--
-- **ولا ينكشف المستوى للعميل**: `test_no_trust_tiers` يمنع `verification_level`
-- في أيِّ ردّ — هذا حقلٌ داخليٌّ يقول ماذا رُوجِع، لا درجةُ ثقةٍ تُعرض.

begin;

-- `add value` داخل معاملةٍ جائزٌ منذ PostgreSQL 12، والقيمةُ لا تُستعمل هنا.
alter type public.verification_level add value if not exists 'identity';

commit;
