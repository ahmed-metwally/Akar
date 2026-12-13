-- 0001_schema.sql — مخطط خدمة `verification`
-- أولُ هجرةٍ في سلسلة الخدمة. السلسلة الواحدة ساقطة: لكل خدمة سلسلتها
-- (`PRODUCT-SPEC.md` §ت-2 · MELK-0014 · MELK-0022).
--
-- المخطط يملكه دورُ الهجرات لا دورُ الاتصال: مالكُ الجدول لا يخضع لـ RLS،
-- فدورُ الخدمة لا يملك شيئاً هنا (ADR-0005 قرار 3).

begin;

create schema if not exists verification;

-- لا أحدَ بالعموم: الصلاحية تُمنح لدورٍ مسمّى لا لـ PUBLIC
revoke all on schema verification from public;

-- ═════════════ دورُ اتصال الخدمة ═════════════
-- login فقط: لا superuser، لا bypassrls، لا createdb، لا createrole، ولا ملكيةَ جدول.
-- أيٌّ من الثلاثة الأُوَل يُبطل كل سياسةِ RLS **في صمت** — التطبيق يعمل والاختبارات
-- تنجح ولا يوجد حدُّ أمان (ADR-0005 قرار 3).
--
-- وكلمةُ المرور لا تُوضع هنا ولا في git: تُضبط من خارج المستودع في `db/apply.sh`
-- من `.env` محلياً، ومن مدير الأسرار في الإنتاج — بنمط `akar_app` نفسه.
do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'akar_verification') then
    create role akar_verification with login nosuperuser nobypassrls nocreatedb nocreaterole noinherit;
  else
    alter role akar_verification with login nosuperuser nobypassrls nocreatedb nocreaterole noinherit;
  end if;
end $$;

commit;
