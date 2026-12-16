-- 0002_verification_tables.sql — أقوى حدِّ ثقةٍ في النظام إلى مخططه
--
-- تذكرة 04 (`.scratch/07-schema-per-service/issues/04-migrate-verification-schema.md`) ·
-- `ARCHITECTURE.md` §4 · MELK-0002 · MELK-0022.
--
-- **دفعةٌ مستقلة بقصد**: «حصرُ المستندات في `verification` هو أقوى حدِّ ثقةٍ في
-- النظام ولا يُجمَّع معه شيء» (`SPEC-REVIEW.md`). وخلطُها مع خدماتٍ أخرى يعني أن
-- فشلَ الدفعة يترك المستنداتِ في حالٍ وسط.
--
-- **وهي تنقل ولا تعيد تصميمَ شيء**: الموافقةُ بالنسخة والسحبُ بالإضافة، وقراءةُ
-- المستند على خطوتين والأثرُ يسبق التسليم، والتشفيرُ بمغلّفٍ ومفتاحٌ لكل مستند —
-- كلُّها كما هي في `0005`، ولا يُمسّ سطرٌ منها.

begin;

-- ═════════════ ١ · الجداول ═════════════
-- بالترتيب: المرجوعُ إليه قبل المُشير، وإن كان `set schema` لا يبالي.
-- والحارسُ يجعلها قابلةً لإعادة التطبيق (42P07 على جدولٍ منقولٍ أصلاً).
do $$
declare
  t text;
begin
  foreach t in array array['retention_policy', 'consent', 'consent_withdrawal',
                           'verification', 'verification_document',
                           'document_read_grant'] loop
    if exists (select 1 from pg_class c join pg_namespace n on n.oid = c.relnamespace
               where n.nspname = 'public' and c.relname = t and c.relkind = 'r') then
      execute format('alter table public.%I set schema verification', t);
    end if;
  end loop;
end $$;

-- ═════════════ ٢ · الدوالُّ الست ═════════════
-- `alter function ... set schema` ينقل الدالّةَ بصلاحياتها كما هي، فلا يُعاد منحُ
-- `execute` بيدٍ — ومنحٌ منسيٌّ هنا يعني حدّاً مغلقاً في وجه الخدمة نفسها.
do $$
declare
  f record;
begin
  for f in
    select p.oid::regprocedure as sig
    from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public'
      and p.proname in ('store_verification_document', 'read_verification_document',
                        'authorize_document_read', 'active_consent_id',
                        'current_retention_policy', 'withdraw_consent')
  loop
    execute format('alter function %s set schema verification', f.sig);
  end loop;
end $$;

-- ═════════════ ٣ · ومسارُها يذكر مخططَها ═════════════
-- **وهذا هو موضعُ العطب الحقيقيّ في هذه التذكرة.** دوالُّ plpgsql تُحَلّ أسماؤها
-- **وقتَ التنفيذ** لا وقتَ الإنشاء، خلافاً لدوالّ SQL التي تُربط بالـOID. فدالّةٌ
-- مسارُها `public, pg_temp` وجسمُها `select ... from verification_document` تبقى
-- بعد النقل سليمةً في نظر القاعدة، ثم تسقط عند **أولِ نداءٍ حقيقي** — أي في
-- الإنتاج لا في البوابة. ولهذا يُنادى عليها في الطقم، لا يُكتفى بوجودها.
--
-- **ولمَ المسارُ لا التأهيلُ في الجسم**: الجسمُ يمسّ ما هو خارجَ مخططه كذلك —
-- `event` (في `public` حتى تذكرة 05) و`app_current_user()` و`app_is_admin()`.
-- فتأهيلُ كل مرجعٍ يعني إعادةَ كتابة نحو 200 سطرٍ من plpgsql في هجرةٍ أخرى،
-- ونسخةٌ ثانيةٌ من منطقٍ حسّاسٍ تتباعد عن أصلها عند أول تعديل. والمسارُ سطرٌ
-- واحدٌ لكل دالّة، وأثرُه هو الأثرُ نفسُه.
--
-- **وهو آمنٌ لأن `verification` مخططٌ محروس**: `0006` يرصد `create` على مخططٍ
-- محروسٍ كخلل، و`0001` يسحبها من دور الخدمة — فلا دورَ يزرع فيه جدولاً يُقدَّم
-- على الأصل. وهذا ما لا يُقال عن `public`، ولهذا صار `verification` **قبله**.
do $$
declare
  f record;
begin
  for f in
    select p.oid::regprocedure as sig
    from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'verification'
      and p.proname in ('store_verification_document', 'read_verification_document',
                        'authorize_document_read', 'active_consent_id',
                        'current_retention_policy', 'withdraw_consent')
  loop
    execute format('alter function %s set search_path = verification, public, pg_temp',
                   f.sig);
  end loop;
end $$;

-- ═════════════ ٤ · صلاحياتُ دور الخدمة ═════════════
-- الصلاحياتُ الافتراضية في `0001` لا تلحق جدولاً **منقولاً**، فالمنحُ صريح.
-- ولا `delete` على شيء: حذفُ مستندٍ تنفّذه مهمةُ الاحتفاظ بدور المالك، لا
-- الخدمةُ — و`0005` يجعل الحذفَ أثراً مُسجَّلاً لا عمليةً مباشرة.
grant select, insert, update on verification.verification        to akar_verification;
grant select, insert, update on verification.consent             to akar_verification;
grant select, insert         on verification.consent_withdrawal  to akar_verification;
grant select                 on verification.retention_policy    to akar_verification;

