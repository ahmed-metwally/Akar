// **يُختبر على الناتج لا على الإعداد**: يبني، ويشغّل، ويسحب HTML الصفحة،
// ويفحص ما فيه. إعدادٌ يقول «من الخادم» لا يُثبت أن النصَّ في HTML.
//
// ومحتوىً يُركَّب في `useEffect` أو يُستورَد بـ`ssr: false` يختفي من HTML
// ويظهر في المتصفح — فتعمل الصفحةُ للعين وتبقى فارغةً لمحرّك البحث. وهذا
// بالضبط ما يُسقط فائدةَ اختيار الويب أولاً (MELK-0029)، ولا يكسر شيئاً
// ظاهراً. فالفحصُ على HTML المُرسَل وحده.
import { spawn } from "node:child_process";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

const PORT = process.env.SSR_CHECK_PORT ?? "3123";
const URL_ = `http://127.0.0.1:${PORT}/`;

let ok = 0;
let fail = 0;
function check(name, cond, extra = "") {
  if (cond) {
    ok += 1;
    console.log(`  PASS  ${name}`);
  } else {
    fail += 1;
    console.log(`  FAIL  ${name} ${extra}`);
  }
}

// **ولا يبدأ على منفذٍ مشغول.** خادمٌ باقٍ من جولةٍ سابقة يُجيب بالبناء
// القديم، فيمرّ الفحصُ على ناتجٍ ليس هو الناتج — جُرِّب، فمرّت طفرةٌ كان
// يجب أن تُحمِّره. فالانشغالُ عطبٌ يُعلَن لا يُتجاوز.
try {
  await fetch(URL_, { signal: AbortSignal.timeout(1500) });
  console.error(`\nالمنفذ ${PORT} مشغول — أوقِف ما عليه أولاً.\n`);
  process.exit(1);
} catch {
  /* لا أحد على المنفذ: وهو المطلوب */
}

// ومجموعةُ عمليات: `next start` يُشغّل خادماً ابناً، وقتلُ الغلاف وحده يتركه
// حيّاً على المنفذ — وهو أصلُ العطب أعلاه.
const server = spawn("npx", ["next", "start", "-p", PORT], {
  stdio: ["ignore", "pipe", "pipe"],
  detached: true,
  env: { ...process.env, GATEWAY_BASE_URL: "http://127.0.0.1:59999" },
});

async function waitForServer() {
  for (let i = 0; i < 60; i += 1) {
    try {
      const res = await fetch(URL_);
      if (res.ok) return res;
    } catch {
      /* لم يُفتح المنفذ بعد */
    }
    await new Promise((r) => setTimeout(r, 500));
  }
  throw new Error("الخادمُ لم يستجب خلال 30 ثانية");
}

try {
  const res = await waitForServer();
  const html = await res.text();

  // المحتوى في HTML نفسِه: لا يُرسَم بـJS بعد التحميل.
  //
  // ونصُّ **الجسم** لا العنوان: `<title>` يأتي من `metadata` ويبقى في HTML
  // ولو صار كلُّ المحتوى يُركَّب في المتصفح — فالفحصُ عليه وحده يمرّ على
  // صفحةٍ فارغة. جُرِّب: نقلُ المحتوى إلى `useEffect` أبقى فحصَ العنوان أخضر.
  const body = html.slice(html.indexOf("<body"));
  check("نصُّ الجسم في HTML المُرسَل", body.includes("بلا وسيط، وبسعرٍ يراه"));
  check("وعناوينُ أقسامه كذلك", body.includes("هيكلُ التطبيق وعميلُ العقد"));
  check("و`<title>` من بيانات الصفحة", html.includes("<title>"));
  check("والاتجاهُ من اليمين لليسار على عنصر الجذر", /<html[^>]+dir="rtl"/.test(html));
  check("ولغةُ المستند عربية", /<html[^>]+lang="ar"/.test(html));

  // ولا عنوانَ البوابة فيما يصل المتصفح — لا في HTML ولا في حِملِ الترطيب
  check("ولا عنوانَ البوابة في HTML المُرسَل", !html.includes("59999"));

  // ولا في حزمة العميل
  const chunks = [];
  const walk = (dir) => {
    for (const name of readdirSync(dir)) {
      const p = join(dir, name);
      if (statSync(p).isDirectory()) walk(p);
      else if (p.endsWith(".js")) chunks.push(p);
    }
  };
  walk(".next/static");
  const leaked = chunks.filter((p) =>
    readFileSync(p, "utf8").includes("59999"),
  );
  check(
    "ولا عنوانَ البوابة في أي حزمةٍ تصل المتصفح",
    leaked.length === 0,
    leaked.join(", "),
  );
  check("والحزمُ المفحوصة ليست صفراً", chunks.length > 0, String(chunks.length));
} finally {
  try {
    process.kill(-server.pid, "SIGTERM");
  } catch {
    server.kill("SIGTERM");
  }
}

console.log(`\nنجح ${ok} · فشل ${fail}`);
process.exit(fail ? 1 : 0);
