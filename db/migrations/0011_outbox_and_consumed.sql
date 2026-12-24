-- 0011_outbox_and_consumed.sql — Outbox في كل ناشر، وسجلُّ إبطالٍ في كل مستهلك
--
-- **Outbox واجبٌ مهما كان الناقل** (MELK-0043 · §8): الناشرُ يكتب الحدثَ في
-- **نفس معاملة** الفعل الذي ولّده، فإمّا وقع الفعلُ وكُتب الحدثُ وإمّا لم يقع
-- واحدٌ منهما. ولا ينتظر إقراراً من خارج قاعدته — **فتعطُّلُ النقل لا يمسّ
-- النشر**، وهو ما تنصّ عليه §8.
--
-- **وهو ليس الأرشيف** (§6 · §ت-17): هذا غرضُه **التسليم**، وسجلاتُه تُحذف بعد
-- نجاح النشر **وذلك سلوكُه المشروع**. والأرشيفُ غرضُه الاحتفاظُ الدائم في
-- **مخزنٍ مستقل**، وهو قرارُ #42 ولم يُبنَ هنا. ومن يقرأ هذا الجدول تاريخاً
-- يقرأ ما صُمِّم ليُحذف.
--
-- ═══ ولماذا هنا لا في سلسلة كل خدمة ═══
--
-- حلقةٌ على المخططات التسعة كما فعل `0008_tunable_values` بجدول `setting`:
-- النمطُ واحدٌ في التسعة، وكتابتُه تسعَ مراتٍ تعني تسعَ نسخٍ تفترق. **وتُكتب
-- هنا أيضاً لأن سلاسلَ الخدمات تعمل عليها جلسةٌ أخرى**، وملفان بنفس الرقم
-- عطبٌ لا يظهر إلا وقت التطبيق (AGENTS.md).

begin;

do $$
declare
  s text;
  schemas text[] := array['identity','verification','catalog','listings','payments',
                          'messaging','discovery','moderation','analytics'];
