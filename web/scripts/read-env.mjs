#!/usr/bin/env node
// قراءةُ البيئة كما يقرؤها Next بالضبط — بمحمِّله هو، لا بمحلِّلٍ يحاكيه.
//
// وسببُ هذا الملف عيبان متتاليان في الفحص: قراءةٌ بـ grep أبقت التعليقَ داخل
// القيمة، ثم محلِّلٌ مكتوبٌ بيد لم يوسّع `${VAR}`. وفي الحالتين صارت الإبرةُ نصّاً
// لا يظهر في أي ناتج، فمرّ فحصُ التسرُّب على تسرُّبٍ قائم. والدرسُ أن محاكاةَ
// dotenv تُعيد السؤال «هل طابقناه هذه المرة؟» عند كل ميزةٍ جديدة — فالمرجعُ هو
// `@next/env`، وهو تبعيةٌ قائمةٌ أصلاً ويستعمله Next نفسه.
// حزمةٌ CommonJS: الاستيرادُ بالافتراضي لا بالاسم.
import nextEnv from "@next/env";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const { loadEnvConfig } = nextEnv;

// مفاتيحُ البيئة قبل التحميل: ما جاء من الصدفة أو من بيئة CI.
const fromProcess = Object.keys(process.env);

const silent = { info() {}, error() {}, warn() {} };

// **الجذرُ من موضع هذا الملف لا من مجلّد العمل.** كان `process.cwd()`، وهو
// يصلح ما دام المنادي في `web/`. وعلى وِندوز يُنادى هذا من صَدَفةٍ يختلف فيها
// مجلّدُ العمل عمّا يظنّه المنادي، فلا يُعثر على `.env.local` ويعود المفتاحُ
// فارغاً — فيقول الفحصُ «غيرُ مضبوط» عن بيئةٍ مضبوطة. وموضعُ الملفِّ ثابتٌ
// بحال: `web/scripts/read-env.mjs`.
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
loadEnvConfig(ROOT, false, silent);

const [mode, argument] = process.argv.slice(2);

if (mode === "--value") {
  process.stdout.write(process.env[argument] ?? "");
} else if (mode === "--keys-matching") {
  const pattern = new RegExp(argument);
  // الاتحادُ مقصود: Next يُدرج ما بالبادئة العامة من بيئة العملية كذلك، وبيئةُ CI
  // تأتي من كتلة `env:` في الوظيفة لا من ملف — وهو أرجحُ موضعٍ يُضاف فيه مفتاح.
  const keys = new Set([...fromProcess, ...Object.keys(process.env)]);
  process.stdout.write([...keys].filter((key) => pattern.test(key)).sort().join("\n"));
} else {
  process.stderr.write("الاستعمال: read-env.mjs --value KEY | --keys-matching REGEX\n");
  process.exit(2);
}
