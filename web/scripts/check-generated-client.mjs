// يفشل حين يفترق `src/api/schema.d.ts` عن `contracts/openapi.yaml`.
//
// ولمَ فحصٌ لا ثقة: عميلٌ مولَّدٌ من عقدٍ قديم **يُصرَّف بلا شكوى** ويكسر شاشةً
// في يد مستخدم. والتوليدُ خطوةٌ تُعاد لا ملفٌّ يُحرَّر، فالفحصُ هو ما يجعل
// ذلك صحيحاً بدل أن يكون نيّة.
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const committed = "src/api/schema.d.ts";
const tmp = mkdtempSync(join(tmpdir(), "melk-client-"));
const fresh = join(tmp, "schema.d.ts");

try {
  try {
    execFileSync(
      "npx",
      ["openapi-typescript", "../contracts/openapi.yaml", "-o", fresh],
      { stdio: ["ignore", "ignore", "inherit"] },
    );
  } catch {
    // عقدٌ لا يُولَّد منه عطبٌ في العقد نفسه: يُقال كذلك، لا بأثرِ تتبُّعٍ من Node.
    console.error("\nلم يُولَّد العميل من contracts/openapi.yaml — راجع العقد.\n");
    process.exit(1);
  }

  const a = readFileSync(committed, "utf8");
  const b = readFileSync(fresh, "utf8");

  if (a !== b) {
    console.error(
      "\nالعميلُ المولَّد يفترق عن العقد المودع.\n" +
        "أعِد التوليد وأودِع الناتج:\n\n" +
        "    npm --prefix web run generate:client\n",
    );
    process.exit(1);
  }
  console.log("  PASS  العميلُ المولَّد مطابقٌ للعقد المودع");
} finally {
  rmSync(tmp, { recursive: true, force: true });
}
