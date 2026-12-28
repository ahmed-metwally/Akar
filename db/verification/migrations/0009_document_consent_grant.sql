-- 0009_document_consent_grant.sql — منحُ موافقةِ الاحتفاظ، والجدولُ «بالدوالّ فقط»
--
-- **المسارُ كان مقطوعاً عند الموافقة.** `store_verification_document` ترفع
-- استثناءً صريحاً: «لا يُقبل رفع مستند بلا موافقة سارية على النسخة الحالية من
-- سياسة الاحتفاظ» (`db/migrations/0005` §٥). **ولا مسارَ في المنظومة يمنحها**:
-- جدولُ `consent` موسومٌ `ACCESS: functions only` ومسحوبٌ من `akar_app`، فالمنحُ
-- لا يكون باستعلامٍ مباشر — وهو الحدُّ المقصود لا عقبةٌ تُلتَفُّ (تذكرة #244).
--
-- ═══ والموافقةُ على نسخةٍ بعينها ═══
--
-- `consent.policy_version` مفتاحٌ أجنبيٌّ إلى `retention_policy`، والفهرسُ الفريد
-- `(user_id, kind, policy_version)` يجعل **نسخةً جديدةً من السياسة موافقةً
-- جديدة** (`0005:51`). فهذه الدالّةُ تمنح على **النسخة السارية وقتَ ندائها**، ولا
-- تُجدِّد قديمةً — ومن وافق على نسخةٍ ثم تغيّرت السياسةُ يُسأل ثانيةً. وذلك
-- مقصودُ ADR-0007، لا نقصٌ فيها.
--
-- **وصالحةٌ لإعادة النداء**: نداءٌ ثانٍ على نفس النسخة يُرجع نفسَ المُعرِّف ولا
-- يُنشئ صفّاً — فمسارُ رفعٍ يُعاد من المتصفح لا يُكثّر الموافقات (تذكرة #230).

begin;

create or replace function verification.grant_document_retention_consent()
returns uuid
language plpgsql volatile security definer
set search_path = verification, public, pg_temp as $$
declare
  v_user    uuid := app_current_user();
  v_version text;
  v_id      uuid;
begin
  if v_user is null then
    raise exception 'لا هوية مضبوطة على الاتصال';
  end if;

  v_version := verification.current_retention_policy();

  insert into verification.consent (user_id, kind, policy_version)
  values (v_user, 'document_retention', v_version)
  on conflict (user_id, kind, policy_version) do nothing
  returning id into v_id;

  if v_id is null then
    select id into v_id
    from verification.consent
    where user_id = v_user
      and kind = 'document_retention'
      and policy_version = v_version;
  end if;

  -- **والموافقةُ واقعةٌ تُسجَّل**: الأساسُ القانونيُّ لحفظ مستندٍ هو هذا الصفّ،
  -- ومَن يدقِّق بعد سنةٍ يسأل متى وُوفق وعلى أيِّ نسخة.
  insert into event (type, actor_id, payload)
  values ('consent.granted', v_user,
          jsonb_build_object('consent_id', v_id, 'kind', 'document_retention',
                             'policy_version', v_version));
  return v_id;
end $$;

comment on function verification.grant_document_retention_consent() is
  'يمنح موافقةَ الاحتفاظ لهوية الاتصال على النسخة السارية، ويُرجع معرّفَها. '
  'صالحةٌ لإعادة النداء: لا تُكثّر الموافقات على نفس النسخة.';

revoke execute on function verification.grant_document_retention_consent() from public;
grant execute on function verification.grant_document_retention_consent()
  to akar_verification;

-- ═══ وسجلُّ التحقق يُفتح بأولِ مستند ═══
--
-- `store_verification_document` تطلب `verification_id` قائماً، و`verification`
-- جدولٌ «بالدوالّ فقط» كذلك — فلا يُفتح باستعلام. **و`document_hash` فيه غيرُ
-- فارغٍ إلزاماً** (`db/migrations/0001_init.sql`)، فيُفتح السجلُّ **بأولِ مستندٍ
-- ويحمل بصمتَه**: هذا معناه لا قيمةً مُختلَقةً تُرضي القيد. وما بعده من مستنداتٍ
-- يُعلَّق على نفس السجلّ.
--
-- **ولا تُغيَّر حالتُه هنا ولا يُحكَم فيه**: `pending` هو ما يصفه، والحكمُ مسارٌ
-- آخر (MELK-0043).

create or replace function verification.open_identity_verification(
  p_document_hash text
)
returns uuid
language plpgsql volatile security definer
set search_path = verification, public, pg_temp as $$
declare
  v_user uuid := app_current_user();
  v_id   uuid;
begin
  if v_user is null then
    raise exception 'لا هوية مضبوطة على الاتصال';
  end if;
  if coalesce(p_document_hash, '') = '' then
    raise exception 'بصمةُ المستند لازمةٌ لفتح سجل تحقق';
  end if;

  select id into v_id
  from verification.verification
  where user_id = v_user and level = 'identity' and status = 'pending'
  limit 1;

  if v_id is null then
    insert into verification.verification (user_id, level, status, document_hash)
    values (v_user, 'identity', 'pending', p_document_hash)
    returning id into v_id;
  end if;
  return v_id;
end $$;

comment on function verification.open_identity_verification(text) is
  'يفتح سجلَّ تحقّقٍ معلَّقاً لهوية الاتصال أو يُرجع القائم. '
  'ويحمل بصمةَ أولِ مستندٍ لأن document_hash غيرُ فارغٍ إلزاماً.';

revoke execute on function verification.open_identity_verification(text) from public;
grant execute on function verification.open_identity_verification(text)
  to akar_verification;

commit;
