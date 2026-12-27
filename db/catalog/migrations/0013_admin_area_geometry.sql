-- 0013_admin_area_geometry.sql — مضلّعاتُ الحدود، واشتقاقُ المنطقة من الدبوس
--
-- **هذه الهجرةُ بنيةٌ لا بيانات.** المضلّعاتُ ٧٫٢ مليون نقطةٍ (٢٧٨ ميجابايت في
-- المصدر) ولا تُودَع في git: يملؤها `db/reference/load_boundaries.py` من
-- القاعدة الجغرافية. فمن طبّق الهجرةَ ولم يُشغّل السكربتَ تبقى أعمدتُه فارغةً
-- **والمنصّةُ تعمل**: القائمةُ المنسدلةُ والصفحاتُ والتصفيةُ كلُّها على الشجرة
-- النصّية. الخريطةُ وحدَها هي ما يتعطّل، وتتعطّل ظاهرةً لا صامتة.
--
-- **ولماذا على الجدول نفسِه لا في جدولٍ مجاور:** الخوفُ كان أن يسحب
-- `select *` ميجاباياتٍ في كلِّ فتحةِ قائمة. لكن PostgreSQL يُخرِج القيمَ
-- الكبيرةَ إلى TOAST ولا يقرؤها ما لم يُطلَب عمودُها — فـ`select id, name_ar`
-- لا يمسّ الهندسةَ أصلاً. وجدولٌ مجاورٌ كان سيُكلِّف استثناءً ثانياً في الفاحص
-- الحدودي، وانضماماً في كلِّ استعلامٍ خرائطي، بلا مقابل.

begin;

alter table catalog.admin_area
  add column if not exists geom        geometry(MultiPolygon, 4326),
  add column if not exists geom_simple geometry(MultiPolygon, 4326);

comment on column catalog.admin_area.geom is
  'الحدُّ الكامل بدقّة المصدر (EPSG:4326). **لاشتقاق المنطقة من الدبوس** — '
  'الدقّةُ هنا ليست ترفاً: مُبسَّطٌ يُزيح نقطةً على الحدِّ إلى الجار.';

comment on column catalog.admin_area.geom_simple is
  'الحدُّ المُبسَّط للرسم على الخريطة، بـ ST_CoverageSimplify فتبقى الحدودُ '
  'المشتركةُ متطابقةً بلا فجواتٍ بين الجيران. **لا يُستعمل للاشتقاق.**';

-- فهرسُ الاشتقاق. جزئيٌّ لأن الأعمدةَ فارغةٌ قبل السكربت، ولأن القرى لا
-- تُغطّي البلادَ كلَّها فيبقى جزءٌ بلا هندسة.
create index if not exists admin_area_geom_idx
  on catalog.admin_area using gist (geom) where geom is not null;
create index if not exists admin_area_geom_simple_idx
  on catalog.admin_area using gist (geom_simple) where geom_simple is not null;

-- ═══ اشتقاقُ المنطقة من الدبوس ═══
-- **هذا ما يُغني عن القائمة المنسدلة.** يضع صاحبُ العقار دبوساً على الخريطة
-- فتُشتقّ القريةُ والمركزُ والمحافظة — لا يختار من ثلاث قوائمَ متتابعة.
--
-- **والأعمقُ يفوز**: القريةُ قبل المركز قبل المحافظة. والقرى لا تُبلِّط مصرَ
-- كلَّها — الصحراءُ خارجَها — فالتدرُّجُ إلى الأعلى ليس احتياطاً بل الحالةَ
-- الشائعةَ في الظهير الصحراوي.
create or replace function catalog.area_at_point(
  p_lat double precision,
  p_lon double precision
) returns text
language sql
stable
parallel safe
as $$
  -- **والدوالُّ مُقيَّدةٌ بـ`public`** حيث PostGIS. مسارُ بحثِ أدوار الخدمة
  -- لا يضمّ `public`، ودالةٌ بلا تقييدٍ تمرّ في الهجرة (تُنشَأ بدور الهجرة)
  -- ثم تفشل في أول نداءٍ من الخدمة — بعد أن تكون الهجرةُ قالت «تمّ».
  --
  -- **st_point(lon, lat)** — وهذا ترتيبُها، لا (lat, lon). وعكسُه يضع كلَّ
  -- نقطةٍ في مصرَ وسطَ المحيط الهندي فترجع الدالةُ فارغاً دائماً: عطبٌ لا
  -- ينكسر بصوتٍ بل يُعيد «لا منطقة» أبداً.
  select a.id
    from catalog.admin_area a
   where a.geom is not null
     and public.st_intersects(a.geom,
           public.st_setsrid(public.st_point(p_lon, p_lat), 4326))
   -- والتعادلُ على حدٍّ مشترك يُحسَم بالمفتاح، كي لا يتبدّل الجوابُ بين نداءين.
   order by a.level desc, a.id
   limit 1;
$$;

comment on function catalog.area_at_point(double precision, double precision) is
  'أعمقُ عقدةٍ إداريةٍ تحوي النقطة، أو فارغ. الوسائط (lat, lon) بهذا الترتيب. '
  'تُرجع فارغاً ما لم يُشغَّل db/reference/load_boundaries.py.';

grant execute on function catalog.area_at_point(double precision, double precision)
  to akar_catalog;

commit;
