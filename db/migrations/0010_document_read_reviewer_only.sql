-- ═══════════════════════════════════════════════════════════════════════════
-- 0010 — قراءةُ مستندِ غيرِك للمراجِع الواحد المسمّى، لا لكلِّ إداريّ
-- ═══════════════════════════════════════════════════════════════════════════
--
-- **ما تُصلحه**: `authorize_document_read` في `0005_document_retention.sql:194`
-- تحرس قراءةَ مستندِ غيرِك بـ`app_is_admin()`. و`0009_named_reviewer.sql` يقول
-- بالحرف إن `app_is_reviewer()` «تحلّ محلّ `app_is_admin()` **في كل ما يخصّ
-- المستندات** وطابور المراجعة وقرارها» — **وأُعلن الاستبدالُ ولم يقع هنا.**
--
-- **وأثرُ بقائه**: `is_reviewer` عليه فهرسٌ فريدٌ جزئيٌّ يمنع أكثرَ من واحد
-- (`app_user_one_reviewer_idx`)، **و`is_admin` عمودٌ منطقيٌّ بلا قيد**
-- (`0001_init.sql:13`) — فأيُّ عددٍ من الإداريين، **وكلُّ واحدٍ منهم يأذن لنفسه
-- بقراءة بطاقةِ أيِّ مستخدمٍ وصورةِ وجهه**. وهو بعينه ما يمنعه MELK-0002،
-- والاختبارُ المنصوصُ عليه في سبك 02 — «إداريٌّ بلا `is_reviewer` يقرأ مستنداً
-- ⇒ يفشل» — **لم يكن مكتوباً**، فلم يُمسَك.
--
-- **ولماذا هجرةٌ جديدة لا تعديلٌ في `0005`**: الهجراتُ المنفَّذة لا تُعدَّل
-- (ADR-0005)، **وأبعدُ من ذلك**: `0005` تجري **قبل** `0009` في
-- `PLATFORM_SERIES`، فما كان بوسعها الإحالةُ إلى `app_is_reviewer()` أصلاً —
-- **وهذا على الأرجح سببُ بقاء الثغرة**. فموضعُ هذا الملف **بعد `0009`**.
--
-- **وما لا يتغيّر**: التوقيعُ كما هو (`create or replace` لا يغيّره، والصلاحيةُ
-- الممنوحة مربوطةٌ بالتوقيع فلا تُعاد) · والأثرُ يسبق التسليم كما هو · وإذنُ
-- المرةِ الواحدة · ورفضُ إذنِ نفسِ المعاملة · ونافذةُ الخمس دقائق في
-- `read_verification_document` — **لا تُمسّ**.
--
-- **وعمودُ `as_admin` يبقى باسمه**: هو بيانٌ في جدولٍ وفي حِملِ حدثٍ مؤرشَف،
-- وإعادةُ تسميته تغييرُ مخططٍ يمسّ تفسيرَ الماضي. **ودلالتُه الصحيحةُ: قراءةٌ
-- بصفةٍ لا بملكية** — وهي الآن صفةُ المراجِع لا صفةُ الإدارة، ويُسجَّل ذلك في
-- تعليقٍ لا بتغيير اسم.

begin;

create or replace function authorize_document_read(p_document_id uuid) returns uuid
language plpgsql security definer set search_path = public, pg_temp as $$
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
  v_as_admin := (v_owner <> v_user);
  if v_as_admin and not app_is_reviewer() then
    -- «لا صلاحية» مُبقاةٌ في صدر الرسالة بقصد: تأكيدٌ قائمٌ في
    -- `test_document_retention.py` يطابقها، والحدُّ لم يتغيّر — اتّسعت دقّتُه فقط.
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

comment on function authorize_document_read(uuid) is
  'يودع إذنَ قراءةٍ لمرةٍ واحدة بأثره قبل التسليم. '
  'قراءةُ مستندِ غيرِك للمراجِع الواحد المسمّى وحدَه — app_is_reviewer() لا app_is_admin() (MELK-0002 · 0009).';

comment on column document_read_grant.as_admin is
  'قراءةٌ بصفةٍ لا بملكية: صاحبُ المستند false، والمراجِعُ true. '
  'والاسمُ تاريخيٌّ من حين كانت الصفةُ صفةَ الإدارة — والحارسُ الآن app_is_reviewer() (0010).';

commit;
