#!/usr/bin/env node
// CLI صغير للفحوص: يطبع قيمةَ مفتاح من ملفات البيئة، أو يسرد مفاتيحَ بنمط.
import { readFileSync } from "node:fs";
import { collectEnv } from "./env-file.mjs";

const read = (file) => {
  try {
    return readFileSync(file, "utf8");
  } catch {
    return null;
  }
};

const env = collectEnv(read);
const [mode, argument] = process.argv.slice(2);

if (mode === "--value") {
  process.stdout.write(env[argument] ?? "");
} else if (mode === "--keys-matching") {
  const pattern = new RegExp(argument);
  process.stdout.write(
    Object.keys(env)
      .filter((key) => pattern.test(key))
      .join("\n"),
  );
} else {
  process.stderr.write("الاستعمال: read-env.mjs --value KEY | --keys-matching REGEX\n");
  process.exit(2);
}
