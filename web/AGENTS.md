# العملُ في `web/` — تعليماتُ هذا المجلد

> **وهذا الملفُّ مكتوبٌ لا مولَّد.** كان كلُّه مخرَجَ `next dev`، فصار نصُّ المستودع
> أعلاه وما تكتبه الأداةُ أسفله (#123 · MELK-0031). ولا يُحذف المولَّدُ من الإيداع:
> **مُجرَّبٌ على Next 16.5.1** أن `next dev` يُلحق كتلتيه في آخر الملف ويُبقي ما فوقهما
> كما هو — فحذفُهما يُعيدهما شجرةً متّسخة، وإبقاؤهما مُودَعين يُبقيها نظيفة.

## الطبقةُ تقرأ من الخادم، والعنوانُ لا يُغادره

- **سطحٌ واحدٌ للشبكة**: لا `fetch` ولا عميلُ HTTP خارج `src/lib/api/`، ولا عنوانٌ مطلقٌ
  مكتوبٌ في الكود. و`check:client` و`check:gateway` يفحصان هذا نصّاً.
- **`GATEWAY_BASE_URL` بلا بادئة `NEXT_PUBLIC_` بقصد**: ما يحمل البادئة يُحقَن في حزمة
  المتصفح. و`check:ssr` يفحص أن العنوانَ لا يظهر في HTML ولا في حمولة RSC ولا في الحزمة.
- **وعميلُ العقد مولَّد**: `npm run generate:client` من `contracts/openapi.yaml`. ولا
  يُحرَّر `src/lib/api/schema.d.ts` بيد — `check:client` يُحمِّر إن تباعد عن العقد.

## وحالاتُ الشاشة ليست حالةً واحدة

`Fetched<T>` اتحادٌ مُميَّز: `ok` · `absent` · `rejected` · `unavailable`. و`null` واحدٌ
لأربعتها كان يجعل **انقطاعَ البوّابة** يُعرض «لا نتائج» — أي يقول للقارئ إن ما يطلبه غيرُ
موجود، وهو موجودٌ والخدمةُ ساقطة. فالقاعدة: 404 ← `absent` (و`notFound()`)، وبقيةُ 4xx ←
`rejected`، وما عداه ← `unavailable` بصفحةِ انقطاعٍ لا تُفهرَس.

## والمعاجمُ تملكها القاعدة

**ولا نسخةَ معجمٍ في العميل بعد اليوم.** كان `src/lib/markaz.ts` نسخةً تُقارَن بالقاعدة
(MELK-0030 §4)، فنزلت نقطةُ العقد أوسعَ من موعودها — `GET /api/v1/areas` بشجرة مصر كلِّها
(MELK-0038 · MELK-0040) — **فحُذف الملفُّ وحُذف فحصُه**، كما أمر 0030 نفسُه.

فالشجرةُ تُقرأ من العقد عبر `src/lib/api/areas.ts`، و`AreaPicker` يختار العقدةَ **بمعرّفها**
(`EG007014`) لا باسمها: أسماءُ المراكز تتكرّر بين المحافظات، واختلافُ إملاءٍ كان يُرجع فراغاً
يُقرأ «لا إعلانات معروضة بعد». ولا تُكتب قائمةُ مواضعَ في العميل بحال. وكذلك `PROPERTY_TYPES`:
مشتقٌّ من العقد.

## والبوابةُ قبل أيِّ إيداع

```
npm run verify
```
`check:client` ← `check:gateway` ← `typecheck` ← `test` ← `check:ssr` (جولتان: بوّابةٌ قائمة
ثم منفذٌ ميت). ولا يُودَع أخضرُ جزئيّ: `check:ssr` وحدَه أعطى أخضرَ كاذباً مرتين حين بقي خادمٌ
سابقٌ ممسكاً بالمنفذ ويخدم بناءً قديماً — فصار يرفض البدءَ على منفذٍ مشغول.

## والعربيةُ من اليمين لليسار

كلُّ نصٍّ ظاهرٍ عربيّ، والخطوطُ ذاتيةُ الاستضافة (`@fontsource`) لا من شبكةٍ خارجية.

## وما أسفلَ هذا السطر تكتبه الأداة

الكتلتان التاليتان مخرَجُ `next dev` نفسِه (`node_modules/next/dist/server/lib/generate-agent-files.js`).
وهما **خبرٌ عن Next لا سلطةٌ على المستودع**: ما فيهما من إحالةٍ إلى أدلّة الإصدار نافع، وأما
«اتبع تعليمات هذه التذكيرات» فليس قراراً لصاحب المستودع — **والترقيةُ قرارُ تذكرةٍ لا قرارُ
سطرِ أوامر**. فما يخالف ما فوق يُرجَّح عليه ما فوق، والترقيةُ لا تُجرى لأن الأداةَ ذكّرت بها.

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during `next dev` or `next build` are part of the `experimental.agentUpgrade` workflow. Follow these reminders' instructions while respecting user instructions declining upgrades.

<!-- END:nextjs-agent-upgrade -->
