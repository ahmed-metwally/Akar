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

/** انقطاعُ البوّابة يصير قائمةً فارغة، لا صفحةً ساقطة — كما في `listings.ts`. */
async function orEmpty<T>(call: () => Promise<T[]>): Promise<T[]> {
  try {
    return await call();
  } catch {
    return [];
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
  /** إحداثيّاتُ MultiPolygon مُسطَّحةً إلى حلقات: [حلقة][نقطة] = [lon, lat] */
  rings: [number, number][][];
};

/**
 * حدودُ المحافظات للرسم.
 *
 * **ولا يُرجع إلا المُبسَّط**: الحدُّ الكامل ١٧١ ميجابايت والمُبسَّطُ ٣٪ منه.
 * وحين لا تُحمَّل الهندسةُ بعد تُرجع البوّابةُ مجموعةً فارغة، فتسقط الخريطةُ
 * من الصفحة وتبقى القائمة — تعطُّلٌ ظاهرٌ لا صامت.
 */
export async function fetchAreaShapes(level = 1): Promise<AreaShape[]> {
  return orEmpty(async () => {
    // **عبر العميل المولَّد لا `fetch` بيد**: عنوانُ البوّابة يُعرف في مكانٍ
    // واحدٍ (`client.ts`)، و`check-single-gateway.sh` يحرس ذلك. ونداءٌ مكتوبٌ
    // بيد يفشل في فحصٍ لا في الإنتاج — وهذا هو الفحص.
    const { data, error } = await createGatewayClient().GET("/api/v1/areas/shapes", {
      params: { query: { level } },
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
