-- 0005_publish.sql — النشرُ دالّةٌ واحدة، لا عمودٌ يُكتب
--
-- **القيدُ موجودٌ منذ `0003`** (`listing_published_needs_proof`): لا نشرَ بغير
-- `ownership_proven`. وكان ذلك حدّاً نصفَه: **لا شيءَ في النظام يضبط العمود**،
-- فالسلسلةُ مقطوعة — لا إعلانَ يصل زائراً إلا بيدٍ تكتب في القاعدة. وهذا
-- الملفُّ يصل الطرفين.
--
-- ═══ ولماذا دالّة لا `update` ═══
-- `update listings.listing set status = 'published'` بجملةٍ واحدة يتخطّى كلَّ
-- ما عدا القيد: لا حدثَ سعرٍ أول، ولا سجلّ، ولا فحصَ أن إعلاناً آخر لنفس
-- (العقار، الغرض) ليس منشوراً. فتُسحب صلاحيةُ الجدول وتُمنح الأعمدةُ المسموحة
-- وحدَها.
--
-- **وسحبُ العمود وحدَه لا يكفي**، وهو خطأٌ شائع: Postgres يعدّ صلاحيةَ الجدول
-- وصلاحيةَ العمود منفصلتين، ومنحُ الجدول يعني كلَّ أعمدته — فلا يُنقص منه
-- `revoke update (status)`. جُرِّب: بعد `grant update on all tables` ثم
-- `revoke update (status)`، رجعت `has_column_privilege(…, 'status', 'update')`
-- **صدقاً**. فالوصفةُ الصحيحة: سحبُ الجدول ثم منحُ الأعمدة.
--
-- ═══ والحدُّ بين الخدمتين ═══
-- `listings` **لا ينظر في `verification.ownership_evidence`** (MELK-0014 ·
-- MELK-0022): لا صلاحيةَ له على ذلك المخطط أصلاً. فالقرارُ يصل إسقاطاً محلياً
-- بنداءٍ بين الخدمتين، وهذه الدالةُ تحكم على **إسقاطها هي**.

begin;

-- ═════════════ ١ · لا كتابةَ مباشرةً على الحالة ═════════════
revoke update on listings.listing from akar_listings;

-- وما يبقى للتطبيق: حقولُ المسوّدة التي يملؤها المُعلِن. **ولا `status` ولا
-- `published_at` ولا `ownership_proven`**: الثلاثةُ تُكتب بدوالَّ وحدَها.
grant update (purpose, price, price_per_unit, seller_type, expires_at)
  on listings.listing to akar_listings;

-- ═════════════ ٢ · الإسقاطُ المحلي لقرار المراجعة ═════════════
-- تنديها خدمةُ `catalog_listings` حين يصلها قرارُ `verification`. وهي لا تقرأ
-- ذلك القرارَ ولا تتحقق منه — **ولا تستطيع**: الحدُّ يمنعها. فالثقةُ في النداء
-- بين الخدمتين، والأثرُ محفوظٌ بمعرّف القرار كي يكون الادّعاءُ مراجَعاً بعد
-- وقوعه.
create or replace function listings.record_ownership_proof(
  p_listing  uuid,
  p_decision uuid
) returns void
language plpgsql security definer set search_path = listings, public, pg_temp as $$
begin
  if p_decision is null then
    raise exception 'الإسقاطُ بلا مرجعِ قرارٍ ادّعاءٌ لا أثرَ له (MELK-0004).';
  end if;

  update listings.listing
     set ownership_proven  = true,
         ownership_decision = p_decision
   where id = p_listing;

  if not found then
    raise exception 'لا إعلانَ بهذا المعرّف: %', p_listing;
  end if;

  insert into listings.listing_event (listing_id, type, payload)
  values (p_listing, 'listing.ownership_proven',
          jsonb_build_object('decision_id', p_decision));
end $$;

-- ═════════════ ٣ · النشر ═════════════
create or replace function listings.publish_listing(p_listing uuid)
returns listings.listing
language plpgsql security definer set search_path = listings, public, pg_temp as $$
declare
  v_row listings.listing;
begin
  -- القفلُ أولاً: ردٌّ مكرَّرٌ أو ضغطتان متزامنتان لا تنشران مرتين.
  select * into v_row from listings.listing where id = p_listing for update;

  if not found then
    raise exception 'لا إعلانَ بهذا المعرّف: %', p_listing;
  end if;

  -- **الإيدمبوتنسيّة قبل الشروط**: إعادةُ النداء على منشورٍ لا تُخطئ ولا
  -- تُعيد النشر — المزوّدون وحلقاتُ الاستدراك تُعيد الإرسالَ بطبعها.
  if v_row.status = 'published' then
    return v_row;
  end if;

  if not coalesce(v_row.ownership_proven, false) then
    raise exception
      'لا نشرَ بغير دليل ملكيةٍ مقبول (MELK-0004). الإعلان: %', p_listing;
  end if;

  if v_row.status = 'suspended' then
    raise exception
      'إعلانٌ أوقفته الإدارة لا يُنشر من هنا. الإعلان: %', p_listing;
  end if;

  -- **وإعلانٌ واحدٌ قائمٌ لكل (عقار، غرض).** الفهرسُ الفريدُ هو الحدّ، وهذا
  -- الفحصُ يسبقه ليقول للمُعلِن ما جرى بدل نصِّ خطأِ فهرسٍ لا يُقرأ.
  if exists (
    select 1 from listings.listing
     where property_id = v_row.property_id
       and purpose = v_row.purpose
       and status = 'published'
       and id <> p_listing
  ) then
    raise exception
      'للعقار إعلانٌ منشورٌ بنفس الغرض بالفعل. أنهِ القائمَ قبل نشر الجديد.';
  end if;

  update listings.listing
     set status = 'published',
         published_at = coalesce(published_at, now())
   where id = p_listing
   returning * into v_row;

  -- **أولُ حدثِ سعرٍ في لحظة النشر** (MELK-0007 · قصة 33): فيكون للعقار تاريخٌ
  -- من يومه الأول. والمحفِّزُ `record_price_event` يكتبه عند تغيّر السعر، ولا
  -- يقع هنا تغيُّرُ سعر — فيُكتب صراحةً، ومرةً واحدة.
  if not exists (
    select 1 from listings.price_event where listing_id = p_listing
  ) then
    insert into listings.price_event (property_id, listing_id, price, purpose)
    values (v_row.property_id, v_row.id, v_row.price, v_row.purpose);
  end if;

  insert into listings.listing_event (listing_id, type, payload)
  values (p_listing, 'listing.published',
          jsonb_build_object('reference', v_row.reference,
                             'decision_id', v_row.ownership_decision));

  return v_row;
end $$;

comment on function listings.publish_listing(uuid) is
  'المنفذُ الوحيد للنشر. يحكم على الإسقاط المحلي لقرار `verification` لا على '
  'جداوله (MELK-0022)، ويكتب أولَ حدث سعر وسجلَّ النشر. وإعادةُ النداء على '
  'منشورٍ لا تفعل شيئاً ولا تُخطئ.';

revoke execute on function listings.record_ownership_proof(uuid, uuid) from public;
revoke execute on function listings.publish_listing(uuid) from public;
grant execute on function listings.record_ownership_proof(uuid, uuid) to akar_listings;
grant execute on function listings.publish_listing(uuid) to akar_listings;

commit;