-- **ولا سطرَ لـ`verification_document` و`document_read_grant`.** الجدولان موثَّقان
-- في `0005` بـ'ACCESS: functions only'، والفاحصُ يرصد أيَّ صلاحيةٍ مباشرةٍ عليهما
-- خللاً — وهو الذي أسقط أولَ صياغةٍ لهذه الهجرة، إذ منحتهما كالبقية.
--
-- وهذا هو الحدُّ بعينه: المستندُ لا يُقرأ بصلاحية جدولٍ أصلاً، بل بدالّةٍ تعمل
-- بصلاحية مالكها وتُودع الأثرَ **قبل** أن تُسلّم. فصلاحيةُ قراءةٍ مباشرةٌ لدور
-- الخدمة تجعل الأثرَ اختيارياً — وهو ما نُقل الجدولُ لمنعه.
-- `ARCHITECTURE.md` §4 · MELK-0002.

-- ═════════════ ٥ · ولا شيءَ للدور الموروث هنا، خلافاً لـ`identity` ═════════════
-- في `identity` أبقينا صلاحيتَه لأن مسارَه القائم يقرأ `app_user` فعلاً تحت سياسة
-- `user_self` — فالسحبُ هناك يكسر المسارَ لا يُحكِم الحدّ.
--
-- وهنا لا مسارَ قائم: لا نقطةَ في الطبقة الوسيطة تمسّ التحقّقَ أو الموافقة بعد،
-- و`0005` سحب ثلاثةً من الأربعة أصلاً. فالصلاحيةُ على `verification` و`consent`
-- هي ما بقي من زمن المونوليث، وهي بلا مستعملٍ اليوم. وصلاحيةٌ بلا مستعملٍ على
-- **أقوى حدِّ ثقةٍ في النظام** هي البابُ الذي يُنسى مفتوحاً.
--
-- ولا `usage` على المخطط كذلك: بغيره تصير الصلاحياتُ الباقيةُ — إن بقيت — عاطلةً
-- حتى يتعجّل أحدٌ بمنحٍ واحد. وهذا ما تقوله `catalog/0002` بنصّه.
revoke all on verification.verification       from akar_app;
revoke all on verification.consent            from akar_app;
revoke all on verification.consent_withdrawal from akar_app;
revoke all on verification.retention_policy   from akar_app;

-- ═════════════ ٥ · منحُ النداء، منقولاً من 0007 §4 ═════════════
-- كان في `0007` لـ`akar_app` ما دامت الدوالُّ في `public`، وذلك الموضعُ يقول:
-- «وحين تنقلها تذكرةُ ترحيل `verification` إلى مخططها، ينتقل المنحُ إلى
-- `akar_verification` في سلسلتها». فهو هنا.
--
-- **ولدور الخدمة وحده، خلافاً لجداول `identity`.** هناك أبقينا الدورَ الموروث
-- لأن `0006` يُعفيه من عبور **العلاقات**. وهنا لا إعفاء: الفرعُ (س) يقول نصّاً
-- «ولا إعفاءَ للموروث هنا: نقلُ دالةٍ إلى مخططها نقلٌ للحدّ نفسه، فبقاءُ
-- `execute` لـ`akar_app` عليها بعده هو الخللُ لا استثناؤه».
--
-- وهذا فرقٌ في المعنى لا في الصياغة: جدولٌ منقولٌ يبقى محمياً بـRLS وبصلاحيةٍ
-- مُقيَّدة، أما دالّةُ `security definer` فتعمل بصلاحية **مالكها** — فالصلاحيةُ
-- عليها هي الحدُّ الوحيد، لا RLS ولا صلاحيةُ جدول. فمنحُها للدور الموروث بعد
-- النقل يُبقي البابَ الذي نُقل ليُغلق.
--
-- والأثرُ على الطقم: `test_document_retention.py` كان ينادي هذه الدوالَّ بدور
-- التطبيق؛ صار ينادي بدور الخدمة، وبقي دورُ التطبيق مفحوصاً — ويُفحص الآن أنه
-- لا يملك النداءَ أيضاً، لا الجداولَ وحدها.
--
-- و`alter default privileges revoke execute ... from public` في `0007` §3 هو ما
-- يجعل هذا المنحَ ذا معنى: بغيره تُولد كلُّ دالّةٍ مفتوحةً لـPUBLIC.
do $$
declare
  f record;
begin
  for f in
    select p.oid::regprocedure as sig
    from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'verification'
      and p.proname in ('store_verification_document', 'read_verification_document',
                        'authorize_document_read', 'active_consent_id',
                        'current_retention_policy', 'withdraw_consent')
  loop
    execute format('grant execute on function %s to akar_verification', f.sig);
    -- والسحبُ في النداء نفسِه: `0005` §نهاية منح `execute` لـ`akar_app` حين كانت
    -- الدوالُّ في `public`، وهو يُطبَّق **قبل** هذه السلسلة. فالمنحُ يسافر مع
    -- الدالّة في `set schema` ويبقى بعد النقل — وهو ما يرصده الفرعُ (س) خللاً.
    -- وسحبُه هنا، لا تعديلُ `0005`: تلك هجرةٌ مُطبَّقةٌ على قواعدَ قائمة، وتعديلُ
    -- الماضي يجعل القاعدةَ المُطبَّقةَ تختلف عن ملفّها.
    execute format('revoke execute on function %s from akar_app', f.sig);
  end loop;
end $$;

commit;
