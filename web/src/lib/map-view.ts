/**
 * موضعُ الخريطة في الرابط (`?v=lat,lng,zoom`) — تذكرة 281.
 *
 * **في وحدةٍ عاديةٍ لا في مكوّن الخريطة**: المكوّنُ للمتصفح وحدَه (`"use client"`)،
 * وصفحةُ الخريطة تقرأ الموضعَ على الخادم — والخادمُ لا ينادي دالّةً من وحدةِ متصفح.
 */
export type MapView = { lat: number; lng: number; zoom: number };

/** `?v=lat,lng,zoom` — خمسُ منازلَ عشريةٍ تكفي متراً، وأكثرُ منها طولٌ بلا فائدة. */
export function formatView(center: { lat: number; lng: number }, zoom: number) {
  return `${center.lat.toFixed(5)},${center.lng.toFixed(5)},${zoom}`;
}

/** يقرأ `?v=` ويرفض ما خرج عن مصر ونطاقِ التكبير — رابطٌ مكتوبٌ بيدٍ لا يكسر الخريطة. */
export function parseView(raw: string | undefined | null): MapView | null {
  if (!raw) return null;
  const [lat, lng, zoom] = raw.split(",").map(Number);
  if (![lat, lng, zoom].every((n) => Number.isFinite(n))) return null;
  if (lat! < 21 || lat! > 32.5 || lng! < 24 || lng! > 37.5) return null;
  if (zoom! < 5 || zoom! > 19) return null;
  return { lat: lat!, lng: lng!, zoom: Math.round(zoom!) };
}

