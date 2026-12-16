#!/usr/bin/env node
// Runs the Playwright smoke tests if a Chromium build is available locally,
// otherwise prints a SKIP notice and exits 0. It never downloads a browser.
import { existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const frontendDir = join(dirname(fileURLToPath(import.meta.url)), "..");
const playwrightBin = join(
  frontendDir,
  "node_modules",
  ".bin",
  process.platform === "win32" ? "playwright.cmd" : "playwright",
);

let executable = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH;
if (!executable) {
  try {
    const { chromium } = await import("@playwright/test");
    executable = chromium.executablePath();
  } catch {
    executable = undefined;
  }
}

if (!executable || !existsSync(executable)) {
  console.log(
    "SKIP: no Chromium available for Playwright. Install one offline or set " +
      "PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH; API and component tests remain the required checks.",
  );
  process.exit(0);
}

if (!existsSync(playwrightBin)) {
  console.log("SKIP: local Playwright is not installed (run `npm ci` in frontend/).");
  process.exit(0);
}

// Local binary only: never resolve or download packages from a registry.
const result = spawnSync(playwrightBin, ["test", ...process.argv.slice(2)], {
  cwd: frontendDir,
  stdio: "inherit",
  env: { ...process.env, PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD: "1" },
});
process.exit(result.status ?? 1);
