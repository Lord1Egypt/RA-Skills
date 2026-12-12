import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import assert from "node:assert/strict";

import {
  detectProjectSharedRoots,
  formatTextReport,
  parseArgs,
  parseTsConfigLikeFile,
  parseViteAliases,
  scanColocation,
} from "./scan-colocation-lib.mjs";

test("parseArgs handles defaults and flags", () => {
  const parsed = parseArgs(["apps/mobile-bff", "--format", "json", "--fail-on", "error", "--include-tests"]);

  assert.equal(parsed.inputPath, "apps/mobile-bff");
  assert.equal(parsed.format, "json");
  assert.equal(parsed.failOn, "error");
  assert.equal(parsed.includeTests, true);
});

test("parseTsConfigLikeFile accepts comments and trailing commas", () => {
  const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), "colocation-tsconfig-"));
  const configPath = path.join(tempDir, "tsconfig.json");

  fs.writeFileSync(
    configPath,
    `{
      // comment
      "compilerOptions": {
        "baseUrl": "./src",
        "paths": {
          "@/*": ["./src/*",],
        },
      },
    }`,
  );

  const parsed = parseTsConfigLikeFile(configPath);
  assert.equal(parsed.compilerOptions.baseUrl, "./src");
  assert.deepEqual(parsed.compilerOptions.paths["@/*"], ["./src/*"]);
});

test("parseViteAliases reads simple path.resolve aliases", () => {
  const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), "colocation-vite-"));
  const viteConfig = path.join(tempDir, "vite.config.ts");

  fs.writeFileSync(
    viteConfig,
    `import path from "node:path";
export default {
  resolve: {
    alias: {
      shared: path.resolve(__dirname, "./src/shared"),
      "@": path.resolve(__dirname, "./src")
    }
  }
};`,
  );

  const aliases = parseViteAliases(viteConfig, tempDir);
  assert.deepEqual(
    aliases.map((entry) => [entry.alias, path.relative(tempDir, entry.target)]),
    [
      ["shared", "src/shared"],
      ["@", "src"],
    ],
  );
});

test("detectProjectSharedRoots auto-detects common shared roots", () => {
  const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), "colocation-roots-"));
  fs.mkdirSync(path.join(tempDir, "src", "lib"), { recursive: true });
  fs.mkdirSync(path.join(tempDir, "features"), { recursive: true });

  const roots = detectProjectSharedRoots(tempDir, {
    projectSharedRoots: [],
  });

  assert.equal(
    roots.some((entry) => entry.endsWith(path.join("src", "lib"))),
    true,
  );
  assert.equal(
    roots.some((entry) => entry.endsWith("features")),
    true,
  );
});

test("scanner reports over-hoisted project shared files", async () => {
  const tempDir = createFixture((root) => {
    writeJson(path.join(root, "package.json"), { name: "fixture", type: "module" });
    writeJson(path.join(root, "tsconfig.json"), {
      compilerOptions: {
        baseUrl: "./src",
      },
    });
    writeFile(path.join(root, "src", "lib", "server-error.ts"), `export const serverError = () => "error";`);
    writeFile(
      path.join(root, "src", "routes", "auth", "session.ts"),
      `import { serverError } from "lib/server-error"; export const session = () => serverError();`,
    );
  });

  const report = await scanColocation({
    cwd: tempDir,
    inputPath: ".",
  });

  const finding = report.packages[0].findings.find((entry) => entry.ruleId === "over-hoisted");
  assert.ok(finding);
  assert.equal(finding.target, "src/lib/server-error.ts");
  assert.equal(finding.requiredScope, "src/routes/auth");
});

test("scanner reports illegal reach-ins for too-narrow files", async () => {
  const tempDir = createFixture((root) => {
    writeJson(path.join(root, "package.json"), { name: "fixture", type: "module" });
    writeJson(path.join(root, "tsconfig.json"), {
      compilerOptions: {
        baseUrl: "./src",
      },
    });
    writeFile(
      path.join(root, "src", "routes", "auth", "password", "reset", "helpers.ts"),
      `export const helper = () => "ok";`,
    );
    writeFile(
      path.join(root, "src", "routes", "auth", "password", "login.ts"),
      `import { helper } from "./reset/helpers"; export const login = () => helper();`,
    );
    writeFile(
      path.join(root, "src", "routes", "auth", "password", "forgot.ts"),
      `import { helper } from "./reset/helpers"; export const forgot = () => helper();`,
    );
  });

  const report = await scanColocation({
    cwd: tempDir,
    inputPath: ".",
  });

  const finding = report.packages[0].findings.find((entry) => entry.ruleId === "illegal-reach-in");
  assert.ok(finding);
  assert.equal(finding.target, "src/routes/auth/password/reset/helpers.ts");
  assert.equal(finding.requiredScope, "src/routes/auth/password");
});

