-- 0004_reviewer.sql — هويةُ المراجِع، في المخطط الذي يملك ما تفتحه
--
-- قراءةُ مستندِ ملكيةٍ وصفُّ المراجعة يصيران **بصلاحية المراجِع وحدَه**
-- (تذكرة 07/14 · MELK-0025). وحتى هذه الهجرة كانت نقاطُ المراجعة كلُّها
-- `AllowAny`، والهويةُ تُقرأ من ترويسة `X-App-User` — **أي يدّعيها من شاء**.
-- وعلى تلك الهوية يقوم سجلُّ الوصول إلى المستندات وسياساتُ RLS، فادّعاؤها
-- يُفسد الاثنين معاً بلا خطأٍ ظاهر.
--
-- ═══ ولمَ الجدولُ هنا لا في `identity` ═══
--
-- المراجِعُ ليس مستخدماً للمنصة: لا يتصفّح ولا ينشر ولا يُعلن. وهويتُه
-- تفتح **مستنداتِ ملكيةِ الناس**، وهي مملوكةٌ لهذا المخطط وحدَه (MELK-0002).
-- وجعلُها في `identity` يُنشئ منفذاً ثانياً إلى ما لا يُفتح إلا من واحد،
-- ويُلزم هذه الخدمةَ بقراءةٍ عبر الحدّ عند كل طلب (MELK-0014 · MELK-0022).
--
-- ═══ والسرُّ مخزَّنٌ هنا، وهذا يُقال لا يُسكت عنه ═══
--
-- `totp_secret` سرٌّ مشترك: من قرأ الجدولَ ولّد الرموز. والحارسُ أنّ الدورَ
-- `akar_verification` وحدَه يصل إلى هذا المخطط، وأن الوصولَ إليه مُسجَّل.
-- **وحين يُحسم قرارُ المخزن السرّي (08/06) يُنقل السرُّ إليه** ويبقى هنا
-- مرجعُه. وهذا دَينٌ مكتوبٌ لا مُغفَل.

begin;

create table if not exists verification.reviewer (
  id             uuid primary key default gen_random_uuid(),
  -- اسمُ الدخول صغيرُ الحروف دائماً: اسمان يختلفان بحرفٍ كبير يصيران
  -- حسابين، وسجلُّ الوصول ينقسم بينهما بلا أن ينتبه أحد.
  username       text        not null,
  password_hash  text        not null,
  totp_secret    text        not null,
  is_active      boolean     not null default true,
  created_at     timestamptz not null default now(),
  last_login_at  timestamptz,
  constraint reviewer_username_is_lower check (username = lower(username)),
  constraint reviewer_username_length   check (char_length(username) between 3 and 64),
  constraint reviewer_hash_shape        check (password_hash like 'scrypt$%')
);

create unique index if not exists reviewer_username_uq
  on verification.reviewer (username);

-- الصلاحياتُ صريحةٌ لهذا الجدول: منحُ `0001` وقع على الجداول الموجودة
-- وقتَها، ولا يمتدُّ إلى ما يُنشأ بعده.
grant select, insert, update on verification.reviewer to akar_verification;

comment on table  verification.reviewer is
  'المراجِعُ البشري. ليس مستخدمَ منصة: هويةٌ تفتح مستنداتِ الملكية وصفَّ المراجعة وحدها.';
comment on column verification.reviewer.totp_secret is
  'سرُّ TOTP المشترك. يُنقل إلى المخزن السرّي حين يُحسم القرار 08/06.';

commit;
