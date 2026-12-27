import { createGatewayClient } from "./client";
import type { components } from "./schema";

export type AreaNode = components["schemas"]["AreaNode"];
export type AreaCount = components["schemas"]["AreaCount"];

/**
 * شجرةُ مصر الإدارية، مقروءةً من البوّابة.
 *
 * **وهذا الملفُّ يحلّ محلَّ `markaz.ts`** — قائمةً مكتوبةً بيد بستةَ عشرَ مركزاً
 * من محافظةٍ واحدة، كُتب في رأسها أنها مؤقتةٌ حتى تُفتح نقاطُ القراءة. فُتحت.
 * والمصدرُ الآن `catalog.admin_area`: 27 محافظة و365 مركزاً وقسماً.
 *
 * ولا نسخةَ ثانيةً في الواجهة بحال: اسمٌ بإملاءٍ مختلفٍ هنا يُرشِّح على فراغٍ
 * فيُقرأ «لا إعلانات» — وهو كذبٌ لا خطأ.
 */

/**
 * انقطاعُ البوّابة يصير قيمةً خاويةً لا صفحةً ساقطة — كما في `listings.ts`.
 *
 * **والبديلُ يُميَّز بعددِ الوسائط لا بـ`??`**: `fallback ?? []` يقرأ `null`
 * الصريحَ غياباً فيُبدله مصفوفةً خاوية، فيعود `fetchAreaByPath` بـ`[]` —
 * وهي صادقةٌ يمرُّها حارسُ `!area`، فتُقرأ `area.node.level` من `undefined`
 * وتسقط الصفحةُ ٥٠٠ بدل ٤٠٤ نظيفة. فالبديلُ `null` لا يُعبَّر عنه بـ`??`.
 */
async function orEmpty<T>(call: () => Promise<T>, fallback: T): Promise<T>;
async function orEmpty<T>(call: () => Promise<T[]>): Promise<T[]>;
async function orEmpty<T>(call: () => Promise<T>, ...rest: [T?]): Promise<T> {
  try {
    return await call();
  } catch {
    return rest.length > 0 ? (rest[0] as T) : ([] as unknown as T);
  }
}

/**
 * أبناءُ عقدة، أو المحافظاتُ السبعُ والعشرون حين لا تُسمّى عقدة.
 *
 * و`levels` يُمرَّر نصّاً كما يأخذه العقد (`1,2`)، والافتراضُ هناك المحافظةُ
 * والمركز — فالقرى في الشجرة ولا صفحاتِ لها بعد.
 */
export async function fetchAreaChildren(
  areaId?: string,
  levels?: string,
): Promise<AreaNode[]> {
  return orEmpty(async () => {
    const { data, error } = await createGatewayClient().GET("/api/v1/areas", {
      params: {
        query: {
          ...(areaId ? { area_id: areaId } : {}),
          ...(levels ? { level: levels } : {}),
        },
      },
    });
    return error ? [] : (data?.children ?? []);
  });
}


/** عقدةٌ بمسارها النصّيّ وأبناؤها — ما تُبنى به صفحةُ المحافظة والمركز. */
export type AreaWithChildren = { node: AreaNode; children: AreaNode[] } | null;

/**
 * يحلّ `sharqia/belbeis` إلى عقدتها وأبنائها.
 *
 * **والمسارُ يُحلّ داخل الأب لا في الشجرة كلِّها**: «الرياض» قريةٌ في أكثر من
 * مركز، و`slug` فريدٌ داخل أبيه وحدَه (MELK-0038). فمطابقةٌ بالاسم وحده تُسند
 * زائراً إلى موضعٍ ليس موضعه.
 *
 * ويُرجع `null` حين لا تُوجد العقدة، فتُعطي الصفحةُ 404 صريحةً لا صفحةً فارغة.
 */
export async function fetchAreaByPath(
  path: string[],
): Promise<AreaWithChildren | null> {
  return orEmpty(async () => {
    const { data, error } = await createGatewayClient().GET("/api/v1/areas", {
      params: { query: { path: path.join("/") } },
    });
    if (error || !data?.node) return null;
    return { node: data.node, children: data.children ?? [] };
  }, null);
}

