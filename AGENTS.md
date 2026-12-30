# عقارات — Agent Instructions

> **اقرأ `docs/STATUS.md` أولاً.** فيه أين يقف العمل اليوم: ما نزل `main`، وأرقامُ الهجرات
> المحجوزة، وما ينتظر على الفروع، **والمصائدُ البيئيةُ التي كلّفت ساعاتٍ حين لم تكن مكتوبة**.
> ويُحدَّث بعد كلِّ دفعة.

## Agent skills

### Issue tracker

Both local markdown and GitHub Issues, split by one rule: **text lives in the repo, state lives
on GitHub.** Spec and long ticket bodies under `.scratch/<feature-slug>/` (tracked in git, not
ignored); status, assignment, dependencies and discussion in GitHub Issues via `gh`. No file
records a status. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical roles, each label string equal to its name. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` at the repo root and **`docs/adr/melk/` — the live decision set
(MELK-0001–0051 and 0056–0057; 0052–0055 wait on #279)**. `docs/adr/` itself holds the **superseded** November series, kept for the
record only: every file there is marked `superseded` or carries a scoped supersession notice, and
nothing is built on it. Cite the live set as `MELK-NNNN` and the old one as `ADR-NNNN`. See
`docs/agents/domain.md`.

## Onboarding

Skills are pinned in `skills-lock.json` and deliberately not committed (`.claude/skills/` is gitignored).
After cloning, restore the exact pinned versions:

```
npx skills install
```

This gives every developer on the team the same commit of each skill. Run `npx skills update` only
by agreement, and commit the resulting `skills-lock.json` change.

## جلساتٌ متوازية على نفس المستودع

أكثرُ من جلسةٍ تعمل على هذا المستودع في الوقت نفسه، ولا ترى إحداها الأخرى.
وقد وقع فعلاً أن نفّذت جلستان التذكرتين `29` و`107` كلتيهما — وكُتبت هجرتان
بنفس الرقم في سلسلة `catalog` تنقلان نفس الجدول، فكانت الثانيةُ ستُسقط
`db/apply.sh` من أول هجرة عند أول دمج.

**قبل كتابة سطرٍ واحد من تنفيذِ تذكرة:**

1. **اقرأ حالةَ الجهاز لا حالةَ GitHub وحدها**: `git log --oneline origin/main..HEAD`
   و`git status`. إيداعٌ غيرُ مدفوعٍ أو شجرةُ عملٍ معدَّلة تعني جلسةً أخرى تعمل
   الآن — وGitHub لا يُظهر منها شيئاً.
2. **وأعلِن نيّتك على التذكرة** بتعليقٍ قبل البدء (`gh api repos/{owner}/{repo}/issues/{n}/comments`).
   التعليقُ أرخصُ من دمجٍ متصادم.
3. **وكلُّ رقمٍ متسلسلٍ يُحجز بالتعليق، لا رقمُ الهجرة وحده**: سلسلةُ كل خدمة
   تُطبَّق بالبادئة الرقمية، فملفان بنفس الرقم عطبٌ لا تضارب نصوص — ولا يظهر إلا
   وقت التطبيق.

   **ويسري على أرقام القرارات كما يسري على الهجرات.** وقع هذا ثلاث مرات في جلسةٍ
   واحدة: `catalog/0005` مع تذكرة القرى · ثم `catalog/0006` مع تذكرة التابع ·
   وMELK-0032 ثم MELK-0034. وتصادمُ القرارات أسوأُ من تصادم الهجرات: الهجرةُ تسقط
   عند التطبيق بصوت، أما قراران بنفس الرقم فلا يسقط بهما شيء — ويبقيان حتى يُحيل
   أحدٌ إلى «MELK-0032» فيجد قرارين، أو يَقرأ أحدَهما ظانّاً أنه الآخر.

   **وحين يقع التصادمُ ينتقل الأحدثُ فتحاً للرقم لا الأسبق**، ولو كان الأسبقُ
   غيرَ مدموج: نقلُ رقمٍ في فرعٍ تعمل عليه جلسةٌ أخرى يعني فرقاً تراه بلا سبب.

   **وينتقل الأسبقُ إذا كان المتأخِّرُ قد انتشر بأضعافٍ** — تُعَدُّ الإحالاتُ إلى
   الرقم في الجانبين، وينتقل الأرخص. **فالحجزُ وُضع ليمنع الالتباس لا ليُكلِّف أغلى
   الجانبين**، والأسبقيةُ فاصلٌ اختير حين كانت الكلفةُ متساوية، لا غايةٌ في نفسها.
   **ويُعَدّ بـ`grep` لا بالتقدير**، وتدخل في العدّ الوثائقُ والتذاكرُ المدموجة
   والمكتبةُ المزامَنة.

   **وقع هذا أولَ مرةٍ في ٢٥ ديسمبر ٢٠٢٦**: `0042` و`0043` فتحهما فرعان غيرُ
   مدموجين (`feat/34-building-entity` ١٧:٤٣ · `feat/37-event-transport` ١٨:١٦)،
   وفتحتهما وثائقُ المشروع بعدهما بثلاث ساعاتٍ ونصف — **وبلغت إحالاتُ الوثائق ١٢٤
   مقابل واحدةٍ على الفرعين**. **فانتقل الفرعان إلى `0047` و`0048`**، والبندُ أعلاه
   كُتب بهذه الحالة لا بها استُثنيت: **القاعدةُ كانت ناقصةً لا مُخالَفة.**

**وفرعٌ باسمٍ واحدٍ لجلستين أسوأُ من فرعين**: `feat/web-client-shell` كان محلياً
عند جلسةٍ وبعيداً عند أخرى بمحتوىً مختلف، فصار `git pull` يدمج عملاً أجنبياً في
عملٍ قيد التنفيذ. سَمِّ الفرعَ برقم التذكرة (`feat/107-...`) لا بموضوعها.

**وإن وجدتَ عملاً مُكرَّراً**: الأسبقُ إيداعاً والأوسعُ تكاملاً هو الباقي، ويُسقَط
الآخرُ كاملاً — ملفُّه واختبارُه وما خفّفه في فحصٍ قائم. التخفيفُ خاصةً: فحصٌ
وُسِّع ليقبل حلّاً سقط يُخفي بعده عطباً حقيقياً.
