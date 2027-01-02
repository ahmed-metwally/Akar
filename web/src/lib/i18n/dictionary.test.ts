import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { EN } from "./dictionary";
import { localHref, switchHref } from "./locale";
import { translate } from "./translate";

/** كلُّ نصٍّ حرفيٍّ يمرّ على `t("…")` في الواجهة. */
function translatedLiterals(): { key: string; file: string }[] {
  const found: { key: string; file: string }[] = [];
  const walk = (dir: string) => {
    for (const name of readdirSync(dir)) {
      const path = join(dir, name);
      if (statSync(path).isDirectory()) walk(path);
      else if (/\.tsx?$/.test(name) && !/\.test\./.test(name)) {
        const src = readFileSync(path, "utf8");
        for (const m of src.matchAll(/\bt\(\s*"((?:[^"\\]|\\.)*)"/g)) {
          found.push({ key: JSON.parse(`"${m[1]}"`), file: path });
        }
      }
    }
  };
  walk(join(__dirname, "..", ".."));
  return found;
}

describe("القاموس الإنجليزي (MELK-0058)", () => {
  it("كل نص يمر على t() له ترجمة إنجليزية — لا عربي يتسرب إلى /en", () => {
    const missing = translatedLiterals()
      .filter(({ key }) => /[\u0600-\u06FF]/.test(key) && !(key in EN))
      .map(({ key, file }) => `${file}: ${key}`);
    expect([...new Set(missing)]).toEqual([]);
  });

  it("والترجمة لا تحمل حرفا عربيا", () => {
    const arabic = Object.entries(EN).filter(([, en]) => /[\u0600-\u06FF]/.test(en));
    expect(arabic).toEqual([]);
  });

  it("و{n} يملأ في اللغتين", () => {
    expect(translate("ar", "{n} إعلان", { n: 3 })).toBe("3 إعلان");
  });
});

describe("روابط اللغة", () => {
  it("الرابط الداخلي يأخذ /en في الإنجليزية ويبقى في العربية", () => {
    expect(localHref("ar", "/map")).toBe("/map");
    expect(localHref("en", "/map")).toBe("/en/map");
    expect(localHref("en", "/")).toBe("/en");
    expect(localHref("en", "/api/x")).toBe("/api/x");
    expect(localHref("en", "tel:+20")).toBe("tel:+20");
  });

  it("والمبدل ينقل الصفحة نفسها مع بحثها", () => {
    expect(switchHref("/map?area=EG07", "en")).toBe("/en/map?area=EG07");
    expect(switchHref("/en/map?area=EG07", "ar")).toBe("/map?area=EG07");
    expect(switchHref("/en", "ar")).toBe("/");
    expect(switchHref("/", "en")).toBe("/en");
  });
});
