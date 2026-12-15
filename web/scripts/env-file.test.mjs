import { describe, expect, it } from "vitest";
import { collectEnv, parseEnvFile } from "./env-file.mjs";

describe("parseEnvFile", () => {
  it("يقتطع التعليقَ في آخر السطر — وهو العيب الذي أوجد هذا المحلِّل", () => {
    const parsed = parseEnvFile(
      "GATEWAY_BASE_URL=http://gateway.internal:8000 # السطحُ الوحيد\n",
    );
    expect(parsed.GATEWAY_BASE_URL).toBe("http://gateway.internal:8000");
  });

  it("يقبل بادئةَ export", () => {
    expect(parseEnvFile("export GATEWAY_BASE_URL=http://x:1\n").GATEWAY_BASE_URL).toBe(
      "http://x:1",
    );
  });

  it("ينزع الاقتباسَ ويُبقي ما بداخله على حاله", () => {
    expect(parseEnvFile('A="http://x:1 # ليس تعليقاً"\n').A).toBe(
      "http://x:1 # ليس تعليقاً",
    );
    expect(parseEnvFile("B='http://y:2'\n").B).toBe("http://y:2");
  });

  it("يتجاهل الفارغَ والتعليقَ والمفاتيحَ غير الصالحة", () => {
    const parsed = parseEnvFile("\n# تعليق\n=لا مفتاح\n9BAD=x\nGOOD=1\n");
    expect(Object.keys(parsed)).toEqual(["GOOD"]);
  });

  it("يُبقي المساواةَ داخل القيمة", () => {
    expect(parseEnvFile("TOKEN=a=b=c\n").TOKEN).toBe("a=b=c");
  });
});

describe("collectEnv", () => {
  it("الأوّلُ في الترتيب يفوز، كما يقرأ Next", () => {
    const files = {
      ".env.local": "GATEWAY_BASE_URL=http://local:1\n",
      ".env": "GATEWAY_BASE_URL=http://base:2\nONLY_IN_BASE=yes\n",
    };
    const merged = collectEnv((f) => files[f] ?? null);
    expect(merged.GATEWAY_BASE_URL).toBe("http://local:1");
    expect(merged.ONLY_IN_BASE).toBe("yes");
  });
});
