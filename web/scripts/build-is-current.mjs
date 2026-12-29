#!/usr/bin/env node
// هل بناءُ الويب القائمُ على القرص أحدثُ من العقد؟
//
// ═══ العطبُ الذي وُضع له ═══
//
// الخدماتُ تعمل بـ`StatReloader` فتلحق أيَّ تعديلٍ فوراً، **وبناءُ الويب جامد**.
// فحين بدّل إيداعُ `89b279e` الحقلَ `approx_center` بـ`location` في العقد، مشت
// الخدماتُ وبقي بناءُ الويب القديمُ مكانَه يُخدَم — فاختفى قسمُ الخريطة بلا خطأ.
//
// ═══ ولمَ ملفٌّ واحدٌ لا شرطان ═══
//
// القاعدةُ واحدة، والمُشغِّلان اثنان: `dev.ps1` على وِندوز، و`npm start` على
// لينكس. وكتابتُها مرتين — بوَرشيلاً وصَدَفةً — تجعل تصحيحَ أحدِهما يترك الآخر،
// وهو بعينه نوعُ الافتراق الذي يحرسه هذا الملف. فالحكمُ هنا، والعرضُ هناك.
//
// ═══ ولمَ تحذيرٌ لا إيقاف ═══
//
// البناءُ القديمُ ليس خطأً بذاته: `.\dev.ps1 -Prod` يبني من جديدٍ قبل أن يُشغّل،
// و`next dev` يُصرِّف عند الطلب. والمُهلِكُ هو أن يُخدَم بناءٌ قديمٌ **ولا يُقال**.
// فنقول، ولا نمنع: `exit 0` دائماً.
//
//   node scripts/build-is-current.mjs             ⇐ كلمةُ الحكم على stdout، والبيانُ على stderr
//   node scripts/build-is-current.mjs --quiet     ⇐ البيانُ وحدَه، بلا كلمةِ حكم
//
// الأحكام: `stale` · `fresh` · `no-build` · `no-contract`
//
// **و`--quiet` لا `>/dev/null`**: `npm` يُشغّل سكربتاتِه بـ`cmd.exe` على وِندوز،
// وهناك لا وجودَ لـ`/dev/null` — فخطّافٌ مكتوبٌ بتحويلٍ يونكسيٍّ يُسقط `npm start`
// على المنصّة التي كُتب لها هذا الحارسُ أصلاً.
import { statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = dirname(dirname(fileURLToPath(import.meta.url)));
const contract = join(web, "..", "contracts", "openapi.yaml");
// **و`BUILD_ID` لا `.next` نفسُه**: المجلدُ يُلمَس عند كلِّ تصريفٍ عند الطلب في
// خادم التطوير، فتاريخُه يقول «جديد» عن بناءٍ لم يُعَد. و`BUILD_ID` لا يُكتب
// إلا عند `next build` تامّ — فهو تاريخُ البناء لا تاريخُ آخرِ لمسة.
const buildId = join(web, ".next", "BUILD_ID");

const mtime = (path) => {
  try {
    return statSync(path).mtimeMs;
  } catch {
    return null;
  }
};

const contractAt = mtime(contract);
const buildAt = mtime(buildId);

let verdict;
if (contractAt === null) {
  verdict = "no-contract";
  process.stderr.write(`لا عقدَ على ${contract} — لا حكمَ على البناء.\n`);
} else if (buildAt === null) {
  // لا بناءَ إنتاجيٌّ على القرص: لا شيءَ قديمٌ يُخدَم.
  verdict = "no-build";
} else if (contractAt > buildAt) {
  verdict = "stale";
  const minutes = Math.round((contractAt - buildAt) / 60000);
  process.stderr.write(
    `\n⚠  بناءُ الويب أقدمُ من العقد بـ${minutes} دقيقة.\n` +
      "   contracts/openapi.yaml تغيّر بعد آخرِ next build.\n" +
      `   والخدماتُ تلحق العقدَ فوراً (StatReloader) والبناءُ لا يلحقه — فما يُخدَم\n` +
      `   قد يقرأ أسماءَ حقولٍ لم تعُد تُرسَل، ويختفي قسمٌ من الصفحة بلا خطأ.\n` +
      `   أعِد البناءَ، وأعِد توليدَ العميل:  npm run generate:client\n\n`,
  );
} else {
  verdict = "fresh";
}

if (!process.argv.includes("--quiet")) process.stdout.write(`${verdict}\n`);
