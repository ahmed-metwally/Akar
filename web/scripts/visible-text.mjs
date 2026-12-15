#!/usr/bin/env node
// يستخرج النصَّ الذي يقرؤه الإنسان ويفهرسه المحرّك من صفحةٍ مُسلَّمة.
//
// وهو موضعُ عيبين متقابلين: الفحصُ على الـ HTML الخام يفشل على اسمِ صِنفٍ في CSS
// وهو لا يكشف شيئاً لأحد؛ وتجريدُ الوسوم كلِّها يُسقط `alt` و`title` و`aria-label`
// ووصفَ الصفحة — وهي بالضبط السطوحُ التي تقوم عليها حجّةُ الفهرسة في MELK-0029.
// فالمأخوذُ هنا: النصُّ بين الوسوم، **ومعه قيمُ السمات التي يراها المستخدم**.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const USER_VISIBLE_ATTRIBUTES = ["alt", "title", "aria-label", "placeholder"];

export function visibleText(html) {
  const withoutCode = html
    .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, " ")
    .replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, " ")
    .replace(/<!--[\s\S]*?-->/g, " ");

  const parts = [];

  // وصفُ الصفحة: نصٌّ يُفهرَس وإن لم يُعرض.
  for (const match of withoutCode.matchAll(
    /<meta\b[^>]*\bname=["'](?:description|og:description)["'][^>]*>/gi,
  )) {
    const content = /\bcontent=["']([^"']*)["']/i.exec(match[0]);
    if (content) parts.push(content[1]);
  }

  for (const attribute of USER_VISIBLE_ATTRIBUTES) {
    const pattern = new RegExp(`\\b${attribute}=["']([^"']*)["']`, "gi");
    for (const match of withoutCode.matchAll(pattern)) parts.push(match[1]);
  }

  parts.push(withoutCode.replace(/<[^>]+>/g, " "));

  return parts
    .join(" ")
    .replace(/&nbsp;/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

const invokedDirectly =
  process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href;

if (invokedDirectly) {
  process.stdout.write(visibleText(readFileSync(process.argv[2], "utf8")));
}
