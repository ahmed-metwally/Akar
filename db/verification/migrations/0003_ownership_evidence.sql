-- 0003_ownership_evidence.sql — إثباتُ الملكية لزوج (مُعلِن، عقار)
--
-- المنصةُ كلُّها قائمةٌ على جملةٍ واحدة: **إعلانٌ بغير إثبات ملكيةٍ مقبولٍ لا
-- يُنشر** (MELK-0004). وهذه الجملةُ حتى الآن عمودٌ منطقيٌّ على الإعلان
-- (`listings.listing.ownership_proven`) **لا شيءَ في النظام يضبطه** — فالبوابةُ
-- بندٌ معلن لا حدٌّ نافذ، وهو بعينه العيبُ الذي سجّله MELK-0003: المنعُ المعلن
-- بلا إنفاذ يدفع السمسارَ لانتحال صفة المالك فتعود المشكلةُ بغطاء المنصة.
--
-- وهذا الملفُّ يُنشئ الطرفَ الذي يُقرِّر. والطرفُ الذي يَنشر في
-- `db/listings/migrations/0005_publish.sql`، **ولا ينظر أحدُهما في جداول
-- الآخر** (MELK-0014 · MELK-0022): القرارُ يُنقل إسقاطاً محلياً بنداءٍ بين
-- الخدمتين، لا بانضمامٍ عبر الحدّ.
--
-- ═══ الفرقُ بين تحقق الهوية وإثبات الملكية ═══
-- `verification` القديم في جيل نوفمبر كان يخلط الاثنين، وهو سببُ كون
-- `property_id` قابلاً للفراغ هناك — فتستحيل البوابةُ قيداً. وهنا **العمودان
-- كلاهما `not null`**: الإثباتُ لزوجٍ بعينه، فمستندُ عقارٍ لا يُعدّي عقاراً آخر
-- (MELK-0005). وهذا هو ما يحوّل «الإثبات مرتبطٌ بالزوج» من نيّةٍ إلى قيد.

begin;

-- ═════════════ ١ · المعاجم ═════════════
-- قوائمُ مغلقة لا نصٌّ حر: ما ليس في القائمة لا يُقدَّم، فلا يصير المعجمُ
-- اتفاقاً شفهياً بين المراجِع ومن كتب الشاشة.
do $$ begin
  create type verification.primary_doc_kind as enum (
    'registered_deed',      -- سندٌ مسجّل
    'validity_judgment',    -- حكمُ صحةٍ ونفاذ أو صحةِ توقيع
    'inheritance_deed',     -- إعلامُ وراثة
    'unregistered_contract',-- عقدٌ عرفي
    'property_poa'          -- توكيلٌ رسميٌّ **خاصٌّ بالعقار**
  );
exception when duplicate_object then null; end $$;

comment on type verification.primary_doc_kind is
  'المستندُ الأساسي (MELK-0005). **ولا قيمةَ للتوكيل العام**: يسمّي شخصاً بلا '
  'عقار، فقبولُه بوابةٌ مفتوحة — وغيابُه من المعجم هو منعُه.';

do $$ begin
  create type verification.meter_kind as enum ('electricity', 'gas', 'water');
exception when duplicate_object then null; end $$;

comment on type verification.meter_kind is
  'ملكيةُ عدّادٍ واحد تكفي — أيٌّ من الثلاثة (MELK-0005).';

do $$ begin
  create type verification.meter_relation as enum (
    'self', 'father', 'mother', 'brother', 'son', 'principal'
  );
exception when duplicate_object then null; end $$;

comment on type verification.meter_relation is
  'صلةُ حامل العداد بالمُعلِن. **وعدمُ نقل العداد في مصر هو القاعدة لا '
  'الاستثناء** (MELK-0005): اشتراطُ الاسم وحدَه يُسقط كتلةً كبيرة من الملّاك '
  'الصادقين، فتُقبل صلةُ الأب والأم والأخ والابن والموكِّل.';

-- **ولا قيمة `failed`.** وغيابُها هو القرار: لا رفضَ آليَّ في هذا المسار
-- بالمرة (MELK-0005). المطابقةُ تُمرِّق الواضحَ وتحوّل ما عداه إلى بشر،
-- لأن الرفضَ الآليّ يرفض صادقين كثيرين لأجل واحد.
do $$ begin
  create type verification.name_match_result as enum ('matched', 'unresolved');
exception when duplicate_object then null; end $$;