/** المحافظاتُ وحدَها — جذرُ الشجرة. */
export function fetchGovernorates(): Promise<AreaNode[]> {
  return fetchAreaChildren(undefined, "1");
}

/**
 * العُقَدُ التي تحمل إعلاناً منشوراً، مرتَّبةً بالأكثر.
 *
 * **وهذا هو ما يُبنى عليه الذيل**: أعمدةٌ مكتوبةٌ بيد بأسماء محافظةٍ بعينها
 * تَعِد الزائرَ بمخزونٍ قد لا يوجد، وتنحاز إلى مكانٍ بلا سبب. والعدُّ مُجمَّعٌ
 * صعوداً، فالمحافظةُ تحمل ما في مراكزها.
 */
export async function fetchAreasWithListings(
  levels?: string,
  parentId?: string,
): Promise<AreaCount[]> {
  const items = await orEmpty(async () => {
    const { data, error } = await createGatewayClient().GET(
      "/api/v1/areas/with-listings",
      {
        params: {
          query: {
            ...(levels ? { level: levels } : {}),
            ...(parentId ? { parent_id: parentId } : {}),
          },
        },
      },
    );
    return error ? [] : (data?.items ?? []);
  });
  return [...items].sort((a, b) => b.listing_count - a.listing_count);
}

/** مضلّعُ محافظةٍ كما تُعيده `/areas/shapes` — GeoJSON مُبسَّط. */
export type AreaShape = {
  id: string;
  slug: string;
  level: number;
  name_ar: string;
  /** نقطةُ وسمٍ رسميةٌ من المصدر — موضعُ الاسم على الخريطة، لا مركزٌ محسوب. */
  lat: number | null;
  lon: number | null;
  /** إحداثيّاتُ MultiPolygon مُسطَّحةً إلى حلقات: [حلقة][نقطة] = [lon, lat] */
  rings: [number, number][][];
};

/**
 * حدودُ المحافظات للرسم.
 *
 * **وأبناءُ عقدةٍ واحدةٍ في كلِّ نداء** حين يُمرَّر `parentId`: مراكزُ مصر كلُّها
 * ١٫٤ ميجابايت، ومراكزُ محافظةٍ واحدةٍ ٣٦ كيلوبايت. فالتدرُّجُ هو ما يجعل
 * الخريطةَ محتمَلةً على شبكةٍ مصرية.
 *
 * **ولا يُرجع إلا المُبسَّط**: الحدُّ الكامل ١٧١ ميجابايت والمُبسَّطُ ٣٪ منه.
 * وحين لا تُحمَّل الهندسةُ بعد تُرجع البوّابةُ مجموعةً فارغة، فتسقط الخريطةُ
 * من الصفحة وتبقى القائمة — تعطُّلٌ ظاهرٌ لا صامت.
 */
export async function fetchAreaShapes(
  opts: { level?: number; parentId?: string } = {},
): Promise<AreaShape[]> {
  return orEmpty(async () => {
    // **عبر العميل المولَّد لا `fetch` بيد**: عنوانُ البوّابة يُعرف في مكانٍ
    // واحدٍ (`client.ts`)، و`check-single-gateway.sh` يحرس ذلك. ونداءٌ مكتوبٌ
    // بيد يفشل في فحصٍ لا في الإنتاج — وهذا هو الفحص.
    const { data, error } = await createGatewayClient().GET("/api/v1/areas/shapes", {
      params: {
        query: {
          ...(opts.parentId ? { parent_id: opts.parentId } : {}),
          ...(opts.level ? { level: opts.level } : {}),
        },
      },
    });
    if (error || !data) return [];
    const body = data as unknown as {
      features?: {
        properties: Omit<AreaShape, "rings">;
        geometry: { coordinates: number[][][][] };
      }[];
    };
    return (body.features ?? []).map((f) => ({
      ...f.properties,
      rings: f.geometry.coordinates.flat() as [number, number][][],
    }));
  });
}
