-- 0008_reviewer_document_index.sql — سردُ مستنداتِ مُعلِنٍ للوحة المراجعة
--
-- **اللوحةُ كانت تحكم على ورقةٍ لا تراها.** `ownership_evidence` يحمل نوعَ المستند
-- ولا يحمل مرجعَه، و`evidence.html` لا تعرض ورقةً ولا رابطاً موقَّعاً — ولم يكن ثمّ
-- ما يُعرض أصلاً: `store_verification_document` لا يناديها إلا الاختبارات.
-- فصارت المراجعةُ حكماً على حقولٍ كتبها المُعلِنُ بنفسه (تذكرة #240).
--
-- ═══ ولمَ دالّةٌ لا استعلام ═══
--
-- `verification_document` موسومٌ `ACCESS: functions only` ومسحوبٌ من `akar_app`
-- (`db/migrations/0005` §٦). فسردُه باستعلامٍ مباشر يسقط بانعدام الصلاحية — وهو
-- الحدُّ المقصود لا عقبةٌ تُلتَفُّ.
--
-- ═══ والسردُ وصفٌ لا محتوى ═══
--
-- **ولا `storage_path` في مخرَجها ولا `wrapped_key` ولا `content_hash`.** من عرف
-- المسارَ لم يحتج إذناً، فيسقط حدُّ «لا تُسلَّم ورقةٌ إلا بإذنٍ أُنشئ في معاملةٍ
-- سابقة» (MELK-0002). والمحتوى يبقى خلف `authorize_document_read` ثم
-- `read_verification_document`، وكلُّ قراءةٍ تكتب في سجلِّ الوصول.
--
-- **والسردُ نفسُه لا يُكتب في السجلّ بقصد**: السجلُّ يُجيب «مَن فتح بطاقةَ فلان»،
-- وإغراقُه بسطرٍ لكل فتحِ شاشةٍ يُفقده هذه الإجابة. ومن سرد ولم يفتح لم يرَ شيئاً.

begin;

create or replace function verification.documents_for_lister(p_lister_id uuid)
returns table (
  document_id uuid,
  kind        document_kind,
  byte_size   integer,
  uploaded_at timestamptz,
  key_ref     text
)
language sql stable security definer
set search_path = verification, public, pg_temp as $$
  select d.id, d.kind, d.byte_size, d.uploaded_at, d.key_ref
  from verification.verification_document d
  where d.user_id = p_lister_id and app_is_reviewer()
$$;

comment on function verification.documents_for_lister(uuid) is
  'وصفُ مستنداتِ مُعلِنٍ للمراجِع المسمّى: النوعُ والحجمُ ووقتُ الرفع. '
  'ولا مسارَ تخزينٍ ولا محتوى — المحتوى خلف authorize_document_read بإذنٍ وسجلّ. '
  'وتُرجع صفراً لغير المراجِع، فالشرطُ في جسمها لا في من يناديها.';

revoke execute on function verification.documents_for_lister(uuid) from public;
grant execute on function verification.documents_for_lister(uuid) to akar_verification;

commit;
