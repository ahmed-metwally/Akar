-- 0003_quad_name_and_account_type.sql — الاسمُ الرباعيُّ أربعةُ أعمدة، ونوعُ الحساب
--
-- **ولماذا مفصولاً لا نصّاً واحداً.** الاعتمادُ يقوم على **«مطابقةِ اسم المستند
-- باسم البطاقة»** (MELK-0043)، و§3 منه ينصّ أنها **«تنجح بالمُطابِق الحتمي لا
-- بالنموذج»** — **والمُطابِقُ الحتميُّ يعمل على الأجزاء**. و§291 يسمّي «إصدارَ
-- المُطابِق الحتمي لأجزاء الاسم» **البندَ الذي يُنسى**.
--
-- وكانت العلّةُ الأولى مطابقةَ أقارب صاحب العدّاد (MELK-0005). **والعدّادُ أُزيل
-- في ٢٥ ديسمبر** (MELK-0043 · `verification/0006`)، **والمطابقةُ انتقلت ولم
-- تُلغَ** — فالحاجةُ إلى الأجزاء اشتدّت ولم تسقط: صارت على المسار الذي يُقرَّر
-- به القبولُ نفسُه، لا على أمارةٍ مساندة.
--
-- والأجزاءُ هي ما يعمل عليه المُطابِق: الأبُ هو 2-3-4، والأخُ يشارك 2-3-4،
-- والابنُ يحتوي 1-2-3. ونصٌّ حرٌّ واحدٌ يجعل ذلك تقطيعاً بالمسافات عند كل
-- مطابقة.
--
-- **وتقطيعُ نصٍّ مخزَّنٍ لاحقاً خسارةٌ لا تُستعاد**: «محمد عبد الرحمن علي حسن»
-- أربعةٌ أم خمسة؟ و«عبد» وحدَها ليست جزءاً. فالقِسمةُ تُطلب من صاحبها لحظةَ
-- التسجيل، أو لا تُعرف أبداً. ولذلك صنّفها `CTO-REVIEW` إلزاميةً في MVP.
--
-- ═══ ولماذا `legacy_display_name` بدل الحذف ═══
--
-- التذكرةُ تطلب «بلا فقد» و«ألّا يبقى `display_name` مصدراً ثانياً للحقيقة».
-- والاثنان لا يجتمعان بحذفه: النصُّ الأصليُّ ما كتبه صاحبه، وقد لا يُقسَم
-- أربعةً. فيُحفَظ كما هو تحت اسمٍ يقول إنه قديمٌ لا يُكتب، **ويصير
-- `display_name` عموداً مُشتقّاً** من الأجزاء — فلا يُكتب بيدٍ ولا يفترق عنها.
--
-- **ولا يُخترع جزءٌ ناقص.** صفٌّ قديمٌ لا يُقسَم أربعةً يُترك ناقصاً، وقيدُ
-- `not null` يفشل عليه **بصوتٍ يسمّي العدد**. واختراعُ اسم أبٍ لم يقله صاحبه
-- أسوأُ من هجرةٍ تتوقف: الأولُ يسري في مطابقةِ أقاربَ تقرّر من يملك عقاراً.

begin;

-- ═════════════ ١ · الأجزاء الأربعة ═════════════
alter table identity.app_user
  add column if not exists given_name       text,
  add column if not exists father_name      text,
  add column if not exists grandfather_name text,
  add column if not exists family_name      text;

-- ═════════════ ٢ · النصُّ الأصليُّ يُحفظ ولا يُحذف ═════════════
do $$
begin
  if exists (select 1 from information_schema.columns
             where table_schema = 'identity' and table_name = 'app_user'
               and column_name = 'display_name'
               and is_generated = 'NEVER') then
    alter table identity.app_user rename column display_name to legacy_display_name;
    alter table identity.app_user alter column legacy_display_name drop not null;
  end if;
end $$;

comment on column identity.app_user.legacy_display_name is
  'النصُّ الحرُّ كما كتبه صاحبه قبل 0003. يُحفظ ولا يُكتب ولا يُقرأ في مطابقة: '
  'قد لا يُقسَم أربعةً، والقسمةُ تُطلب من صاحبها لا تُخترع.';

