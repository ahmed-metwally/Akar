-- 0004_reviewer.sql — بياناتُ دخولِ المراجِع، مربوطةً بهويته في المنصة
--
-- قراءةُ مستندِ ملكيةٍ وصفُّ المراجعة يصيران **بصلاحية المراجِع وحدَه**
-- (تذكرة 07/14 · MELK-0025). وحتى هذه الهجرة كانت نقاطُ المراجعة كلُّها
-- `AllowAny`، والهويةُ تُقرأ من ترويسة `X-App-User` — **أي يدّعيها من شاء**.
-- وعلى تلك الهوية يقوم سجلُّ الوصول إلى المستندات وسياساتُ RLS، فادّعاؤها
-- يُفسد الاثنين معاً بلا خطأٍ ظاهر.
--
-- ═══ هذا الجدولُ بياناتُ دخولٍ، وليس هويةً ═══
--
-- **هويةُ المراجِع موجودةٌ سلفاً**: `identity.app_user.is_reviewer`، أنشأها
-- `db/migrations/0009_named_reviewer.sql`، وعليها تقوم `app_is_reviewer()`،
-- وعليها تقوم كلُّ سياسات RLS في هذا المخطط ودالّةُ `verification.decide`
-- نفسُها. وفيها قيدٌ فريدٌ جزئيٌّ يمنع أن يُوسَم أكثرُ من واحد (MELK-0002).
--
-- وأولُ صياغةٍ لهذا الجدول جعلته هويةً ثانيةً باسمِ دخولٍ مفتاحاً. وكان أثرُها
-- أن `app_current_user()` تُضبط على اسمٍ لا على `uuid`، فـ`app_is_reviewer()`
-- تُطابق لا شيء: **الطابورُ يرجع فارغاً وكلُّ قرارٍ يُرفض** — وهو بعينه
-- العطبُ الصامتُ الذي حذّر منه تعليقُ `0009`. ومعها يُلتفُّ على قيد الواحد:
-- جدولٌ ثانٍ يقبل عشرة.
--
-- فصار المفتاحُ هو `app_user_id` نفسَه، والجدولُ لا يحمل إلا ما لا موضعَ له في
-- `identity`: هاشَ كلمة السرِّ وسرَّ التطبيق. **ووسمُ المراجِع يبقى حيث هو**،
-- وهذا الجدولُ يُعلِّق عليه بياناتِ دخولٍ لا أكثر.
--
-- ═══ والسرُّ مخزَّنٌ هنا، وهذا يُقال لا يُسكت عنه ═══
--
-- `totp_secret` سرٌّ مشترك: من قرأ الجدولَ ولّد الرموز. والحارسُ أنّ الدورَ
-- `akar_verification` وحدَه يصل إلى هذا المخطط، وأن الوصولَ إليه مُسجَّل.
-- **وحين يُحسم قرارُ المخزن السرّي (08/06) يُنقل السرُّ إليه** ويبقى هنا
-- مرجعُه. وهذا دَينٌ مكتوبٌ لا مُغفَل.

begin;

