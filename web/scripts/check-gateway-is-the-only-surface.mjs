// **البوابةُ هي السطحُ الوحيد** (MELK-0029 · ADR 0014): لا نداءَ من هذا
// التطبيق إلى خدمةٍ خلفها، ولا نداءَ شبكيٍّ خارج وحدة العميل.
//
// ونداءٌ مكتوبٌ بيد يُصرَّف ويعمل في التطوير ويكسر الحدَّ في الإنتاج — فيفشل
// هنا لا هناك.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

const CLIENT = "src/api/gateway.ts";
const ROOTS = ["app", "src"];

// أسماءُ الخدمات التسع: أيُّ واحدٍ منها في عنوانٍ داخل كود العميل يعني نداءً
// يتجاوز البوابة.
const SERVICES = [
  "identity", "verification", "catalog", "listings", "payments",
  "messaging", "discovery", "moderation", "analytics",
];

let problems = [];

function walk(dir) {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) {
      walk(path);
      continue;
    }
    if (!/\.(ts|tsx|js|jsx|mjs)$/.test(path)) continue;
    const text = readFileSync(path, "utf8");

    if (path !== CLIENT) {
      // `fetch(` و`XMLHttpRequest` و`axios` — أيُّ اتصالٍ خارج وحدة العميل
      for (const pattern of [/\bfetch\s*\(/, /XMLHttpRequest/, /\baxios\b/]) {
        if (pattern.test(text)) {
          problems.push(`${path}: اتصالٌ شبكيٌّ خارج ${CLIENT}`);
        }
      }
      if (/openapi-fetch/.test(text)) {
        problems.push(`${path}: عميلُ العقد يُنشأ خارج ${CLIENT}`);
      }
    }

    for (const service of SERVICES) {
      if (new RegExp(`https?://[^"'\\s]*${service}`).test(text)) {
        problems.push(`${path}: عنوانُ خدمةٍ خلف البوابة (${service})`);
      }
    }
  }
}

for (const root of ROOTS) walk(root);

// والوحدةُ نفسُها خادمٌ فقط: `server-only` يجعل استيرادَها من مكوّن عميل
// خطأَ تصريفٍ لا عطباً وقت التشغيل.
if (!/^import "server-only";$/m.test(readFileSync(CLIENT, "utf8"))) {
  problems.push(`${CLIENT}: بلا \`import "server-only"\``);
}

if (problems.length) {
  console.error("\nحدُّ البوابة مخروق:\n" + problems.map((p) => "  - " + p).join("\n") + "\n");
  process.exit(1);
}
console.log("  PASS  لا نداءَ شبكيٍّ خارج وحدة العميل، ولا عنوانَ خدمةٍ خلف البوابة");
