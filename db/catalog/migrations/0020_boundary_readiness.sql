-- 0020_boundary_readiness.sql — بوابةُ الجاهزية الجغرافية (MELK-0045 · #210)
--
-- **وكانت 0019 فانتقلت.** حجزتُ `catalog/0019` بتعليقٍ على #210 في ٢٨ ديسمبر،
-- ثم نزل `main` في ٢٩ منه `0019_markaz_derived_from_area` (#273). **والمدموجُ
-- لا يُنقَل**: قاعدةٌ طُبِّقت عليها الهجرةُ لا تُرقَّم بأثرٍ رجعيّ (`STATUS` §2)،
-- والأسبقيةُ فاصلٌ حين تتساوى الكلفة لا غايةٌ في نفسها (`AGENTS.md` البند ٣).
-- فهذا الملفُّ — غيرُ المدموج، ولا إحالةَ إليه خارجَ نفسِه — هو الذي ينتقل.
--
-- **العطبُ الذي تُغلقه هذه الهجرة لا يرفع خطأً واحداً**: الخريطةُ تظهر سليمةً
-- لأن `geom_simple` مودَعٌ في `0014`–`0016`، بينما `catalog.area_at_point`
-- تقرأ `geom` الفارغ — فترجع فارغاً لكلِّ دبوسٍ في مصر. **فتُنشأ إعلاناتٌ بلا
-- إسنادٍ جغرافيٍّ وهي بحالِ الصحّة ظاهراً** (MELK-0045، الديباجة).
--
-- ═══ البندان اللذان تركهما القرارُ تنفيذيَّين، وقد حُسما هنا ═══
--
-- **١ · شكلُ سجلِّ النتيجة: جدولٌ بصفٍّ واحد.** القرارُ §٤ حسم الحكمَ لا الشكل:
-- «يُحسَب مرةً، ويُقرأ رخيصاً، ويفشل مغلقاً». وعَلَمٌ في `catalog.setting` كان
-- يسع `true/false` ولا يسع **لِمَ**: ثلاثةُ معاني الفراغ (ناقصٌ · غيرُ صالحٍ
-- هندسياً · فيه فجوة) تحتاج حقولاً، ومشغِّلٌ يرى `false` بلا سببٍ يعيد
-- التحميلَ عشواً. والصفُّ الواحدُ يُقرأ بنفس كلفةِ العَلَم.
--
-- **٢ · التغطيةُ إجرائياً: فحصٌ هندسيٌّ للفجوات، لا مقارنةُ مساحة.** القرارُ
-- يقول «الثاني أدقُّ وأثقل، ويقع في فحص التهيئة لا في النبضة» — وهذا موضعُ فحصِ
-- التهيئة. ومقارنةُ المساحةِ الإجمالية **تمرّ على فجوةٍ يوازنها تداخل**: مركزان
-- متداخلان بمئة كيلومترٍ مربّعٍ وفجوةٌ بمئةٍ تُعطيان نفسَ المجموع. والفجوةُ
-- هي بعينها ما يُسقط الدبوس.
--
-- ═══ وقائمةُ الاستثناء واحدةٌ لأنها قائمةٌ واحدة ═══
--
-- القرارُ §٢ يحذّر من «قائمتين تتباعدان يوماً»: ما يستثنيه المحمِّلُ يجب أن
-- يستثنيه الفحص. **والفحصُ أثبت أن الاثنتين قائمةٌ واحدةٌ أصلاً**: المحمِّلُ
-- يتخطّى `adm1_pcode = 'XHT'`، و`cod_ab_adm2.csv` فيه صفُّ XHT **واحدٌ** هو
-- المثلثُ كلُّه (`capmas_code = 133`) — **وليس في الشجرة**. وصفوفُه غيرُ الـXHT
-- أربعُ مئةٍ واثنان، وعُقَدُ المستوى الثاني في الشجرة أربعُ مئةٍ واثنتان.
--
-- **فلا قائمةَ استثناءٍ تُكتب هنا**: المطلوبُ `count(*) where level = 2` من
-- الشجرة، والشجرةُ تستثني XHT بإغفالها إياه. ولو عاد يوماً عقدةً فيها، صار
-- مطلوباً — وهو الصواب: عقدةٌ في الشجرة بلا مضلّعٍ تُسقط دبابيسَها.
--
-- **ولا رقمَ ثابتاً في الكود** (§٢): الشجرةُ تتغيّر بتغيُّر COD-AB، وقد تغيّرت
-- مرةً فعلاً (MELK-0040).

begin;

-- ═════════════ ١ · سجلُّ النتيجة — صفٌّ واحدٌ يُقرأ كثيراً ═════════════
create table if not exists catalog.boundary_readiness (
  -- **المفتاحُ ثابتٌ بقيدٍ لا بعُرف**: صفٌّ ثانٍ يجعل `/readyz` يقرأ أيَّهما
  -- اتّفق، فتتبدّل الجاهزيةُ بين نبضتين بلا سبب.
  only_row      boolean primary key default true
                check (only_row),
  checked_at    timestamptz not null default now(),
  is_ready      boolean     not null,
  -- **ولِمَ، لا نعم/لا وحدَها**: مشغِّلٌ يرى `false` بلا سببٍ يُعيد التحميلَ
  -- عشواً. وفارغٌ يعني لا عيب.
  failure       text,
  -- والمقاديرُ التي قيست، كي يُقرأ السجلُّ بعد شهرٍ ويُفهم.
  expected      integer     not null,
  with_geom     integer     not null,
  invalid_geom  integer     not null,
  coverage_gaps integer     not null
);

comment on table catalog.boundary_readiness is
  'نتيجةُ فحصِ الجاهزية الجغرافية الثقيل (MELK-0045 §4). يُكتب مرةً لكل تهيئة '
  'ويُقرأ في كل نبضة. وغيابُ الصفِّ يعني «لم يُفحص» أي غيرُ جاهزة.';

-- **وRLS نافذٌ عليه كما على كلِّ جدولٍ في مخططِ خدمة** — والسياسةُ `true` بحقّ:
-- هذا حالُ **البيئة** لا بيانَ مستخدم، فلا صفَّ لأحدٍ دون أحد. والكتابةُ
-- محجوزةٌ بالصلاحيات لا بالسياسة: دورُ الخدمة يملك `select` وحدَه (القسم ٤)،
-- والاثنان — الصلاحيةُ والسياسةُ — يُشترطان معاً.
alter table catalog.boundary_readiness enable row level security;
alter table catalog.boundary_readiness force row level security;

drop policy if exists boundary_readiness_all on catalog.boundary_readiness;
create policy boundary_readiness_all on catalog.boundary_readiness
  for all using (true) with check (true);

-- ═════════════ ٢ · الفحصُ الثقيل — يجري مرةً لكل تهيئة ═════════════
--
-- **و`security definer` لأن الكتابةَ على معاجم المرجع مسحوبةٌ من دور الخدمة
-- صراحةً** (MELK-0030)، **وهذا المنعُ لا يُفتَح لأجل التهيئة** (MELK-0045 §٥-٣).
-- فالدالّةُ تملك الكتابةَ، ولا يملكها مُستدعيها.
create or replace function catalog.recheck_boundary_readiness()
returns catalog.boundary_readiness
language plpgsql
security definer
set search_path = catalog, public, pg_catalog
as $$
declare
  v_expected     integer;
  v_with_geom    integer;
  v_invalid      integer;
  v_gaps         integer;
  v_failure      text := null;
  v_row          catalog.boundary_readiness;
begin
  -- ═══ الاكتمال ═══ المطلوبُ من الشجرة نفسِها، والمفحوصُ `geom` لا
  -- `geom_simple`. **وفحصُ العمود الخطأ يمرّ دائماً** (§١)، فهذا هو السطرُ
  -- الذي يقوم عليه الباقي كلُّه.
  select count(*), count(geom)
    into v_expected, v_with_geom
    from catalog.admin_area
   where level = 2;

  -- ═══ الصلاحيةُ الهندسية ═══ مضلّعٌ غيرُ صالحٍ يجعل `ST_Intersects` غيرَ
  -- موثوقة: تُرجع جواباً، ولا يُعرف أصحيحٌ هو.
  select count(*)
    into v_invalid
    from catalog.admin_area
   where level = 2 and geom is not null and not public.st_isvalid(geom);

  -- ═══ التغطية ═══ لكلِّ محافظةٍ لها مضلّع: أيبقى منها جزءٌ لا يغطّيه أبناؤها؟
  -- والفرقُ الهندسيُّ لا مقارنةُ المساحة: فجوةٌ يوازنها تداخلٌ تُعطي نفسَ
  -- المجموع، **والفجوةُ هي ما يُسقط الدبوس**.
  --
  -- والعتبةُ بالمساحة لا بالصفر: حدودُ المصدر لا تلتقي بالميكرون، وفرقٌ
  -- بكيلومترٍ مربّعٍ واحدٍ على محافظةٍ مساحتُها آلاف ليس فجوةً تُسقط دبوساً.
  -- **ولا تُقاس التغطيةُ على مضلّعٍ غيرِ صالح.** `ST_Union` **يرفع استثناءً**
  -- عليه (`TopologyException: side location conflict`) — فيموت الفحصُ بدل أن
  -- يُسجّل سببَه، **ويبقى السجلُّ السابقُ قائماً وربما يقول «جاهزة»**. وذاك
  -- فشلٌ مفتوحٌ بعينه، وهو ما بُني هذا الفحصُ ليمنعه.
  --
  -- ولم يظهر هذا بالقراءة: ظهر حين جعل الفحصُ مضلّعاً فراشةً ليرى ماذا يقول.
  if v_with_geom = v_expected and v_expected > 0 and v_invalid = 0 then
    select count(*)
      into v_gaps
      from (
        select g.id,
               public.st_area(
                 public.st_difference(
                   g.geom,
                   coalesce((select public.st_union(c.geom)
                               from catalog.admin_area c
                              where c.parent_id = g.id and c.geom is not null),
                            public.st_geomfromtext('POLYGON EMPTY', 4326))
                 )::public.geography
               ) / 1000000.0 as gap_sqkm
          from catalog.admin_area g
         where g.level = 1 and g.geom is not null
      ) q
     where q.gap_sqkm > 1.0;
  else
    -- ولا تُقاس التغطيةُ على تحميلٍ ناقص: الجوابُ عندها «ناقصٌ» لا «فيه فجوة»،
    -- وخلطُهما يُرسل المشغِّلَ يبحث عن فجوةٍ ليست ثَمّ.
    v_gaps := 0;
  end if;

  -- **وترتيبُ الأسباب مقصود**: الأولُ هو الأعمُّ، فمن يقرأ السببَ يعالج العلّةَ
  -- الجذرَ لا عرَضاً منها.
  if v_expected = 0 then
    v_failure := 'شجرةُ المناطق فارغةٌ على المستوى الثاني — لم تُطبَّق الهجراتُ المرجعية';
  elsif v_with_geom = 0 then
    v_failure := format(
      'لم يُشغَّل db/reference/load_boundaries.py: صفرٌ من %s مركزاً له مضلّعٌ دقيق '
      '(وgeom_simple المودَعُ في الهجرات ليس بديلاً — MELK-0045 §1)', v_expected);
  elsif v_with_geom < v_expected then
    v_failure := format(
      'تحميلٌ ناقص: %s من %s مركزاً له مضلّعٌ دقيق. ونصفُ التحميل أخطرُ من غيابه '
      '— الاشتقاقُ يسقط في محافظةٍ ويمرّ في أخرى (MELK-0045 §5-2)',
      v_with_geom, v_expected);
  elsif v_invalid > 0 then
    v_failure := format('%s مضلّعاً غيرُ صالحٍ هندسياً — ST_Intersects عليه غيرُ موثوقة',
                        v_invalid);
  elsif v_gaps > 0 then
    v_failure := format('%s محافظةً فيها فجوةٌ لا يغطّيها أيٌّ من مراكزها — '
                        'دبوسٌ فيها يسقط بلا منطقة', v_gaps);
  end if;

  insert into catalog.boundary_readiness
    (only_row, checked_at, is_ready, failure,
     expected, with_geom, invalid_geom, coverage_gaps)
  values
    (true, now(), v_failure is null, v_failure,
     v_expected, v_with_geom, v_invalid, v_gaps)
  on conflict (only_row) do update
     set checked_at    = excluded.checked_at,
         is_ready      = excluded.is_ready,
         failure       = excluded.failure,
         expected      = excluded.expected,
         with_geom     = excluded.with_geom,
         invalid_geom  = excluded.invalid_geom,
         coverage_gaps = excluded.coverage_gaps
  returning * into v_row;

  return v_row;
end;
$$;

comment on function catalog.recheck_boundary_readiness() is
  'الفحصُ الثقيل: اكتمالٌ وصلاحيةٌ هندسيةٌ وتغطية. يُشغَّل بعد '
  'load_boundaries.py مرةً لكل تهيئة، لا في كل نبضة (MELK-0045 §4).';

-- ═════════════ ٣ · والقراءةُ الرخيصة — في كل نبضة ═════════════
--
-- **ولا تُعيد الفحص**: `ST_IsValid` على أربع مئة مضلّعٍ كلَّ بضع ثوانٍ يجعل
-- فحصَ الحياة حملاً على القاعدة، وهو بعينه ما بُني `_shared/health.py` ليمنعه.
--
-- **وتفشل مغلقةً**: لا صفَّ يعني «لم يُفحص» يعني **غيرُ جاهزة**. وافتراضُ
-- الجاهزية عند غياب السجلّ يجعل بيئةً لم تُفحص قطُّ تنشر إعلانات.
create or replace function catalog.boundary_ready() returns boolean
language sql stable parallel safe
set search_path = catalog, pg_catalog
as $$
  select coalesce((select is_ready from catalog.boundary_readiness), false);
$$;

comment on function catalog.boundary_ready() is
  'قراءةٌ رخيصةٌ لنتيجةِ آخر فحصٍ ثقيل. تفشل مغلقةً: لا سجلَّ = غيرُ جاهزة.';

-- والسببُ يُقرأ كما تُقرأ النتيجة: رسالةُ المنع تحتاجه.
create or replace function catalog.boundary_failure() returns text
language sql stable parallel safe
set search_path = catalog, pg_catalog
as $$
  select case
           when not exists (select 1 from catalog.boundary_readiness)
             then 'لم يُشغَّل فحصُ الجاهزية الجغرافية على هذه البيئة بعد'
           else (select failure from catalog.boundary_readiness)
         end;
$$;

-- ═════════════ ٤ · الصلاحيات ═════════════
--
-- القراءةُ لدور الخدمة، **والفحصُ الثقيل لا**: هو خطوةُ تهيئةٍ بدور الهجرات
-- (§٥-٣)، ودالّةٌ تكتب على معجم المرجع لا تُفتَح لمن سُحبت منه الكتابة.
grant select on catalog.boundary_readiness to akar_catalog;
grant execute on function catalog.boundary_ready()   to akar_catalog;
grant execute on function catalog.boundary_failure() to akar_catalog;

commit;
