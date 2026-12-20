-- 0008_named_reviewer.sql — المراجِعُ الواحد المسمّى
--
-- **الصلاحيةُ اليوم `is_admin` وحدها، وهي أوسعُ مما يحتمله هذا الباب.**
-- MELK-0002 يحصر مستنداتِ التحقق — البطاقةَ والوجهَ وسندَ الملكية — في **شخصٍ
-- واحدٍ مسمّى**. و`is_admin` تمنحها لكل إداريّ، فيصير تعرُّضُ بطاقاتِ آلافِ
-- المصريين بعدد من في لوحة الإدارة لا بعدد من يُراجع.
--
-- فتُفصل الصلاحيتان: **الإدارةُ ليست المراجعة.** الإيقافُ والحظرُ وحلُّ البلاغ
-- تبقى لـ`app_is_admin()`، والمستنداتُ وطابورُ المراجعة وقرارُه تنتقل إلى
-- `app_is_reviewer()`. وخلطُهما هو بعينه ما يوسّع التعرُّض.
--
-- ═══ موضعُ هذا الملف في الترتيب ═══
-- **الرقمُ ليس الترتيب هنا.** `db/apply.sh` يُرتِّب بمصفوفاته لا بأسماء الملفات:
-- هذا الملف في `PLATFORM_SERIES` فيجري **قبل** سلاسل الخدمات، و`0007` في
-- `POST_SERVICE_SERIES` فيجري **بعدها**. والسببُ أن `app_is_reviewer()` تقوم
-- عليها سياساتُ `verification`، فلا بدّ أن توجد قبل أن تُنشأ تلك الجداول —
-- بينما `0007` يمنح `execute` لأدوار الخدمات، فلا بدّ أن تكون الأدوارُ قد
-- أُنشئت. فمن قرأ الرقمين ظنّ ترتيباً غير الواقع، وهذا التعليقُ يمنع ذلك الظنّ.

begin;

-- ═════════════ ١ · الوسم ═════════════
alter table app_user
  add column if not exists is_reviewer boolean not null default false;

comment on column app_user.is_reviewer is
  'المراجِعُ الواحد المسمّى (MELK-0002). منفصلٌ عن `is_admin` بقصد: '
  'الإدارةُ تُوقف وتحظر، والمراجِعُ وحده يرى المستندات.';

-- **واحدٌ على الأكثر، بقيدٍ لا بعادة.** «شخصٌ واحدٌ مسمّى» لا يُنفَّذ باتفاقٍ
-- بين من يكتبون الكود: أولُ سكربتِ تهيئةٍ متعجّل يَسِم اثنين، ولا شيءَ يقول.
-- والفهرسُ الجزئيُّ على ثابت يُنفّذه — بنفس نمط `retention_policy` في `0005`.
create unique index if not exists app_user_one_reviewer_idx
  on app_user ((true)) where is_reviewer;

-- ═════════════ ٢ · المُسنِد ═════════════
-- `security definer` لازمٌ كما في `app_is_admin()`: تعبيرُ السياسة يُنفَّذ
-- بصلاحية الدور المستعلِم، ودورُ الخدمة لا يقرأ `app_user` — فبغير هذا ترجع
-- الدالةُ كذباً دائماً، **بلا خطأ**، فيُحجب المراجِعُ عن طابوره وتبدو السياسةُ
-- نافذةً وهي ساقطة.
create or replace function app_is_reviewer() returns boolean
language sql stable security definer set search_path = public, pg_temp as $$
  select coalesce((select is_reviewer from app_user where id = app_current_user()), false)
$$;

comment on function app_is_reviewer() is
  'هل الهويةُ المضبوطة على هذا الاتصال هي المراجِعَ الواحد المسمّى (MELK-0002). '
  'تحلّ محلّ app_is_admin() في كل ما يخصّ المستندات وطابور المراجعة وقرارها.';

revoke execute on function app_is_reviewer() from public;
grant execute on function app_is_reviewer() to akar_app;

commit;
