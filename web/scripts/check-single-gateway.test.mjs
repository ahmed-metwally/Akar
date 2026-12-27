import { execFileSync } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync, rmSync, cpSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

const here = dirname(fileURLToPath(import.meta.url));
let root;

/** يُنشئ جذراً مُصطنَعاً فيه نسخةٌ من الحارس، فيُختبَر الحارسُ لا الشجرةُ الحقيقية. */
beforeEach(() => {
  root = mkdtempSync(join(tmpdir(), "gateway-guard-"));
  mkdirSync(join(root, "src", "components"), { recursive: true });
  mkdirSync(join(root, "scripts"), { recursive: true });
  cpSync(join(here, "check-single-gateway.sh"), join(root, "scripts", "check-single-gateway.sh"));
});
afterEach(() => rmSync(root, { recursive: true, force: true }));

const put = (name, body) => writeFileSync(join(root, "src", "components", name), body);

/** يُرجع true إن مرّ الحارسُ أخضر. */
const guard = () => {
  try {
    execFileSync("bash", [join(root, "scripts", "check-single-gateway.sh"), root], {
      stdio: "pipe",
    });
    return true;
  } catch {
    return false;
  }
};

describe("check-single-gateway", () => {
  // الاختبارُ السلبيُّ أولاً: حارسٌ لا يَرصد لا قيمةَ له، ولو مرّ أخضر.
  it("يرصد عنوانَ بوّابةٍ مكتوباً في href — وهذا ما يجعل تمريرَ الإسناد آمناً", () => {
    put("Bad.tsx", '<a href="https://api.melk.eg/v1/listings">الإعلانات</a>');
    expect(guard()).toBe(false);
  });

  it("يرصد نداءً إلى المضيف المعلَن نفسِه — فالإعلانُ للعرض لا للنداء", () => {
    put("Bad.tsx", 'const r = await fetch("https://s2maps.eu/api");');
    expect(guard()).toBe(false);
  });

  it("يرصد مضيفاً يبدأ بالمعلَن ويزيد عليه — s2maps.eu.evil.com ليس s2maps.eu", () => {
    put("Bad.tsx", '<a href="https://s2maps.eu.evil.com/x">خدعة</a>');
    expect(guard()).toBe(false);
  });

  it("ولا يرصد إسنادَ الصور الواجبَ بـCC BY 4.0 — حذفُه مخالفةُ رخصة", () => {
    put("Ok.tsx", '<a className="text-faint underline" href="https://s2maps.eu">Sentinel-2 cloudless</a>');
    expect(guard()).toBe(true);
  });
});
