import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const frontendDir = resolve(scriptDir, "..");
const schemaPath = resolve(frontendDir, "..", "docs", "schemas", "openapi-v1.json");
const generatedPath = resolve(frontendDir, "src", "types", "generated", "openapi.ts");

const cliEntry = resolve(frontendDir, "node_modules", "openapi-typescript", "bin", "cli.js");
const tempDir = mkdtempSync(join(tmpdir(), "prisk-openapi-check-"));
const tempOut = join(tempDir, "openapi.ts");

try {
  execFileSync(process.execPath, [cliEntry, schemaPath, "-o", tempOut], {
    cwd: frontendDir,
    stdio: "pipe",
  });

  const expected = readFileSync(tempOut, "utf-8").replace(/\r\n/g, "\n");
  const actual = readFileSync(generatedPath, "utf-8").replace(/\r\n/g, "\n");

  if (actual !== expected) {
    console.error(
      "Generated OpenAPI TypeScript types are out of sync with docs/schemas/openapi-v1.json.\n" +
        "Run:\n" +
        "  backend/.venv/Scripts/python.exe backend/scripts/export_openapi.py\n" +
        "  npm --prefix frontend run gen:types",
    );
    process.exit(1);
  }
  console.log("Frontend OpenAPI TypeScript contract OK:", generatedPath);
} catch (err) {
  console.error("Failed to verify generated OpenAPI TypeScript types:", err instanceof Error ? err.message : err);
  process.exit(1);
} finally {
  rmSync(tempDir, { recursive: true, force: true });
}
