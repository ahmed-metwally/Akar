-- 0003_reviewer_identity.sql — المراجِعُ شخصٌ واحدٌ مسمّى، وهويتُه هنا
--
-- تذكرة #40 · MELK-0002 · MELK-0023 · MELK-0036 (القرارُ المكتوب).
--
-- **وصفةٌ منطقيةٌ ليست هويةً.** `app_is_admin()` يملكها كلُّ إداري، وMELK-0002
-- يحصر المراجِعَ في **شخصٍ واحدٍ مسمّى**. فقراءةُ مستندٍ بصلاحية `is_admin` تعني
-- أن أيَّ إداريٍّ — اليوم أو بعد ثلاث توظيفات — يقرأ مستندات آلاف المصريين.
--
-- **وقيمةٌ قابلة للضبط لا صفٌّ ولا جدول.** شخصٌ واحدٌ لا يحتاج جدولاً، وجدولٌ
-- يحتمل صفّين يحتمل مراجِعَين — فالقيدُ **بنيويٌّ**: مفتاحٌ واحدٌ قيمتُه واحدة،
-- لا تحقّقٌ في الكود يُنسى. والآليةُ هي آليةُ §ت-16 المبنيّة في `0008` (#90).
--
-- **ولمَ لا إسقاطٌ محليٌّ من حدثِ تعيين**، وهو الخيارُ الثاني في التذكرة: عقدُ
-- ذلك الحدث **غيرُ موجودٍ في `ARCHITECTURE.md` §6**، وناقلُ الأحداث نفسُه قرارٌ
-- مفتوح (#37) وعقودُها تذكرةٌ محجوبة (#38). فالإسقاطُ يعني بناءَ ناقلٍ وعقدٍ
-- وأرشيفٍ **قبل** أن يُقرأ مستندٌ واحد. ومحرّكُ إعادة النظر معلنٌ في MELK-0036:
-- **تعدُّدُ المراجِعين**، لا الحجم.

begin;

-- ═════════════ ١ · الهوية ═════════════
-- `security definer` لأن الدالّةَ تُنادى من تعبير سياسةٍ يُنفَّذ بصلاحية الدور
-- المستعلِم، وقيمُ `verification` لا يقرؤها إلا دورُها. وبغير ذلك تسقط كلُّ
-- قراءةٍ بـ42501 بدل أن تُجيب.
--
-- والمسارُ `pg_catalog` وحده: كلُّ مرجعٍ مؤهَّل.
create or replace function verification.reviewer_id() returns uuid
language plpgsql stable security definer set search_path = pg_catalog, pg_temp as $$
begin
  -- وغيابُ المفتاح يصعد كما هو من `verification.setting()`: لا ثابتَ احتياطياً،
  -- ولا `null` يُمرَّر فيُقرأ «لا مراجِعَ لأحد» أو — أسوأ — «الكلُّ مراجِع».
  return verification.setting('reviewer_user_id')::uuid;
end $$;

comment on function verification.reviewer_id() is
  'هويةُ المراجِع الوحيد (MELK-0002). قيمةٌ قابلة للضبط في مخطط verification، لا صفٌّ ولا قراءةٌ عبر حدّ.';

create or replace function verification.app_is_reviewer() returns boolean
language plpgsql stable security definer set search_path = pg_catalog, pg_temp as $$
begin
  return public.app_current_user() = verification.reviewer_id();
end $$;

-- والنداءُ متاحٌ لمن تقوم عليه السياسات، كدوالّ الهوية في `0007` §2: تعبيرُ
-- السياسة يُنفَّذ بصلاحية المستعلِم، فدورٌ بلا `execute` لا يقرأ الجدولَ أصلاً.
grant execute on function verification.app_is_reviewer() to akar_verification;

-- **ولا منحَ للدور الموروث**، وقد جُرِّب فحمرّت البوابة: الفرعُ (س) في `0006` لا
-- يُعفيه من عبور الدوالّ. وهو الصواب هنا لا عائقاً: `0002` سحب صلاحيتَه على
-- جداول `verification` كلِّها، فلا جدولَ تُنادى هذه السياسةُ من أجله بدوره —
-- ومنحٌ لدورٍ لا يقرأ شيئاً هو بالضبط الصلاحيةُ التي تنتظر أول `grant` متعجّلة.

-- ولا `reviewer_id()` لأحدٍ غير دور الخدمة: مَن يحتاج أن **يعرف من المراجِع**
-- غيرُ مَن يحتاج أن يعرف **أهو المراجِع**. والثاني كافٍ للسياسات.
grant execute on function verification.reviewer_id() to akar_verification;

-- ═════════════ ٢ · صفُّ التحقق يقرؤه المراجِعُ لا كلُّ إداري ═════════════
-- وهذا هو «صفُّ المراجعة» اليوم: الموافقةُ سجلُّ المستخدم، وصفُّ التحقق هو ما
-- يُراجَع. فالأولى تبقى على صلاحية الإدارة كما تنصّ التذكرة، والثاني ينتقل.
drop policy if exists verification_read on verification.verification;
create policy verification_read on verification.verification for all
  using (user_id = public.app_current_user() or verification.app_is_reviewer());

-- ═════════════ ٣ · وبوّابةُ المستند ═════════════
-- **والجسمُ يُعاد كتابتُه هنا لأن التغييرَ فيه هو المقصود**، لا لأن النقلَ
-- اقتضاه (قارن `0002`: هناك رُفض إعادةُ الكتابة لأنها كانت ستنسخ منطقاً بلا
-- تغيير). والمتغيّرُ سطرٌ واحد: `app_is_admin()` ← `verification.app_is_reviewer()`.
--
-- وما لم يتغيّر يبقى كما هو بنصّه: الهويةُ شرطٌ في أول المسار، والأثرُ يُودَع
-- **قبل** أن يُسلَّم الإذن، والإذنُ صفٌّ يُستهلَك في معاملةٍ ثانية.
create or replace function verification.authorize_document_read(p_document_id uuid)
returns uuid
language plpgsql security definer set search_path = verification, public, pg_temp as $$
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

  v_as_reviewer := (v_owner <> v_user);
  if v_as_reviewer and not verification.app_is_reviewer() then
    raise exception 'لا صلاحية لقراءة هذا المستند';
  end if;

  insert into event (type, actor_id, payload)
  values ('document.read_authorized', v_user,
          jsonb_build_object('document_id', p_document_id, 'as_admin', v_as_reviewer));

  insert into document_read_grant (document_id, granted_to, as_admin)
  values (p_document_id, v_user, v_as_reviewer)
  returning id into v_grant;

  return v_grant;
end $$;

-- والمنحُ يُعاد لأن `create or replace` على دالّةٍ قائمةٍ يُبقي صلاحياتها، لكنّ
-- هذه السلسلة تُطبَّق قبل `0007` و`0008` — فالمنحُ الصريحُ هنا لا يعتمد ترتيباً.
grant execute on function verification.authorize_document_read(uuid) to akar_verification;

commit;