comment on type verification.name_match_result is
  'نتيجةُ المطابقة الآلية للأسماء. **ولا قيمةَ `failed` بقصد** (MELK-0005): '
  'لا رفضَ آليَّ في هذا المسار، والمجهولُ يُحال إلى المراجِع لا يُرفض.';

do $$ begin
  create type verification.evidence_status as enum (
    'pending', 'escalated', 'approved', 'rejected'
  );
exception when duplicate_object then null; end $$;

-- ═════════════ ٢ · الجدول ═════════════
create table if not exists verification.ownership_evidence (
  id                 uuid primary key default gen_random_uuid(),

  -- **الزوجُ هو الهوية.** كلاهما `not null`، فلا إثباتَ «عامٌّ لكل عقاراتي».
  lister_id          uuid not null references identity.app_user(id),
  property_id        uuid not null,

  primary_doc_kind   verification.primary_doc_kind not null,

  -- العدّادُ أو إعفاؤه. والأرضُ وما لا عدّادَ مستقلَّ له يُعفى **بسببٍ
  -- مكتوب** لا بترك الحقول فارغة: الفراغُ يُقرأ نسياناً، والسببُ يُقرأ قراراً.
  meter_kind         verification.meter_kind,
  meter_holder_name  text,
  meter_relation     verification.meter_relation,
  meter_exempt       boolean not null default false,
  meter_exempt_reason text,

  name_match_result  verification.name_match_result,
  name_match_basis   text,

  status             verification.evidence_status not null default 'pending',

  reviewed_by        uuid references identity.app_user(id),
  reviewed_at        timestamptz,
  reviewer_rule_note text,
  rejection_note     text,

  -- الإسقاطُ إلى `listings` خطوةٌ ثانيةٌ عبر الحدّ، وقد تسقط. وهذا العمودُ هو
  -- ما يجعل سقوطَها قابلاً للاستدراك بدل أن يبقى القرارُ محبوساً هنا.
  projected_at       timestamptz,

  submitted_at       timestamptz not null default now()
);

-- **زوجٌ واحدٌ قائمٌ في كل لحظة.** تقديمان متزامنان لنفس (المُعلِن، العقار)
-- يُدخلان الصفَّ مرتين فيُراجَع الشيءُ نفسه مرتين — وأضيقُ عنقٍ في المنتج شخصٌ
-- واحد (MELK-0002). والمرفوضُ **خارج** الفهرس بقصد: الرفضُ ليس نهائياً على
-- العقار، فيُقدَّم من جديدٍ بورقٍ أفضل (قصة 84).
create unique index if not exists ownership_evidence_one_open_idx
  on verification.ownership_evidence (lister_id, property_id)
  where status in ('pending', 'escalated', 'approved');

-- الطابورُ بأقدم تقديم: فهرسٌ عليه لأنه الاستعلامُ الوحيد الذي يفتحه المراجِعُ
-- في كل جلسة.
create index if not exists ownership_evidence_queue_idx
  on verification.ownership_evidence (status, submitted_at);

-- وما لم يُسقَط بعد: حلقةُ الاستدراك تمرّ عليه وحده.
create index if not exists ownership_evidence_unprojected_idx
  on verification.ownership_evidence (reviewed_at)
  where status = 'approved' and projected_at is null;

-- ═════════════ ٣ · القيود: ما لا يصحّ أن يوجد ═════════════

-- **القاعدةُ المكتوبة إلزاميةٌ على كل قرار** (MELK-0005 · قصة 78). وهي ما
-- يحوّل حملَ المراجِع الواحد من رأسِ شخصٍ إلى أصلٍ مكتوب: بعد خمسين إعلاناً
-- تُستخرج منها مصفوفةُ الأدلة. وبغير القيد تُترك فارغةً في أول يومٍ مزدحم.
alter table verification.ownership_evidence
  drop constraint if exists evidence_decision_states_rule;
alter table verification.ownership_evidence
  add constraint evidence_decision_states_rule
  check (
    status in ('pending', 'escalated')
    or (reviewer_rule_note is not null and length(btrim(reviewer_rule_note)) > 0)
  );

-- والأثرُ كاملٌ أو غائب: مراجِعٌ بلا وقتٍ أو وقتٌ بلا مراجِع أثرٌ نصفُه مفقود.
alter table verification.ownership_evidence
  drop constraint if exists evidence_review_trace_whole;