-- ═════════════ ٣ · ملءُ ما يُقسَم أربعةً، ولا يُخترع الباقي ═════════════
update identity.app_user u
   set given_name       = s.p[1],
       father_name      = s.p[2],
       grandfather_name = s.p[3],
       family_name      = s.p[4]
  from (select id, regexp_split_to_array(btrim(legacy_display_name), '\s+') as p
          from identity.app_user
         where legacy_display_name is not null) s
 where u.id = s.id
   and u.given_name is null
   and array_length(s.p, 1) = 4;

do $$
declare n integer;
begin
  select count(*) into n from identity.app_user where given_name is null;
  if n > 0 then
    raise exception using
      errcode = 'P0001',
      message = format('0003: %s صفّاً في identity.app_user لا يُقسَم اسمُه أربعةً', n),
      detail  = 'النصُّ محفوظٌ في legacy_display_name ولم يُحذف.',
      hint    = 'القسمةُ تُطلب من صاحبها ولا تُخترع — اقسِمها بيدٍ، أو ابدأ بقاعدةٍ نظيفة (./dev.sh apply).';
  end if;
end $$;

alter table identity.app_user
  alter column given_name       set not null,
  alter column father_name      set not null,
  alter column grandfather_name set not null,
  alter column family_name      set not null;

-- **والفراغُ ليس اسماً**: `not null` يقبل `'   '`، والمطابقةُ على الأجزاء
-- تُطابقه بما ليس اسماً.
alter table identity.app_user
  add constraint app_user_name_parts_not_blank check (
    btrim(given_name) <> '' and btrim(father_name) <> ''
    and btrim(grandfather_name) <> '' and btrim(family_name) <> ''
  );

-- ═════════════ ٤ · نوعُ الحساب ═════════════
--
-- **نوعٌ مُعدٌّ لا نصٌّ حرّ**: `SYSTEM.md` §1 يوجب «مالك / مطوّر» (MELK-0012)،
-- وقيمةٌ خارجَهما تُرفض في القاعدة لا في مسارٍ قد يُنسى.
--
-- و`owner` هو الافتراض: التسجيلُ الافتراضيُّ لمالكٍ يعرض عقاره، والمطوّرُ مسارٌ
-- له كيانُه واشتراكُه (#70). والباحثُ **ليس نوعاً ثالثاً** — MELK-0012 يجعل
-- الدورَ مشتقّاً من الفعل، فمن يبحث لا يحتاج حساباً من نوعٍ خاص.
do $$
begin
  if not exists (select 1 from pg_type t join pg_namespace n on n.oid = t.typnamespace
                 where n.nspname = 'identity' and t.typname = 'account_type') then
    create type identity.account_type as enum ('owner', 'developer');
  end if;
end $$;

alter table identity.app_user
  add column if not exists account_type identity.account_type not null default 'owner';

comment on column identity.app_user.account_type is
  'مالك أو مطوّر (MELK-0012). والباحثُ ليس نوعاً ثالثاً: الدورُ مشتقٌّ من الفعل.';

-- ═════════════ ٥ · والاسمُ المعروض مُشتقٌّ لا مصدرٌ ثانٍ ═════════════
alter table identity.app_user
  add column if not exists display_name text
  generated always as (
    given_name || ' ' || father_name || ' ' || grandfather_name || ' ' || family_name
  ) stored;

comment on column identity.app_user.display_name is
  'مُشتقٌّ من الأجزاء الأربعة ولا يُكتب. كان عموداً يُكتب بيدٍ حتى 0003، '
  'فكان اسمان لشخصٍ واحد يفترقان عند أول تعديل.';

-- ═════════════ ٦ · ولا درجةَ اكتمالٍ على الاسم (MELK-0016 §4) ═════════════
--
-- لا عمودَ هنا بقصد. اكتمالُ الاسم شرطُ قبولٍ لا مقياسُ جودة، ودرجةٌ عليه
-- تصير ترتيباً، والترتيبُ بالثقة هو ما يمنعه MELK-0019.

commit;
