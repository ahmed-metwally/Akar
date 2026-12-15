#!/usr/bin/env node
// يستخرج النصَّ المرئيَّ من صفحةٍ مُسلَّمة: بلا وسوم ولا سكربت ولا أنماط.
//
// وسببُه عيبٌ حقيقي: فحصُ أسماء الخدمات الداخلية على الـ HTML الخام يفشل على اسمِ
// صِنفٍ في CSS أو على `data-testid`، وهي لا تكشف شيئاً لأحد. فالمقصودُ النسخةُ
// التي يقرؤها الإنسان ويفهرسها المحرّك، لا المَحارف التي تحملها.
import { readFileSync } from "node:fs";

const html = readFileSync(process.argv[2], "utf8");

const text = html
  .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, " ")
  .replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, " ")
  .replace(/<!--[\s\S]*?-->/g, " ")
  .replace(/<[^>]+>/g, " ")
  .replace(/&nbsp;/g, " ")
  .replace(/\s+/g, " ")
  .trim();

process.stdout.write(text);