alter table verification.ownership_evidence
  add constraint evidence_review_trace_whole
  check ((reviewed_by is null) = (reviewed_at is null));

-- والقرارُ لا يوجد بلا أثر.
alter table verification.ownership_evidence
  drop constraint if exists evidence_decided_has_trace;
alter table verification.ownership_evidence
  add constraint evidence_decided_has_trace
  check (status in ('pending', 'escalated') or reviewed_by is not null);

-- والرفضُ بسببٍ قابلٍ للتصرف لا بكلمة «مرفوض» (قصة 80): المُعلِنُ الذي لا
-- يعرف ما ينقصه ينصرف خصماً، والذي يعرفه يعود بالورق الصحيح.
alter table verification.ownership_evidence
  drop constraint if exists evidence_rejection_has_note;
alter table verification.ownership_evidence
  add constraint evidence_rejection_has_note
  check (status <> 'rejected'
         or (rejection_note is not null and length(btrim(rejection_note)) > 0));

-- والعدّادُ: إمّا بياناتُه وإمّا إعفاءٌ بسبب. ولا ثالثَ لهما.
alter table verification.ownership_evidence
  drop constraint if exists evidence_meter_present_or_exempt;
alter table verification.ownership_evidence
  add constraint evidence_meter_present_or_exempt
  check (
    (meter_exempt
       and meter_exempt_reason is not null
       and length(btrim(meter_exempt_reason)) > 0
       and meter_kind is null and meter_holder_name is null and meter_relation is null)
    or (not meter_exempt
       and meter_kind is not null
       and meter_holder_name is not null and length(btrim(meter_holder_name)) > 0
       and meter_relation is not null)
  );

-- والإسقاطُ لا يقع إلا على مقبول.
alter table verification.ownership_evidence
  drop constraint if exists evidence_projection_only_approved;
alter table verification.ownership_evidence
  add constraint evidence_projection_only_approved
  check (projected_at is null or status = 'approved');

-- ═════════════ ٤ · سجلُّ ما جرى ═════════════
-- مُضافٌ فقط، على نسق `listings.listing_event`: المراجعةُ أكثرُ موضعٍ يُسأل
-- عنه بعد وقوعه، وسجلٌّ قابلٌ للتعديل ليس سجلاً.
create table if not exists verification.evidence_event (
  id          bigserial   primary key,
  evidence_id uuid        not null references verification.ownership_evidence(id),
  type        text        not null check (type <> ''),
  actor_id    uuid        references identity.app_user(id),
  payload     jsonb       not null default '{}',
  occurred_at timestamptz not null default now()
);

create index if not exists evidence_event_evidence_idx
  on verification.evidence_event (evidence_id, occurred_at);

create or replace function verification.evidence_event_append_only()
returns trigger language plpgsql as $$
begin
  raise exception 'سجلُّ المراجعة مُضافٌ فقط: لا تعديلَ ولا حذف (MELK-0005).';
end $$;

drop trigger if exists evidence_event_no_update on verification.evidence_event;
create trigger evidence_event_no_update
  before update or delete on verification.evidence_event
  for each row execute function verification.evidence_event_append_only();

-- ═════════════ ٥ · الحدود ═════════════
alter table verification.ownership_evidence enable row level security;
alter table verification.ownership_evidence force row level security;
alter table verification.evidence_event     enable row level security;
alter table verification.evidence_event     force row level security;

-- المُعلِنُ يرى إثباتَه وحدَه، والمراجِعُ يرى كلَّ شيء. **ولا ثالثَ**: حسابٌ
-- آخر على المنصة لا يقرأ هذا الصفّ ولو كان إدارياً (MELK-0002).
drop policy if exists evidence_read on verification.ownership_evidence;
create policy evidence_read on verification.ownership_evidence for select
  using (lister_id = app_current_user() or app_is_reviewer());

drop policy if exists evidence_insert on verification.ownership_evidence;
create policy evidence_insert on verification.ownership_evidence for insert
  with check (lister_id = app_current_user() and status = 'pending');

drop policy if exists evidence_event_read on verification.evidence_event;
create policy evidence_event_read on verification.evidence_event for select
  using (app_is_reviewer());

drop policy if exists evidence_event_insert on verification.evidence_event;
create policy evidence_event_insert on verification.evidence_event for insert
  with check (true);