create table if not exists verification.reviewer (
  -- **المفتاحُ هويةُ المنصة نفسُها**، لا مُعرِّفٌ خاصٌّ بهذا الجدول: صفٌّ هنا
  -- بلا نظيرٍ هناك مراجِعٌ لا تراه RLS، وهويتان لواحدٍ تنقسم بينهما سجلاتُ
  -- الوصول. والحذفُ يتتابع: إن زال المستخدم زالت بياناتُ دخوله.
  app_user_id    uuid        primary key references identity.app_user(id) on delete cascade,
  -- اسمُ الدخول صغيرُ الحروف دائماً: اسمان يختلفان بحرفٍ كبير يصيران
  -- حسابين، وسجلُّ الوصول ينقسم بينهما بلا أن ينتبه أحد. وهو للدخول فقط؛
  -- الهويةُ في RLS هي `app_user_id`.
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

-- ═════════════ RLS، و«بالدوالّ فقط» ═════════════
--
-- الفاحصُ (`0006` بند ج) يُسقط أيَّ جدولٍ في مخططٍ محروسٍ بلا RLS مُفعَّل،
-- وبنداه (د) و(و) يُعفيان ما وُثِّق `ACCESS: functions only`. وهذا الجدولُ منه
-- بقصد: **فيه هاشُ كلمة السرِّ وسرُّ التطبيق**، ومن قرأ السرَّ ولّد الرموز.
-- فلا صلاحيةَ مباشرةً لدور الخدمة عليه أصلاً، والوصولُ عبر دالّتين `security
-- definer` لا غير — بنفس نمط مستندات `0002`.
alter table verification.reviewer enable row level security;

comment on table verification.reviewer is
  'بياناتُ دخولِ المراجِع (هاشُ كلمة السرّ وسرُّ التطبيق). '
  'هويتُه نفسُها في identity.app_user.is_reviewer، وعليها تقوم app_is_reviewer(). '
  'ACCESS: functions only';
comment on column verification.reviewer.app_user_id is
  'هويةُ المراجِع في المنصة. هي ما يُضبط على الاتصال، وما تُطابقه سياساتُ RLS.';
comment on column verification.reviewer.username is
  'اسمُ الدخول وحده. لا يُستعمل هويةً في القاعدة.';
comment on column verification.reviewer.totp_secret is
  'سرُّ TOTP المشترك. يُنقل إلى المخزن السرّي حين يُحسم القرار 08/06.';

-- ولا شيءَ لدور الخدمة على الجدول نفسِه. و`revoke` صريحٌ لأن منحاً سابقاً قد
-- يكون وقع على المخطط كلِّه.
revoke all on verification.reviewer from akar_verification, akar_app, public;

-- ═════════════ البابُ الوحيد ═════════════
--
-- **والوسمُ يُفحص هنا لا في الطبقة الوسطى.** صفُّ دخولٍ لمستخدمٍ نُزع عنه
-- `is_reviewer` يجب ألّا يُسلِّم سرّاً: ولو تُرك الفحصُ للتطبيق لبقي الباب
-- مفتوحاً بعد نزع الوسم حتى يُحذف الصفّ — ونزعُ الوسم هو الفعلُ المقصود.
create or replace function verification.reviewer_credentials(p_username text)
returns table (app_user_id uuid, username text, password_hash text, totp_secret text)
language sql stable security definer set search_path = verification, identity, public, pg_temp as $$
  select r.app_user_id, r.username, r.password_hash, r.totp_secret
  from verification.reviewer r
  join identity.app_user u on u.id = r.app_user_id
  where r.username = lower(p_username) and r.is_active and u.is_reviewer
$$;

comment on function verification.reviewer_credentials(text) is
  'بياناتُ الدخول لاسمٍ واحد، ولا تُسلَّم إلا لمن بقي وسمُ is_reviewer عليه.';

create or replace function verification.reviewer_touch(p_app_user_id uuid)
returns void
language sql volatile security definer set search_path = verification, pg_temp as $$
  update verification.reviewer set last_login_at = now() where app_user_id = p_app_user_id
$$;

-- وإنشاءُ بيانات الدخول: من الصَّدَفة على الخادم لا عن بُعد (`create_reviewer`).
-- ويُشترط الوسمُ هنا أيضاً، فلا تُعلَّق بياناتُ دخولٍ على غير مراجِع.
create or replace function verification.reviewer_upsert(
  p_app_user_id uuid, p_username text, p_password_hash text, p_totp_secret text)
returns void
language plpgsql volatile security definer set search_path = verification, identity, public, pg_temp as $$
begin
  if not exists (select 1 from identity.app_user
                 where id = p_app_user_id and is_reviewer) then
    raise exception 'المستخدمُ % ليس المراجِعَ المسمّى (identity.app_user.is_reviewer)', p_app_user_id;
  end if;
  insert into verification.reviewer (app_user_id, username, password_hash, totp_secret)
  values (p_app_user_id, lower(p_username), p_password_hash, p_totp_secret)
  on conflict (app_user_id) do update
    set username = excluded.username,
        password_hash = excluded.password_hash,
        totp_secret = excluded.totp_secret,
        is_active = true;
end;
$$;

-- وهويةُ المراجِع المسمّى تُقرأ من هنا لا بعبور الحدّ: `akar_verification` لا
-- يقرأ `identity.app_user`، والدالّةُ تُعيد المُعرِّفَ وحدَه (MELK-0014).
-- وقيدُ `0009` الفريدُ الجزئيُّ يضمن ألّا تُعيد أكثرَ من صفّ.
create or replace function verification.named_reviewer_id()
returns uuid
language sql stable security definer set search_path = identity, public, pg_temp as $$
  select id from identity.app_user where is_reviewer
$$;

comment on function verification.named_reviewer_id() is
  'هويةُ المراجِع الواحد المسمّى (MELK-0002)، أو لا شيء إن لم يُوسَم أحد.';

revoke execute on function verification.named_reviewer_id() from public;
grant execute on function verification.named_reviewer_id() to akar_verification;

revoke execute on function verification.reviewer_credentials(text) from public;
revoke execute on function verification.reviewer_touch(uuid) from public;
revoke execute on function verification.reviewer_upsert(uuid, text, text, text) from public;
grant execute on function verification.reviewer_credentials(text) to akar_verification;
grant execute on function verification.reviewer_touch(uuid) to akar_verification;
grant execute on function verification.reviewer_upsert(uuid, text, text, text) to akar_verification;

commit;
