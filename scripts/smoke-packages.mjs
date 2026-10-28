import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const packages = [
  { directory: "packages/types", formats: ["module", "commonjs"] },
  { directory: "packages/api-contract", formats: ["module", "commonjs"] },
  { directory: "packages/db", formats: ["module"] },
];

let passed = 0;
let total = 0;

for (const { directory, formats } of packages) {
  const packageUrl = new URL(`../${directory}/`, import.meta.url);
  const { name } = JSON.parse(readFileSync(new URL("package.json", packageUrl), "utf8"));

  for (const format of formats) {
    total += 1;
    const code = format === "module"
      ? "await import(process.argv[1]);"
      : "require(process.argv[1]);";
    const result = spawnSync(
      process.execPath,
      [`--input-type=${format}`, "--eval", code, name],
      { cwd: fileURLToPath(packageUrl), encoding: "utf8", timeout: 30_000 },
    );

    if (result.status !== 0) {
      console.error(`FAIL ${name} (${format})`);
      console.error(result.error?.message ?? result.stderr.trim());
      process.exitCode = 1;
      continue;
    }

    passed += 1;
    console.log(`PASS ${name} (${format})`);
  }
}

console.log(`${passed}/${total} package import checks passed.`);
