-- 0010_publish_evidence_approved.sql — القبولُ يُنشر (#68 · ARCHITECTURE §6 و§8)
--
-- عقدٌ كان بلا ناشر: `EvidenceApproved` مودَعٌ في `contracts/events/` منذ #193،
-- و`decide_evidence` تكتب السجلَّ المحليَّ وحدَه. فالقبولُ يقع ولا يُسمَع.
--
-- والتفصيلُ في جسم الدالّة أدناه.

begin;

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

  -- ═══ والقبولُ يُنشر، في معاملةِ الفعل نفسِها (ARCHITECTURE §8) ═══
  --
  -- `contracts/events/EvidenceApproved.{md,json}` مودَعان منذ #193، وتعليقُ
  -- العقد يقول «عيّنةٌ مودعة **يستعملها الناشرُ والمستهلكُ معاً**» — **ولم يكن
  -- ثَمَّ ناشرٌ أصلاً**. فكانت الدالّةُ تكتب `evidence_event` المحليَّ وحدَه،
  -- ولا أحدَ خارج `verification` يعلم بالقبول: `listings` ينتظر ليفتح النشرَ
  -- (MELK-0004)، وينتظر حدثاً لا يأتي.
  --
  -- **وموضعُه هنا لا في طبقة التطبيق**: الصندوقُ الصادرُ عقدُه أن الكتابةَ
  -- والحدثَ معاملةٌ واحدة. وناشرٌ في العرض يعني أن استدعاءً مباشراً للدالّة —
  -- من اللوحة أو من نصٍّ تشغيليّ — **يُغيّر الحالةَ ولا يُنشر**. فالنشرُ
  -- يُورَث مع الدالّة ولا يُنتظر من كاتبِ المسار أن يتذكّره.
  --
  -- **والرفضُ والتصعيدُ لا يُنشران**: العقدُ اسمُه `EvidenceApproved`، وحدثٌ
  -- يُنشر على الرفض يجعل مستهلكاً يفتح ما رُفض.
  if p_decision = 'approve' then
    insert into verification.outbox
      (event_id, contract, schema_version, payload, occurred_at)
    values
      (gen_random_uuid(), 'EvidenceApproved', 1,
       -- **والحقولُ حقولُ العيّنة المودَعة بعينها**، لا ما يختاره الناشر:
       -- `event_id` و`schema_version` عمودان في الجدول، والباقي في الحمولة.
       jsonb_build_object(
         'lister_id',   v_row.lister_id,
         'property_id', v_row.property_id,
         'reviewer_id', v_actor,
         'at',          to_char(v_row.reviewed_at at time zone 'UTC',
                                'YYYY-MM-DD"T"HH24:MI:SS"Z"')
       ),
       v_row.reviewed_at);
  end if;

  return v_row;
end $$;

comment on function verification.decide_evidence(uuid, text, text, text) is
  'البابُ الوحيد لقرار المراجِع: يكتب الحالةَ والأثرَ وقاعدةَ الحكم، وينشر '
  'EvidenceApproved في صندوق الخدمة الصادر عند القبول وحدَه — في المعاملة '
  'نفسِها (#68). والرفضُ يلزمه سببٌ قابلٌ للتصرف يُعرض للمُعلِن.';

commit;
