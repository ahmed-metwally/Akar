-- ═══════════════════════════════════════════════════════════════════════════
-- 0007 — قراءةُ مستندِ غيرِك للمراجِع الواحد المسمّى، لا لكلِّ إداريّ
-- ═══════════════════════════════════════════════════════════════════════════
--
-- **ما تُصلحه**: `verification.authorize_document_read` تحرس قراءةَ مستندِ غيرِك
-- بـ`app_is_admin()`. و`db/migrations/0009_named_reviewer.sql` ينصّ أن
-- `app_is_reviewer()` «تحلّ محلّ `app_is_admin()` **في كل ما يخصّ المستندات**
-- وطابور المراجعة وقرارها» — **وأُعلن الاستبدالُ ولم يقع في هذه الدالّة.**
--
-- **وأثرُ بقائه**: `is_reviewer` عليه فهرسٌ فريدٌ جزئيٌّ يمنع أكثرَ من واحد
-- (`app_user_one_reviewer_idx`)، **و`is_admin` عمودٌ منطقيٌّ بلا قيد**
-- (`db/migrations/0001_init.sql:13`) — فأيُّ عددٍ من الإداريين، **وكلُّ واحدٍ منهم
-- يأذن لنفسه بقراءة بطاقةِ أيِّ مستخدمٍ وصورةِ وجهه**. وهو ما يمنعه MELK-0002،
-- والاختبارُ المنصوصُ عليه في سبك 02 — «إداريٌّ بلا `is_reviewer` يقرأ مستنداً ⇒
-- يفشل» — **لم يكن مكتوباً**، فلم يُمسَك. **والدالّةُ هي المنفذُ الوحيد**:
-- `verification_document` بلا سياسةِ RLS أصلاً، و`revoke all` عن دور التطبيق،
-- و«functions only» — فحارسُها هو الحدُّ كلُّه.
--
-- ═══ ولمَ في سلسلة `verification` لا في سلسلة المنصّة ═══
--
-- **أولُ صياغةٍ لهذا الإصلاح وُضعت في `db/migrations/0010` بعد `0009`، وكانت خطأً
-- في موضعين**: الدالّةُ تنتقل إلى هذا المخطط في `0002` من هذه السلسلة، **وهي تجري
-- بعد سلسلة المنصّة كلِّها** — فملفٌّ هناك لا يجد `verification.authorize_document_read`
-- على قاعدةٍ نظيفة. **وأخطرُ من ذلك**: `create or replace` بلا تأهيلٍ يُنشئ نسخةً
-- ثانيةً في `public` بدل أن يستبدل الأصل، **فتبقى الثغرةُ مفتوحةً وتُظن مُغلَقة** —
-- وقد وقع ذلك فعلاً عند أول تطبيق، وأُسقطت النسخةُ الدخيلةُ بيد.
--
-- **فكلُّ اسمٍ هنا مؤهَّلٌ بمخططه**، و`search_path` هو نفسُه الذي يضبطه `0002`:
-- `verification, public, pg_temp`. **والمسارُ لا التأهيلُ في الجسم** للسبب المكتوب
-- في `0002` §3: الجسمُ يمسّ `event` و`app_current_user()` خارجَ مخططه.
--
-- **وما لا يتغيّر**: التوقيعُ كما هو (`create or replace` لا يغيّره، والصلاحيةُ
-- الممنوحة مربوطةٌ بالتوقيع فلا تُعاد) · والأثرُ يسبق التسليم · وإذنُ المرةِ
-- الواحدة · ورفضُ إذنِ نفسِ المعاملة · ونافذةُ الخمس دقائق في
-- `read_verification_document` — **لا تُمسّ**.
--
-- **وعمودُ `as_admin` يبقى باسمه**: بيانٌ في جدولٍ وفي حِملِ حدثٍ مؤرشَف، وإعادةُ
-- تسميته تغييرُ مخططٍ يمسّ تفسيرَ الماضي. **ودلالتُه الصحيحة: قراءةٌ بصفةٍ لا
-- بملكية** — وهي الآن صفةُ المراجِع، ويُسجَّل ذلك في تعليقٍ لا بتغيير اسم.

begin;

create or replace function verification.authorize_document_read(p_document_id uuid)
returns uuid
language plpgsql security definer
set search_path = verification, public, pg_temp as $$
declare
  v_user     uuid := app_current_user();
  v_owner    uuid;
  v_as_admin boolean;
  v_grant    uuid;
begin
  if v_user is null then
    raise exception 'لا هوية مضبوطة على الاتصال';
  end if;

  select user_id into v_owner from verification_document where id = p_document_id;
  if v_owner is null then
    raise exception 'مستند غير موجود';
  end if;

  -- القراءةُ بصفةٍ لا بملكية: للمراجِع الواحد المسمّى وحدَه (MELK-0002).
  -- وصلاحيةُ الإدارة لا تكفي هنا، وإن كفت للإيقاف والحظر وحلّ البلاغ (0009).
  -- و«لا صلاحية» مُبقاةٌ في صدر الرسالة بقصد: تأكيدٌ قائمٌ في
  -- `test_document_retention.py` يطابقها، والحدُّ لم يتغيّر — اتّسعت دقّتُه.
  v_as_admin := (v_owner <> v_user);
  if v_as_admin and not app_is_reviewer() then
    raise exception 'لا صلاحية: قراءةُ مستندِ غيرِك للمراجِع الواحد المسمّى وحدَه (MELK-0002).';
  end if;

  insert into event (type, actor_id, payload)
  values ('document.read_authorized', v_user,
          jsonb_build_object('document_id', p_document_id, 'as_admin', v_as_admin));

  insert into document_read_grant (document_id, granted_to, as_admin)
  values (p_document_id, v_user, v_as_admin)
  returning id into v_grant;

  return v_grant;
end $$;

comment on function verification.authorize_document_read(uuid) is
  'يودع إذنَ قراءةٍ لمرةٍ واحدة بأثره قبل التسليم. '
  'قراءةُ مستندِ غيرِك للمراجِع الواحد المسمّى وحدَه — app_is_reviewer() لا app_is_admin() (MELK-0002 · 0009).';

comment on column verification.document_read_grant.as_admin is
  'قراءةٌ بصفةٍ لا بملكية: صاحبُ المستند false، والمراجِعُ true. '
  'والاسمُ تاريخيٌّ من حين كانت الصفةُ صفةَ الإدارة — والحارسُ الآن app_is_reviewer().';

-- **وإسقاطُ النسخة الدخيلة في `public`** إن وُجدت: خلّفتها الصياغةُ الأولى غيرُ
-- المؤهَّلة. وهي بمسارٍ خاطئ فتسقط عند أول نداءٍ حقيقيّ، **لكنها تُقدَّم على الأصل
-- لمن مسارُه `public` أولاً** — فبقاؤها عطبٌ صامت. والحارسُ يجعل هذا آمنَ التكرار.
drop function if exists public.authorize_document_read(uuid);

commit;
