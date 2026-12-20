-- 0008_tunable_values.sql — القيمُ القابلة للضبط: كلُّ خدمةٍ تملك ما تستهلكه
--
-- تذكرة #90 · MELK-0023 (يُغلق §ت-16 التي كانت مفتوحة) · MELK-0014.
--
-- **ولا جدولَ إعداداتٍ مشترك.** `platform_setting` كان جدولاً واحداً تقرأه كلُّ
-- الخدمات، و«جدولٌ تقرأه كلُّ الخدمات قاعدةٌ مشتركةٌ بتسميةٍ أخرى» — فيُلغي
-- MELK-0014 ويُبقي كلفتَه. **والقراءةُ عبر حدٍّ أسوأُ من المشاركة نفسها**: تبعيةٌ
-- متزامنةٌ في مسارٍ قد يكون حرجاً، لقيمةٍ لا تتغيّر إلا نادراً. فقيمةٌ يستهلكها
-- حدّان **تُنسخ** في كلٍّ منهما، والتعارضُ خطأُ تشغيلٍ يُكتشف بالمصالحة — أرخصُ
-- من تبعيةٍ دائمة.
--
-- **ولمَ هجرةٌ واحدةٌ في سلسلة المنصّة لا تسعٌ في سلاسل الخدمات.** الشكلُ واحدٌ لا
-- تسعة: نمطٌ يُكتب مرةً في تسعة مخططات لا يتباعد، وتسعةُ ملفاتٍ في تسع سلاسل
-- تتباعد عند أولِ تعديل — فيصير لكل خدمةٍ عقدُ قيمٍ مختلفٌ قليلاً، وهو أسوأُ من
-- واحدٍ مشترك لأنه لا يُرى. وهذا ما يفعله `0006` و`0007` أصلاً: النمطُ العابرُ
-- للمخططات يسكن المنصّة، والمحتوى يسكن الخدمة.
--
-- **وبعد `0007` بقصد**: §3 فيه يجعل كلَّ دالّةٍ تُولد مغلقةً لـPUBLIC، فدالّةُ
-- القراءة تُنشأ بعده لترث ذلك بدل أن تُولد مفتوحة.

begin;

do $$
declare
  s text;
