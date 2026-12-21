-- 0009_document_gate_reviewer.sql — بوّابةُ المستند تسأل عن المراجِع
--
-- **`0008_named_reviewer` فصل الصلاحيتين، والمستنداتُ لم تنتقل.** نقل الطابورَ
-- وقرارَه في `verification/0002` إلى `app_is_reviewer()`، وبقي
-- `authorize_document_read` — **وهو البوّابةُ الوحيدة على المستند نفسِه** —
-- يسأل `app_is_admin()`. فتعرُّضُ بطاقاتِ المصريين وسنداتِ ملكياتهم ظلّ بعددِ
-- مَن في لوحة الإدارة، وهو بعينه ما كُتب `0008` ليُغلقه.
--
-- وقِيس قبل الإصلاح: المراجِعُ المسمّى **يُمنع**، والإداريُّ الذي ليس مراجِعاً
-- **يُؤذن له** (`services/tests/test_document_gate_reviewer.py`).
--
-- ═══ وموضعٌ واحدٌ يُنقل لا أربعة ═══
-- التذكرةُ #162 قالت «أربعةَ مواضع»، وقراءةُ ما يحرسه كلُّ موضعٍ تُصغّرها إلى
-- واحد. المواضعُ الأربعة في `0005`:
--
--   سطر 72  · `consent_read`              → **تبقى للإدارة**
--   سطر 74  · `consent_withdrawal_read`   → **تبقى للإدارة**
--   سطر 212 · `authorize_document_read`   → **تنتقل للمراجِع**  ← هذه وحدَها
--   سطر 287 · سحبُ موافقةِ حسابٍ آخر       → **تبقى للإدارة**
--
-- **والموافقةُ سجلُّ امتثالٍ لا مستندَ تحقُّق**: لا تحمل صورةَ بطاقةٍ ولا سنداً،
-- وإنما أثرَ أن فلاناً وافق على نسخةِ سياسةٍ بعينها. وقراءتُها ومعالجةُ سحبها
-- عملُ إدارةٍ وامتثال، لا عملُ مراجعةِ ملكية. **ونقلُها إلى المراجِع يُضيّق
-- الإدارةَ عن عملها ولا يحمي مستنداً**، فـ`0008` نفسُه يقول: «الإيقافُ والحظرُ
-- وحلُّ البلاغ تبقى لـ`app_is_admin()`».
--
-- ═══ وموضعُه في الترتيب ═══
-- في `PLATFORM_SERIES` **بعد `0008`**: يستدعي `app_is_reviewer()` فلا بدّ أن
-- توجد. والترتيبُ هو مصفوفاتُ `db/apply.sh` لا أسماءُ الملفات.

begin;

-- ═════════════ ١ · السجلُّ لا يكذب على قارئه ═════════════
--
-- **العمودُ يُعاد تسميتُه ولا يُترك.** إذنٌ يُصدَر لمراجِعٍ ويُسجَّل
-- `as_admin = true` يجعل سجلَّ التدقيق يشهد بغير ما وقع — وسجلُّ التدقيق هو
-- **علّةُ وجود** هذه البوّابة ذاتِ الخطوتين. فاسمٌ باقٍ على معنىً منسوخٍ أسوأُ
-- من غيابه، لأن مَن يقرأه بعد سنةٍ يصدّقه.
alter table document_read_grant rename column as_admin to as_reviewer;

comment on column document_read_grant.as_reviewer is
  'هل أُصدر هذا الإذنُ بصفةِ المراجِع المسمّى (لا صاحبِ المستند)؟ '
  'كان اسمُه as_admin حتى 0009، حين انتقلت البوّابةُ من الإدارة إلى المراجعة.';

-- ═════════════ ٢ · البوّابة ═════════════
create or replace function authorize_document_read(p_document_id uuid) returns uuid
language plpgsql security definer set search_path = public, pg_temp as $$
declare
  v_user        uuid := app_current_user();
  v_owner       uuid;
  v_as_reviewer boolean;
  v_grant       uuid;
begin
  if v_user is null then
    raise exception 'لا هوية مضبوطة على الاتصال';
  end if;

  select user_id into v_owner from verification_document where id = p_document_id;
  if v_owner is null then
    raise exception 'مستند غير موجود';
  end if;

  -- **المراجِعُ لا الإدارة** (MELK-0002 · 0008_named_reviewer).
  v_as_reviewer := (v_owner <> v_user);
  if v_as_reviewer and not app_is_reviewer() then
    raise exception 'لا صلاحية لقراءة هذا المستند';
  end if;

  insert into event (type, actor_id, payload)
  values ('document.read_authorized', v_user,
          jsonb_build_object('document_id', p_document_id, 'as_reviewer', v_as_reviewer));

  insert into document_read_grant (document_id, granted_to, as_reviewer)
  values (p_document_id, v_user, v_as_reviewer)
  returning id into v_grant;

  return v_grant;
end $$;

commit;
