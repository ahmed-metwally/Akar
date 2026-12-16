-- 0001_schema.sql — مخطط خدمة `listings`
-- أولُ هجرةٍ في سلسلة الخدمة. السلسلة الواحدة ساقطة: لكل خدمة سلسلتها
-- (`.scratch/00-product-spec/spec.md` §ت-2 · MELK-0014 · MELK-0022).
--
-- المخطط يملكه دورُ الهجرات لا دورُ الاتصال: مالكُ الجدول لا يخضع لـ RLS،
-- فدورُ الخدمة لا يملك شيئاً هنا (`.scratch/00-product-spec/spec.md` §الحدّ — «باتصالٍ بدورٍ غير مالك»).

begin;

create schema if not exists listings;

-- لا أحدَ بالعموم: الصلاحية تُمنح لدورٍ مسمّى لا لـ PUBLIC
revoke all on schema listings from public;

-- ═════════════ دورُ اتصال الخدمة ═════════════
-- login فقط: لا superuser، لا bypassrls، لا createdb، لا createrole، ولا ملكيةَ جدول.
-- أيٌّ من الثلاثة الأُوَل يُبطل كل سياسةِ RLS **في صمت** — التطبيق يعمل والاختبارات
-- تنجح ولا يوجد حدُّ أمان (`.scratch/00-product-spec/spec.md` §الحدّ — «باتصالٍ بدورٍ غير مالك»).
--
-- وكلمةُ المرور لا تُوضع هنا ولا في git: تُضبط من خارج المستودع في `db/apply.sh`
-- من `.env` محلياً، ومن مدير الأسرار في الإنتاج — بنمط `akar_app` نفسه.
do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'akar_listings') then
    create role akar_listings with login nosuperuser nobypassrls nocreatedb nocreaterole noinherit;
  else
    alter role akar_listings with login nosuperuser nobypassrls nocreatedb nocreaterole noinherit;
  end if;
end $$;

-- ═════════════ الصلاحيات: مخططُه وحده ═════════════
-- لا `grant` على أي مخططٍ آخر هنا ولا في أي سلسلةٍ أخرى: **الكتابة في مخطط الآخر
-- ممنوعةٌ بصلاحيات قاعدة البيانات لا بالاتفاق** (MELK-0022)، بنفس أسلوب منع
-- `update` على `event`. والقراءةُ عبر الحدّ تبقى على الإسقاط المحلي لا على
-- انضمامٍ مباشر — ولذلك لا `usage` عابرة أيضاً.
grant usage on schema listings to akar_listings;

-- لا `create`: الدور لا يُنشئ ولا يملك شيئاً في مخططه. السكيمةُ يملكها SQL
-- المكتوب بيد بدور الهجرات، وموديلات Django `managed = False` (`.scratch/00-product-spec/spec.md` §ت-2 — «SQL المكتوب بيد يملك مخطط كل خدمة»).
revoke create on schema listings from akar_listings;

-- قراءةٌ وكتابةٌ وتحديث. **لا `delete`**: «لا حذف من قاعدة البيانات» يُنفَّذ
-- بالصلاحيات لا بالاتفاق بين المطورين (`db/README.md` قاعدة 1).
grant select, insert, update on all tables    in schema listings to akar_listings;
grant usage, select          on all sequences in schema listings to akar_listings;

-- والجداول التي تُنشئها سلاسلُ هذه الخدمة لاحقاً تأخذ نفس الصلاحيات تلقائياً —
-- وبغير هذا يُنسى `grant` في هجرةٍ قادمة فيعمل الدور على جدولٍ بلا صلاحية،
-- أو يُمنح أكثرَ مما يلزم بيدٍ متعجّلة.
alter default privileges in schema listings
  grant select, insert, update on tables to akar_listings;
alter default privileges in schema listings
  grant usage, select on sequences to akar_listings;

-- ودوالُّ هذا المخطط القادمة: الخدمةُ تنديها، فلها `execute` عليها.
-- وسحبُ `execute` عن PUBLIC **لا يقع هنا**: الصلاحيةُ الافتراضية المربوطة بمخطط
-- تُدمَج في افتراض Postgres ولا تحلّ محلّه، فيبقى `=X` لـ PUBLIC قائماً. وموضعُ
-- السحب هو الصيغةُ العامة في `db/migrations/0007_function_privileges.sql`،
-- وهي وحدها التي تحلّ محلّ الافتراض.
alter default privileges in schema listings
  grant execute on functions to akar_listings;

commit;