test("scanner reports cross-package leaks", async () => {
  const tempDir = createFixture((root) => {
    writeJson(path.join(root, "package.json"), { private: true });
    writeJson(path.join(root, "apps", "fixture", "package.json"), { name: "fixture", type: "module" });
    writeFile(path.join(root, "outside.ts"), `export const outside = 1;`);
    writeFile(
      path.join(root, "apps", "fixture", "src", "feature.ts"),
      `import { outside } from "../../../outside"; export const feature = outside;`,
    );
  });

  const report = await scanColocation({
    cwd: tempDir,
    inputPath: path.join("apps", "fixture", "src", "feature.ts"),
  });

  const finding = report.packages[0].findings.find((entry) => entry.ruleId === "cross-package-leak");
  assert.ok(finding);
  assert.equal(finding.severity, "error");
});

test("scanner ignores test-only importers by default and includes them when requested", async () => {
  const tempDir = createFixture((root) => {
    writeJson(path.join(root, "package.json"), { name: "fixture", type: "module" });
    writeJson(path.join(root, "tsconfig.json"), {
      compilerOptions: {
        baseUrl: "./src",
      },
    });
    writeFile(path.join(root, "src", "lib", "helper.ts"), `export const helper = () => 1;`);
    writeFile(
      path.join(root, "src", "feature.test.ts"),
      `import { helper } from "lib/helper"; test("ok", () => helper());`,
    );
  });

  const withoutTests = await scanColocation({
    cwd: tempDir,
    inputPath: ".",
  });
  const withTests = await scanColocation({
    cwd: tempDir,
    includeTests: true,
    inputPath: ".",
  });

  const withoutTestsFinding = withoutTests.packages[0].findings.find((entry) => entry.target === "src/lib/helper.ts");
  const withTestsFinding = withTests.packages[0].findings.find((entry) => entry.target === "src/lib/helper.ts");

  assert.ok(withoutTestsFinding);
  assert.equal(withoutTestsFinding.ruleId, "orphan");
  assert.ok(withTestsFinding);
  assert.equal(withTestsFinding.ruleId, "over-hoisted");
});

test("scanner only evaluates the requested subtree", async () => {
  const tempDir = createFixture((root) => {
    writeJson(path.join(root, "package.json"), { name: "fixture", type: "module" });
    writeJson(path.join(root, "tsconfig.json"), {
      compilerOptions: {
        baseUrl: "./src",
      },
    });
    writeFile(path.join(root, "src", "lib", "helper.ts"), `export const helper = () => 1;`);
    writeFile(
      path.join(root, "src", "routes", "auth", "session.ts"),
      `import { helper } from "lib/helper"; export const session = () => helper();`,
    );
    writeFile(
      path.join(root, "src", "routes", "payments", "checkout.ts"),
      `import { helper } from "lib/helper"; export const checkout = () => helper();`,
    );
  });

  const report = await scanColocation({
    cwd: tempDir,
    inputPath: path.join("src", "routes", "auth"),
  });

  const finding = report.packages[0].findings.find((entry) => entry.target === "src/lib/helper.ts");
  assert.ok(finding);
  assert.equal(finding.requiredScope, "src/routes/auth");
});

test("scanner handles nested packages independently", async () => {
  const tempDir = createFixture((root) => {
    writeJson(path.join(root, "package.json"), { name: "workspace", private: true });
    writeJson(path.join(root, "apps", "app-a", "package.json"), { name: "app-a", type: "module" });
    writeJson(path.join(root, "apps", "app-a", "tsconfig.json"), {
      compilerOptions: {
        baseUrl: "./src",
      },
    });
    writeJson(path.join(root, "apps", "app-b", "package.json"), { name: "app-b", type: "module" });
    writeJson(path.join(root, "apps", "app-b", "tsconfig.json"), {
      compilerOptions: {
        baseUrl: "./src",
      },
    });
    writeFile(path.join(root, "apps", "app-a", "src", "lib", "helper.ts"), `export const helper = () => 1;`);
    writeFile(path.join(root, "apps", "app-a", "src", "feature.ts"), `import { helper } from "lib/helper"; export const feature = helper();`);
    writeFile(path.join(root, "apps", "app-b", "src", "lib", "helper.ts"), `export const helper = () => 1;`);
    writeFile(path.join(root, "apps", "app-b", "src", "feature.ts"), `import { helper } from "lib/helper"; export const feature = helper();`);
  });

  const report = await scanColocation({
    cwd: tempDir,
    inputPath: "apps",
  });

  assert.equal(report.summary.packageCount, 2);
});