begin
  foreach s in array array['identity', 'verification', 'catalog', 'listings',
                           'payments', 'messaging', 'discovery', 'moderation',
                           'analytics'] loop

    -- ═══ القيمة ═══
    -- `value` نصٌّ لا jsonb: القيمةُ الواحدة قيمةٌ واحدة، وjsonb يفتح بنيةً
    -- داخلَ حقلٍ لا عقدَ لها ولا فحص. ومن احتاج رقماً حوّله عند القراءة، ومن
    -- احتاج بنيةً فتلك جدولٌ لا قيمة.
    execute format($f$
      create table if not exists %I.setting (
        key        text        primary key,
        value      text        not null,
        updated_at timestamptz not null default now(),
        updated_by uuid        not null
      )$f$, s);

    execute format($f$
      comment on table %I.setting is
        'قيمُ هذه الخدمة القابلة للضبط. المفاتيحُ تُضاف بهجرة، والقيمُ تتغيّر بلا نشر إصدار (MELK-0023).'
      $f$, s);

    -- ═══ والأثرُ ═══
    -- جدولٌ مستقلٌّ لا عمودُ «آخر من عدّل»: العمودُ يحفظ الحالةَ الأخيرة، والسؤالُ
    -- عند أولِ خلافٍ تشغيليٍّ هو **متى تغيّرت ومن غيّرها ومِمّ** — وذلك تاريخٌ لا
    -- حالة.
    execute format($f$
      create table if not exists %I.setting_change (
        id         bigint      generated always as identity primary key,
        key        text        not null,
        old_value  text,
        new_value  text        not null,
        changed_by uuid        not null,
        changed_at timestamptz not null default now()
      )$f$, s);

    -- ═══ الحدُّ نافذٌ على الاثنين ═══
    -- قيمُ الخدمة ليست صفّاً يخصّ مستخدماً، فالسياسةُ تقول ذلك صراحةً: كلُّ صفٍّ
    -- مقروءٌ لمن يملك الصلاحية. وغيابُ الحدّ ليس بديلاً عن سياسةٍ تقول الحقيقة
    -- (MELK-0028).
    execute format('alter table %I.setting enable row level security', s);
    execute format('alter table %I.setting force row level security', s);
    execute format('alter table %I.setting_change enable row level security', s);
    execute format('alter table %I.setting_change force row level security', s);

    execute format('drop policy if exists setting_read on %I.setting', s);
    execute format('create policy setting_read on %I.setting for all using (true)', s);
    execute format('drop policy if exists setting_change_read on %I.setting_change', s);
    execute format('create policy setting_change_read on %I.setting_change for all using (true)', s);

    -- ═══ والصلاحية: القيمةُ تتغيّر، والمفتاحُ لا يُستحدث ═══
    -- **وهذا هو الفرقُ الذي تقوم عليه التذكرة.** «تعديلٌ بلا نشر إصدار» يخصّ
    -- **القيمة**: عتبةٌ تُعاير بعد الإطلاق بلا إصدار. أما **مفتاحٌ جديد** فيعني
    -- مُستهلِكاً جديداً في الكود، وذاك نشرٌ بالضرورة — فإضافتُه بهجرةٍ لا في
    -- التشغيل. ومفتاحٌ يُضاف في التشغيل بلا مُستهلِكٍ هو قيمةٌ لا يقرؤها أحد،
    -- تُقرأ يوماً ما على أنها عقد.
    execute format('grant select, update on %I.setting to %I', s, 'akar_' || s);
    execute format('grant select, insert on %I.setting_change to %I', s, 'akar_' || s);
    execute format('revoke insert, delete on %I.setting from %I', s, 'akar_' || s);
    execute format('revoke update, delete on %I.setting_change from %I', s, 'akar_' || s);

  end loop;
end $$;

-- ═════════════ الأثرُ يُكتب من نفسه، ولا يُنسى ═════════════
-- **ولمَ مشغّلٌ لا سطرٌ في الكود**: «أثرٌ على كل تعديل» بندٌ يُنفَّذ في مسارٍ واحدٍ
-- اليوم ويُنسى في الثاني — سكربتُ استيراد، أمرٌ إداري، إصلاحٌ يدويٌّ في نافذة
-- طوارئ. والمشغّلُ يجعله شرطَ الكتابة نفسِها: تعديلٌ بلا أثرٍ لا يمرّ.
--
-- ودالّةٌ واحدةٌ لتسعة مخططات: `TG_TABLE_SCHEMA` يقول أين هي، فالأثرُ يُكتب في
-- مخطط الجدول المعدَّل لا في مخططٍ مشترك.
--
-- **وفاعلٌ محجوزٌ واحدٌ للهجرات**: `00000000-0000-4000-8000-000000000000`. وهجرةٌ
-- تزرع مفتاحاً تضبطه صراحةً — فالأثرُ يقول «بهجرة» بدل أن يكون فارغاً، ولا
-- يُستثنى دورُ المالك من شرط الهوية. والاستثناءُ هو ما يُفتح لسببٍ معقولٍ ثم
-- يُستعمل في نافذة طوارئ.
create or replace function app_setting_trace() returns trigger
language plpgsql security definer set search_path = pg_catalog, pg_temp as $$
declare
  v_actor uuid := public.app_current_user();
