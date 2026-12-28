-- 0011_publish_requires_geography.sql — الإسنادُ الجغرافيُّ شرطُ نشر
-- (MELK-0044 · MELK-0045 · #210)
--
-- **وموضعُ الحدِّ هنا لا في مسارٍ تطبيقيّ**: مسارُ إنشاء الإعلان لم يُبنَ بعد
-- (#73)، و`listings.publish_listing` هو المَعبَرُ الذي يمرّ به كلُّ مسارِ
-- إنشاءٍ قادم. فالشرطُ يُورَث، ولا يُنتظر من كاتبِ المسار أن يتذكّره.
--
-- ═══ ولا قاعدةَ fallback جغرافية ═══
--
-- MELK-0044 يمنع «أقربَ مضلّع» ويمنع قاعدةَ القاع: **إعلانٌ بمنطقةٍ مخمَّنة
-- أسوأُ من إعلانٍ مرفوض**، لأنه يدخل المؤشراتِ والخرائطَ وملخّصَ المركز
-- بقيمةٍ لا أحدَ يعرف أنها مخمَّنة. فالدالّةُ **ترفع** ولا تُسنِد.
--
-- **ولا يُخلط هذا بقاعِ «خارج الزمام»** (#176): ذاك قاعٌ **للدبوس داخل مصر**
-- يقع خارج مضلّعات المراكز، وعقدتُه موجودةٌ في الشجرة بـ`selectable = false`.
-- وهذا منعٌ لحالةِ **لا إسنادَ إطلاقاً**. الأولُ إسنادٌ صريحٌ إلى عقدةٍ
-- معروفة، والثاني فراغ.
--
-- ═══ والرسالتان تفترقان لأن العلاجين يفترقان ═══
--
-- «بيئةٌ غيرُ جاهزة» يعالجها مشغِّلٌ يُشغِّل المحمِّل، و«دبوسٌ بلا إسناد»
-- يعالجها مُعلِنٌ يصحّح موضعَه. ورسالةٌ واحدةٌ لهما تُرسل كلَّ واحدٍ منهما
-- إلى عملِ الآخر.

begin;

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

  -- ═══ الجاهزيةُ الجغرافية — قبل كلِّ شرطٍ آخر ═══
  --
  -- **وقبلَها بقصد**: بيئةٌ لم تُحمَّل حدودُها تُسقط كلَّ إعلانٍ فيها، فالسببُ
  -- الذي يُقال للمشغِّل يجب أن يكون هذا لا «لا دليلَ ملكية» — وإلا طارد
  -- المشغِّلُ علّةً ليست ثَمّ.
  --
  -- **وبعد الإيدمبوتنسيّة** بقصدٍ كذلك: منشورٌ قديمٌ يُعاد النداءُ عليه في
  -- بيئةٍ لم تُفحَص بعدُ لا يُقلَب مرفوضاً — نشرُه وقع، والقفلُ على الجديد.
  if not catalog.boundary_ready() then
    raise exception
      'لا نشرَ قبل جاهزيةِ الحدود الجغرافية (MELK-0045). السبب: %. '
      'وهذا عملُ مشغِّلِ البيئة لا المُعلِن: شغِّل db/reference/load_boundaries.py '
      'ثم catalog.recheck_boundary_readiness()',
      coalesce(catalog.boundary_failure(), 'غيرُ معروف');
  end if;

  -- ═══ والإسنادُ نفسُه — شرطُ نشرٍ لا تحسينُ عرض (MELK-0044) ═══
  --
  -- **ولا تُشتقُّ المنطقةُ هنا**: الاشتقاقُ عملُ مسارِ الإنشاء، والنشرُ يتحقّق
  -- منه. ودالّةٌ تُسنِد عند النشر تُخفي مسارَ إنشاءٍ معطوباً.
  -- ═══ والمفحوصُ هنا هو المفحوصُ في القيدين بعينهما ═══
  --
  -- صفُّ إعلانٍ منشورٍ يشترطه قيدان في `0007_listing_area`:
  --
  --   `listing_published_has_area`       → `area_id` و`area_path`
  --   `listing_published_has_projection` → `markaz` و`property_type`
  --
  -- **وكتبتُ الحارسَ أولاً على `area_id` و`markaz`** — فمرّ إعلانٌ بلا
  -- `area_path` ومات على القيد الأول بنصٍّ لا يُقرأ، ثم مرّ آخرُ بلا
  -- `property_type` ومات على الثاني. **وكلُّ مرةٍ ظهرت بالتشغيل لا بالقراءة.**
  --
  -- **فحارسٌ يفحص غيرَ ما يفحصه القيدُ ليس حارساً بل بابٌ ثانٍ بمفتاحٍ آخر**:
  -- يُعطي المُعلِنَ إذناً ثم تَرُدُّه القاعدةُ بلغةٍ ليست له. والقيدُ هو الحدّ،
  -- والحارسُ يسبقه ليقول ما جرى — فيفحص ما يفحصه، لا أقلَّ ولا غيرَه.
  --
  -- **والأربعةُ كلُّها إسنادٌ جغرافيٌّ أو إسقاطٌ منه**، فرسالةٌ واحدةٌ تسعها:
  -- `property_type` يُسقَط من العقار مع المركز في نفس الخطوة.
  if v_row.area_id is null or v_row.area_path is null
     or v_row.markaz is null or v_row.property_type is null then
    raise exception
      'لا نشرَ بلا إسنادٍ جغرافيّ (MELK-0044): الإعلانُ % ينقصه %. '
      'وهذا عملُ المُعلِن ومسارِ الإنشاء: صحِّح موضعَ الدبوس. ولا تُخمَّن '
      'المنطقةُ بأقربِ مضلّعٍ ولا بقاعدةِ قاع — إعلانٌ بمنطقةٍ مخمَّنة يدخل '
      'المؤشراتِ والخرائطَ وملخّصَ المركز بقيمةٍ لا أحدَ يعرف أنها مخمَّنة',
      p_listing,
      array_to_string(array_remove(array[
        case when v_row.area_id       is null then 'المنطقة'      end,
        case when v_row.area_path     is null then 'مسارُ المنطقة' end,
        case when v_row.markaz        is null then 'المركز'        end,
        case when v_row.property_type is null then 'نوعُ العقار'   end
      ], null), ' و');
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
  'منشورٍ لا تفعل شيئاً ولا تُخطئ. ومنذ #210: لا نشرَ قبل جاهزيةِ الحدود '
  'الجغرافية ولا بلا إسنادٍ جغرافيّ (MELK-0044 · MELK-0045).';

-- والصلاحياتُ تُعاد لأن `create or replace` لا يُسقطها — ولكن تكرارُها هنا
-- يجعل الهجرةَ تامّةً بنفسها: من يقرؤها لا يحتاج أن يفتح 0005 ليعرف من ينادي.
revoke execute on function listings.publish_listing(uuid) from public;
grant execute on function listings.publish_listing(uuid) to akar_listings;

commit;
