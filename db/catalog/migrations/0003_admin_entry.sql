-- 0003_admin_entry.sql — أثرُ الإدخال الإداري على العقار
--
-- نظيرةُ `db/listings/migrations/0003_admin_entry.sql` (تذكرة 02). ومالكُ
-- المنتج يُنشئ عقارَ مالكٍ حقيقيٍّ بيده قبل أن تكتمل شاشاتُ المُعلِن.

begin;

alter table catalog.property
  add column if not exists entered_by uuid references identity.app_user(id),
  add column if not exists entered_at timestamptz;

comment on column catalog.property.entered_by is
  'مَن أنشأ هذا العقار إدارياً. و`null` تعني أن المالك أنشأه بنفسه.';

alter table catalog.property
  drop constraint if exists property_admin_trace_whole;
alter table catalog.property
  add constraint property_admin_trace_whole
  check ((entered_by is null) = (entered_at is null));

-- ═════════════ الأثرُ شرطُ الكتابة، لا عادةٌ حسنة ═════════════
-- `property_write` كانت تحصر الكتابة في المالك، فلا يستطيع مُدخِلٌ إداريٌّ
-- شيئاً. وتوسيعُها إلى `app_is_admin()` وحدَها يفتح كتابةً **بلا أثر**، ويصير
-- الوسمُ اتفاقاً بين من يكتب الكود — ينساه أولُ سكربتِ استيرادٍ متعجّل.
--
-- فالسماحُ مشروطٌ بأن يسِمَ المُدخِلُ نفسَه: `entered_by = app_current_user()`.
-- **فصفٌّ إداريٌّ بلا أثرٍ يرفضه RLS**، لا المراجعةُ البشرية للكود.
drop policy if exists property_write on catalog.property;
create policy property_write on catalog.property for all
  using (owner_id = app_current_user()
         or (app_is_admin() and entered_by = app_current_user()))
  with check (owner_id = app_current_user()
              or (app_is_admin() and entered_by = app_current_user()));

commit;
