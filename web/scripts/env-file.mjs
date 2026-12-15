// قراءةُ ملفات البيئة كما يقرؤها Next، لا كما يقرؤها grep.
//
// وسببُ وجود هذا الملف عيبٌ حقيقي: قراءةٌ بـ `grep`/`sed` تُبقي التعليقَ في آخر
// السطر داخل القيمة، فتصير الإبرةُ نصّاً لا يظهر في أي ناتج — ويمرّ فحصُ التسرُّب
// على تسرُّبٍ قائم. فالمحلِّلُ هنا مُختبَرٌ بنفسه، لأن بوّابةً تمرّ خطأً أسوأ من
// غياب البوّابة.

/**
 * يحلّل نصَّ ملف بيئة إلى أزواج. يدعم ما يدعمه dotenv:
 * بادئةَ `export`، والاقتباسَ المفرد والمزدوج، والتعليقَ في آخر السطر خارج
 * الاقتباس، والأسطرَ الفارغة وأسطرَ التعليق.
 */
export function parseEnvFile(text) {
  const out = {};
  for (const rawLine of text.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (line === "" || line.startsWith("#")) continue;

    const withoutExport = line.startsWith("export ")
      ? line.slice("export ".length).trimStart()
      : line;

    const eq = withoutExport.indexOf("=");
    if (eq <= 0) continue;

    const key = withoutExport.slice(0, eq).trim();
    if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(key)) continue;

    let rest = withoutExport.slice(eq + 1).trim();
    let value;

    const quote = rest[0];
    if (quote === '"' || quote === "'") {
      const end = rest.indexOf(quote, 1);
      if (end === -1) {
        // اقتباسٌ غير مغلق: نأخذ ما بعده كما هو، بلا تعليقٍ يُقتطع.
        value = rest.slice(1);
      } else {
        value = rest.slice(1, end);
      }
    } else {
      // التعليقُ في آخر السطر خارج الاقتباس يُقتطع — وهو موضعُ العيب الذي أوجد هذا الملف.
      const hash = rest.indexOf("#");
      value = (hash === -1 ? rest : rest.slice(0, hash)).trim();
    }

    out[key] = value;
  }
  return out;
}

/** ترتيبُ الملفات كما يقرؤها Next في الإنتاج: الأوّلُ يفوز. */
export const ENV_FILES = [
  ".env.production.local",
  ".env.local",
  ".env.production",
  ".env",
];

export function collectEnv(readFile, files = ENV_FILES) {
  const merged = {};
  for (const file of files) {
    const text = readFile(file);
    if (text === null) continue;
    const parsed = parseEnvFile(text);
    for (const [key, value] of Object.entries(parsed)) {
      if (!(key in merged)) merged[key] = value;
    }
  }
  return merged;
}