test("scanner allows source-root modules to stay at the source root", async () => {
  const tempDir = createFixture((root) => {
    writeJson(path.join(root, "package.json"), { name: "fixture", type: "module" });
    writeFile(
      path.join(root, "src", "main.ts"),
      `import { createApp } from "./create-app"; export const main = () => createApp();`,
    );
    writeFile(
      path.join(root, "src", "create-app.ts"),
      `export const createApp = () => "ok";`,
    );
  });

  const report = await scanColocation({
    cwd: tempDir,
    inputPath: ".",
  });

  assert.equal(
    report.packages[0].findings.some((entry) => entry.target === "src/create-app.ts"),
    false,
  );
});

test("scanner allows parent imports into private descendant folders", async () => {
  const tempDir = createFixture((root) => {
    writeJson(path.join(root, "package.json"), { name: "fixture", type: "module" });
    writeFile(
      path.join(root, "src", "routes", "sign-in", "index.tsx"),
      `import { SignInPage } from "./-components/SignInPage"; export const route = () => SignInPage();`,
    );
    writeFile(
      path.join(root, "src", "routes", "sign-in", "-components", "SignInPage.tsx"),
      `export const SignInPage = () => "ok";`,
    );
  });

  const report = await scanColocation({
    cwd: tempDir,
    inputPath: ".",
  });

  assert.equal(
    report.packages[0].findings.some(
      (entry) => entry.target === "src/routes/sign-in/-components/SignInPage.tsx",
    ),
    false,
  );
});

test("scanner ignores generated route trees for ownership inference", async () => {
  const tempDir = createFixture((root) => {
    writeJson(path.join(root, "package.json"), { name: "fixture", type: "module" });
    writeFile(
      path.join(root, "src", "routeTree.gen.ts"),
      `import { Route } from "./routes/sign-in/index"; export const routeTree = Route;`,
    );
    writeFile(
      path.join(root, "src", "routes", "sign-in", "index.tsx"),
      `export const Route = "ok";`,
    );
  });

  const report = await scanColocation({
    cwd: tempDir,
    inputPath: ".",
  });

  assert.equal(
    report.packages[0].findings.some((entry) => entry.target === "src/routes/sign-in/index.tsx"),
    false,
  );
});

test("scanner treats nested lib modules as stable local domains", async () => {
  const tempDir = createFixture((root) => {
    writeJson(path.join(root, "package.json"), { name: "fixture", type: "module" });
    writeJson(path.join(root, "tsconfig.json"), {
      compilerOptions: {
        baseUrl: "./src",
      },
    });
    writeFile(
      path.join(root, "src", "lib", "form", "useAppForm.ts"),
      `export const useAppForm = () => "ok";`,
    );
    writeFile(
      path.join(root, "src", "routes", "auth", "form.ts"),
      `import { useAppForm } from "lib/form/useAppForm"; export const form = () => useAppForm();`,
    );
  });

  const report = await scanColocation({
    cwd: tempDir,
    inputPath: ".",
  });

  assert.equal(
    report.packages[0].findings.some((entry) => entry.target === "src/lib/form/useAppForm.ts"),
    false,
  );
});

test("formatTextReport includes finding details", async () => {
  const tempDir = createFixture((root) => {
    writeJson(path.join(root, "package.json"), { name: "fixture", type: "module" });
    writeJson(path.join(root, "tsconfig.json"), {
      compilerOptions: {
        baseUrl: "./src",
      },
    });
    writeFile(path.join(root, "src", "lib", "helper.ts"), `export const helper = () => 1;`);
    writeFile(
      path.join(root, "src", "routes", "auth", "feature.ts"),
      `import { helper } from "lib/helper"; export const feature = helper();`,
    );
  });

  const report = await scanColocation({
    cwd: tempDir,
    inputPath: ".",
  });

  const text = formatTextReport(report);
  assert.match(text, /(over-hoisted|illegal-reach-in)/);
  assert.match(text, /suggestedMove/);
});

function createFixture(buildFixture) {
  const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), "colocation-fixture-"));
  buildFixture(tempDir);
  return tempDir;
}

function writeFile(filePath, content) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.writeFileSync(filePath, content);
}

function writeJson(filePath, value) {
  writeFile(filePath, JSON.stringify(value, null, 2));
}