-- **ولا `update` للتطبيق بحال.** الصلاحيةُ الافتراضية في سلسلة الخدمة تمنح
-- `update`، فالجدولُ يُولَد قابلاً لأن يُكتب فيه `status = 'approved'` بجملةٍ
-- واحدة — وتصير البوابةُ سطراً في كودٍ يمكن نسيانُه. فالقرارُ يمرّ بدالةٍ
-- واحدة، وسحبُ الصلاحية هو ما يجعل ذلك المنفذَ الوحيد.
revoke update on verification.ownership_evidence from akar_verification;

-- ═════════════ ٦ · القرار: المنفذُ الوحيد ═════════════
-- `security definer` كي تكتب ما سُحبت صلاحيتُه عن الدور، و`search_path`
-- مضبوطٌ فلا تُخطَف دالّةٌ بمخططٍ مُقحَم.
create or replace function verification.decide_evidence(
  p_evidence   uuid,
  p_decision   text,                -- approve | reject | escalate
  p_rule_note  text,
  p_rejection  text default null
) returns verification.ownership_evidence
language plpgsql security definer set search_path = verification, public, pg_temp as $$
declare
  v_actor uuid := app_current_user();
  v_row   verification.ownership_evidence;
begin
  if not app_is_reviewer() then
    raise exception 'القرارُ للمراجِع الواحد المسمّى وحدَه (MELK-0002).';
  end if;

  if p_rule_note is null or length(btrim(p_rule_note)) = 0 then
    raise exception 'القاعدةُ التي حكمتَ بها إلزامية على كل قرار (MELK-0005).';
  end if;

  -- القفلُ قبل القراءة: ضغطتان متزامنتان على «قبول» لا تُنتجان قرارين.
  select * into v_row from verification.ownership_evidence
   where id = p_evidence for update;

  if not found then
    raise exception 'لا إثباتَ بهذا المعرّف: %', p_evidence;
  end if;

  if v_row.status in ('approved', 'rejected') then
    raise exception 'هذا الإثباتُ مَحكومٌ فيه بالفعل (%). والرفضُ يُستأنف بتقديمٍ جديد.',
                    v_row.status;
  end if;

  if p_decision not in ('approve', 'reject', 'escalate') then
    raise exception 'قرارٌ غيرُ معروف: %. والأبوابُ ثلاثة: approve · reject · escalate.',
                    p_decision;
  end if;

  if p_decision = 'reject' and (p_rejection is null or length(btrim(p_rejection)) = 0) then
    raise exception 'الرفضُ بسببٍ قابلٍ للتصرف يُعرض للمُعلِن، لا بكلمة «مرفوض» (قصة 80).';
  end if;

  update verification.ownership_evidence
     set status = case p_decision
                    when 'approve'  then 'approved'::verification.evidence_status
                    when 'reject'   then 'rejected'::verification.evidence_status
                    else 'escalated'::verification.evidence_status
                  end,
         reviewed_by        = v_actor,
         reviewed_at        = now(),
         reviewer_rule_note = btrim(p_rule_note),
         rejection_note     = case when p_decision = 'reject' then btrim(p_rejection)
                                   else rejection_note end
   where id = p_evidence
   returning * into v_row;

  insert into verification.evidence_event (evidence_id, type, actor_id, payload)
  values (p_evidence, 'evidence.' || p_decision || 'd', v_actor,
          jsonb_build_object('rule_note', btrim(p_rule_note),
                             'status', v_row.status));

  return v_row;
end $$;

comment on function verification.decide_evidence(uuid, text, text, text) is
  'المنفذُ الوحيد لقرار المراجعة. وسحبُ `update` عن دور الخدمة هو ما يجعله '
  'وحيداً — فالبوابةُ حدٌّ في القاعدة لا سطرٌ في طبقةِ خدمةٍ يُنسى (MELK-0004).';

-- والإسقاطُ المؤكَّد: تكتبه الخدمةُ بعد أن يصل القرارُ إلى `listings`.
create or replace function verification.mark_projected(p_evidence uuid)
returns void
language plpgsql security definer set search_path = verification, public, pg_temp as $$
begin
  update verification.ownership_evidence
     set projected_at = now()
   where id = p_evidence and status = 'approved' and projected_at is null;
end $$;

revoke execute on function verification.decide_evidence(uuid, text, text, text) from public;
revoke execute on function verification.mark_projected(uuid) from public;
grant execute on function verification.decide_evidence(uuid, text, text, text) to akar_verification;
grant execute on function verification.mark_projected(uuid) to akar_verification;

commit;