begin
  -- **والهويةُ شرطٌ لا تحسين.** أثرٌ بلا فاعلٍ أثرٌ لا يُحاسَب به، ومسارٌ لا يمرّ
  -- بالطبقة الوسيطة يصل إلى هنا بهوية فارغة. فيفشل بصوتٍ لا بصفٍّ ناقص.
  if v_actor is null then
    raise exception
      'تعديلُ قيمةٍ قابلة للضبط بلا هوية مضبوطة — اضبط app.user_id داخل المعاملة'
      using errcode = 'P0001',
            hint = 'وهجرةٌ تزرع مفتاحاً تضبطه إلى 00000000-0000-4000-8000-000000000000 (= بهجرة)';
  end if;

  execute format(
    'insert into %I.setting_change (key, old_value, new_value, changed_by)'
    ' values ($1, $2, $3, $4)', TG_TABLE_SCHEMA)
    using new.key, (case when TG_OP = 'UPDATE' then old.value else null end),
          new.value, v_actor;

  new.updated_at := now();
  new.updated_by := v_actor;
  return new;
end $$;

-- والأثرُ مُضافٌ فقط: تاريخٌ يُحذف منه ليس تاريخاً.
create or replace function app_append_only() returns trigger
language plpgsql as $$
begin
  raise exception 'جدولُ أثرٍ مُضافٌ فقط: % غيرُ مسموح على %', TG_OP, TG_TABLE_NAME
    using errcode = 'P0001';
end $$;

do $$
declare
  s text;
begin
  foreach s in array array['identity', 'verification', 'catalog', 'listings',
                           'payments', 'messaging', 'discovery', 'moderation',
                           'analytics'] loop
    execute format('drop trigger if exists setting_trace on %I.setting', s);
    execute format(
      'create trigger setting_trace before insert or update on %I.setting'
      ' for each row execute function app_setting_trace()', s);

    execute format('drop trigger if exists setting_change_no_update on %I.setting_change', s);
    execute format(
      'create trigger setting_change_no_update before update on %I.setting_change'
      ' for each row execute function app_append_only()', s);
    execute format('drop trigger if exists setting_change_no_delete on %I.setting_change', s);
    execute format(
      'create trigger setting_change_no_delete before delete on %I.setting_change'
      ' for each row execute function app_append_only()', s);
  end loop;
end $$;

-- ═════════════ والقراءةُ تفشل بصوتٍ على مفتاحٍ غائب ═════════════
-- **ولا ثابتَ احتياطياً، لا هنا ولا في الكود.** الثابتُ الاحتياطي يعني **قيمتين
-- للحقّ الواحد**، وتُقرأ إحداهما حين تُنسى الأخرى — فيعمل النظامُ بقيمةٍ لم
-- يضبطها أحد، ويبدو أنه يعمل. و`null` ليس أفضل: يُمرَّر فيُقرأ صفراً أو فراغاً
-- في منطقٍ أبعد بكثير من موضع العطب.
--
-- ودالّةٌ لكل مخطط لا واحدةٌ تأخذ اسمَ المخطط وسيطاً: الوسيطُ يجعل **كلَّ** خدمةٍ
-- قادرةً على طلب قيمة أيِّ خدمة، فيصير الحدُّ صلاحيةً على دالّةٍ واحدةٍ لا على
-- مخطط — وهو عينُ ما يمنعه MELK-0023.
do $$
declare
  s text;
begin
  foreach s in array array['identity', 'verification', 'catalog', 'listings',
                           'payments', 'messaging', 'discovery', 'moderation',
                           'analytics'] loop
    execute format($f$
      create or replace function %I.setting(p_key text) returns text
      language plpgsql stable set search_path = pg_catalog, pg_temp as $fn$
      declare
        v text;
      begin
        select value into v from %I.setting where key = p_key;
        if v is null then
          raise exception 'لا قيمة مضبوطة للمفتاح %% في مخطط %I — ولا ثابتَ احتياطياً في الكود'
            , p_key using errcode = 'P0001';
        end if;
        return v;
      end $fn$ $f$, s, s, s);

    execute format('grant execute on function %I.setting(text) to %I', s, 'akar_' || s);
  end loop;
end $$;

commit;
