#!/usr/bin/env node
// الحمولاتُ المكتوبةُ بيدٍ في `stub-gateway.mjs` في وجه `required` من العقد.
//
// ═══ الثغرةُ التي يسدّها ═══
//
// `check-client-current.sh` يقارن العقدَ بالعميل **المولَّد** منه. وهي مقارنةٌ
// صحيحةٌ لا تكفي: بينهما ملفٌّ ثالثٌ **مكتوبٌ بيد** — حمولةُ البوّابة البديلة —
// وهو الشكلُ الوحيدُ الذي يُقاس عليه `check:ssr`. فإن افترق هو عن العقد، فُحص
// الويبُ في وجه حمولةٍ لا تُشبه ما يصل من البوّابة، **والفحصُ أخضر**.
//
// وقد وقع: بدّل `89b279e` الحقلَ `approx_center` بـ`location` وأعاد توليدَ
// `schema.d.ts`، ولم يَلمس الحمولةَ. فبقي `check:client` أخضرَ عن حقٍّ — العميلُ
// مطابقٌ للعقد — وبقيت الحمولةُ على الاسم القديم، وهو بعينه الافتراقُ الذي
// أخفى قسمَ الخريطة.
//
// ═══ ولمَ المفاتيحُ لا الأنواع ═══
//
// هذا ليس مُصادِقَ مخططات: التحقّقُ من الأنواع والأنماط عملُ البوّابة نفسِها
// وطقمِها. والذي يكسر الواجهةَ صامتاً هو **اسمُ مفتاحٍ** لا شكلُ قيمةٍ —
// فالفحصُ على ما ينكسر.
//
// ═══ وقارئُ العقد يسقط بدل أن يمرّ فارغاً ═══
//
// قراءةُ YAML بلا مكتبة قراءةٌ بالشكل، والشكلُ يتغيّر. **فغيابُ القائمة عطبٌ لا
// فراغ**: فحصٌ لا يجد ما يقيس عليه يقول ذلك ويسقط. ولو مرّ فارغاً لصار حارساً
// لا يحرس شيئاً — وهو أسوأُ من لا حارس، لأنه يُطمئن.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const contractPath = join(here, "..", "..", "contracts", "openapi.yaml");

/**
 * `properties` و`required` لكلِّ مخططٍ تحت `components.schemas`.
 *
 * المخططُ عند أربعِ مسافات، ومفاتيحُه عند ستّ، وأسماءُ خصائصه عند ثمانٍ —
 * فالعمقُ وحدَه يفصل `required` المخطَّط عن `required` خاصيةٍ داخله.
 */
function readSchemas(text) {
  const lines = text.split(/\r?\n/);
  const start = lines.findIndex((l) => l === "  schemas:");
  if (start < 0) throw new Error("لا قسمَ `  schemas:` في العقد — تغيّر شكلُ الملفّ");

  const schemas = new Map();
  let name = null;
  let inProperties = false;
  let inRequired = false;

  for (let i = start + 1; i < lines.length; i++) {
    const line = lines[i];
    if (line === undefined) break;
    // مفتاحٌ عند مسافتين: انتهى قسمُ المخططات (مثل `securitySchemes:`).
    if (/^ {2}\S/.test(line)) break;

    const head = line.match(/^ {4}(\w+):\s*$/);
    if (head) {
      name = head[1];
      schemas.set(name, { properties: new Set(), required: new Set() });
      inProperties = false;
      inRequired = false;
      continue;
    }
    if (!name) continue;

    if (/^ {6}properties:\s*$/.test(line)) { inProperties = true; inRequired = false; continue; }
    if (/^ {6}required:\s*$/.test(line)) { inRequired = true; inProperties = false; continue; }
    // أيُّ مفتاحٍ آخرَ عند ستٍّ يُنهي ما قبله (`type:`، `description:`).
    if (/^ {6}\S/.test(line) && !/^ {6}- /.test(line)) { inProperties = false; inRequired = false; continue; }

    if (inRequired) {
      const item = line.match(/^ {6}- (\S+)\s*$/);
      if (item) schemas.get(name).required.add(item[1]);
      continue;
    }
    if (inProperties) {
      const prop = line.match(/^ {8}(\w+):\s*$/);
      if (prop) schemas.get(name).properties.add(prop[1]);
    }
  }
  return schemas;
}

const schemas = readSchemas(readFileSync(contractPath, "utf8"));
const { FIXTURES } = await import("./stub-gateway.mjs");

if (!Array.isArray(FIXTURES) || FIXTURES.length === 0) {
  console.error("فشل: `stub-gateway.mjs` لا يُصدِّر `FIXTURES` — لا حمولةَ تُفحص.");
  process.exit(1);
}

const problems = [];

for (const { name, schema, value } of FIXTURES) {
  const declared = schemas.get(schema);
  if (!declared) {
    problems.push(`الحمولة ${name}: لا مخطَّطَ باسم «${schema}» في العقد.`);
    continue;
  }
  // قارئٌ وجد المخطَّطَ ولم يجد فيه شيئاً = شكلٌ تغيّر، لا عقدٌ خاوٍ.
  if (declared.required.size === 0 || declared.properties.size === 0) {
    problems.push(
      `«${schema}»: لم أقرأ له properties أو required من العقد — ` +
        `تغيّر شكلُ openapi.yaml، فراجِع readSchemas في هذا الملفّ.`,
    );
    continue;
  }

  const keys = new Set(Object.keys(value));
  for (const field of declared.required) {
    if (!keys.has(field)) {
      problems.push(
        `الحمولة ${name} (${schema}): ينقصها «${field}» والعقدُ يُدرجه في required.`,
      );
    }
  }
  for (const key of keys) {
    if (!declared.properties.has(key)) {
      problems.push(
        `الحمولة ${name} (${schema}): تحمل «${key}» ولا وجودَ له في العقد — ` +
          `حقلٌ مُزال أو اسمٌ قديم.`,
      );
    }
  }
}

if (problems.length > 0) {
  console.error("فشل: حمولةُ البوّابة البديلة تفترق عن العقد.\n");
  for (const problem of problems) console.error(`  · ${problem}`);
  console.error(
    "\nوهذه الحمولةُ هي ما يُقاس عليه `check:ssr`، فافتراقُها يجعل الفحصَ يمرُّ" +
      "\nعلى شكلٍ لا يصل من البوّابة. صحِّحها في web/scripts/stub-gateway.mjs.",
  );
  process.exit(1);
}

const counted = FIXTURES.map((f) => f.name).join("، ");
console.log(`حمولاتُ البوّابة البديلة مطابقةٌ لمفاتيح العقد: ${counted}.`);