begin
foreach s in array schemas loop

  -- ═════════════ Outbox ═════════════
  execute format($f$
    create table if not exists %I.outbox (
      event_id       uuid        primary key default gen_random_uuid(),
      contract       text        not null check (btrim(contract) <> ''),
      schema_version integer     not null check (schema_version >= 1),
      payload        jsonb       not null,
      occurred_at    timestamptz not null default now(),

      -- **وحالتُه ثلاثٌ لا اثنتان**: معلَّقٌ · مُسلَّمٌ · ومُؤجَّلٌ بعد فشل.
      -- والتمييزُ بين «لم يُحاوَل» و«فشل مرةً» هو ما يجعل الفشلَ الجزئيَّ
      -- مرئيّاً بدل أن يُقرأ تأخُّراً (§ت-5).
      attempts       integer     not null default 0,
      last_error     text,
      delivered_at   timestamptz,

      -- **ولا تُشطب قبل تأكيد الأرشفة** (§8). والأرشيفُ لم يُبنَ (#42)، فهذا
      -- العمودُ موضعُه: يبقى `null` ويمنع الشطب حتى يوجد مَن يملؤه.
      archived_at    timestamptz,

      constraint outbox_delivered_has_attempt
        check (delivered_at is null or attempts > 0)
    )$f$, s);

  -- فهرسُ الالتقاط: المعلَّقُ أولاً وبترتيب الوقوع.
  execute format(
    'create index if not exists %I_outbox_pending_idx on %I.outbox (occurred_at)'
    ' where delivered_at is null', s, s);

  -- **append-only على الحِمل**: الحدثُ واقعةٌ وقعت، وتعديلُ حِملها بعد كتابتها
  -- يجعل الأرشيفَ يحفظ ما لم يقع. والحالةُ وحدَها تتغيّر.
  execute format($f$
    create or replace function %I.outbox_payload_immutable() returns trigger
    language plpgsql as $t$
    begin
      if new.payload is distinct from old.payload
         or new.contract is distinct from old.contract
         or new.schema_version is distinct from old.schema_version
         or new.occurred_at is distinct from old.occurred_at then
        raise exception 'حِملُ الحدث لا يُعدَّل بعد كتابته (%%)', old.event_id
          using errcode = 'P0001';
      end if;
      return new;
    end $t$ $f$, s);

  execute format('drop trigger if exists outbox_payload_immutable on %I.outbox', s);
  execute format(
    'create trigger outbox_payload_immutable before update on %I.outbox'
    ' for each row execute function %I.outbox_payload_immutable()', s, s);

  -- ═════════════ سجلُّ الإبطال ═════════════
  --
  -- **المفتاحُ `event_id` لا وقتُ الوصول** (§244): الناقلُ يعيد التسليم،
  -- و`PriceEvent` **append-only** لا تتحمّل تكراراً. ووقتُ الوصول يختلف بين
  -- تسليمين لنفس الحدث، فمفتاحٌ عليه لا يُبطل شيئاً.
  execute format($f$
    create table if not exists %I.consumed_event (
      event_id    uuid        primary key,
      contract    text        not null,
      consumed_at timestamptz not null default now()
    )$f$, s);

  execute format('alter table %I.outbox enable row level security', s);
  execute format('alter table %I.outbox force row level security', s);
  execute format('alter table %I.consumed_event enable row level security', s);
  execute format('alter table %I.consumed_event force row level security', s);

  -- الطابورُ ملكُ خدمته: دورُها وحدَه يقرأ ويكتب.
  execute format('drop policy if exists outbox_own on %I.outbox', s);
  execute format('create policy outbox_own on %I.outbox using (true) with check (true)', s);
  execute format('drop policy if exists consumed_own on %I.consumed_event', s);
  execute format('create policy consumed_own on %I.consumed_event using (true) with check (true)', s);

  execute format('grant select, insert, update on %I.outbox to %I', s, 'akar_' || s);
  -- **ولا `delete` لدور الخدمة** — والفاحصُ (0006) يرفضه، وهو محقّ. وسجلُّ
  -- الـoutbox يُشطب بحقٍّ بعد النشر (§6)، لكن **الشرطَ على الشطب هو الحكم**:
  -- «لا تصريفَ قبل تأكيد الأرشفة» (§8). ومنحٌ مفتوحٌ يجعل الشرطَ وعداً في
  -- الكود، فيسقط عند أول اختصار.
  --
  -- فالحذفُ عبر دالّةٍ واحدةٍ تملكه وتفرض الشرطَ — **ولا يُوسَّع الفاحصُ ليقبل
  -- منحاً مفتوحاً**: فحصٌ وُسِّع ليقبل حلّاً يُخفي بعده عطباً حقيقياً.
  execute format($f$
    create or replace function %I.outbox_purge(p_limit integer default 1000)
      returns integer
      language plpgsql
      security definer
      set search_path = %I, pg_catalog, pg_temp
    as $t$
    declare n integer;
    begin
      with doomed as (
        select event_id from %I.outbox
         where delivered_at is not null
           -- **هنا يُفرض شرطُ §8**، في الموضع الوحيد الذي يملك الحذف.
           -- والأرشيفُ لم يُبنَ (#42)، فـ`archived_at` تبقى `null` ولا يُشطب
           -- شيءٌ — وذلك صحيحٌ لا عطب: ما لم يُؤرشَف لا يُفقد.
           and archived_at is not null
         order by delivered_at
         limit p_limit
      )
      delete from %I.outbox o using doomed d where o.event_id = d.event_id;
      get diagnostics n = row_count;
      return n;
    end $t$ $f$, s, s, s, s);

  execute format('revoke all on function %I.outbox_purge(integer) from public', s);
  execute format('grant execute on function %I.outbox_purge(integer) to %I', s, 'akar_' || s);
  execute format('grant select, insert on %I.consumed_event to %I', s, 'akar_' || s);
  -- **ولا تعديلَ ولا حذفَ على سجل الإبطال**: إبطالٌ يُمحى يعيد العطبَ الذي
  -- وُجد ليمنعه.
  execute format('revoke update, delete on %I.consumed_event from %I', s, 'akar_' || s);

end loop;
end $$;

commit;
