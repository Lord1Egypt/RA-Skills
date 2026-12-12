#!/usr/bin/env node
"use strict";

// npm 命令行入口：转交给 Python 扫描器，透传参数与退出码。
//
// safer_scan.py 的 --state 是全局选项，必须出现在子命令之前；
// 但用户按直觉会写 `safer-skills status --state ./x`。
// 这里把 --state / --state=xxx 从参数里提到子命令前面，避免报
// "unrecognized arguments"。其余参数保持原顺序。
const { spawnSync } = require("child_process");
const path = require("path");

const GLOBAL_WITH_VALUE = new Set(["--state"]);

function hoistGlobals(argv) {
  const globals = [];
  const rest = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (GLOBAL_WITH_VALUE.has(a) && i + 1 < argv.length) {
      globals.push(a, argv[++i]);
      continue;
    }
    const eq = a.indexOf("=");
    if (eq > 0 && GLOBAL_WITH_VALUE.has(a.slice(0, eq))) {
      globals.push(a.slice(0, eq), a.slice(eq + 1));
      continue;
    }
    rest.push(a);
  }
  // 只有当确实存在子命令时才需要前置；否则原样返回
  if (!globals.length || !rest.length) return argv;
  return [...globals, ...rest];
}

const script = path.join(__dirname, "..", "scripts", "safer_scan.py");
const python = process.env.SAFER_SKILLS_PYTHON || process.env.PYTHON || "python3";
const args = hoistGlobals(process.argv.slice(2));

const result = spawnSync(python, [script, ...args], { stdio: "inherit" });

if (result.error) {
  console.error(
    "[safer-skills] 未找到 Python 解释器，请安装 python3 或设置 SAFER_SKILLS_PYTHON。"
  );
  process.exit(1);
}
process.exit(result.status === null ? 1 : result.status);
