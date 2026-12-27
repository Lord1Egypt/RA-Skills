# 报告与证据

从项目根用 Node 22.18+ 运行。仅从首轮起记录完整时用 `--complete`，笔记缺轮时工具无法识别。另核原测试退出码，快照只比原样保留的数据。

```sh
node "{SKILL_DIR}/collect.mjs" --inventory
node "{SKILL_DIR}/collect.mjs" --root . audit.md
node "{SKILL_DIR}/collect.mjs" --tap results.tap --saved first.db --reopened second.db
node "{SKILL_DIR}/collect.mjs" --notes ux walk.md
node "{SKILL_DIR}/collect.mjs" --notes product --root . menu.md
node "{SKILL_DIR}/collect.mjs" --complete first.md second.md third.md
node --test "{SKILL_DIR}/tests/report.test.mjs"
```

## 走查笔记

每轮一份，字段内避用中点。未修复填「仅建议」。绕过验证注明盲区，未验证只记尝试、阻碍和复验方法。

```text
入口 · 编辑页
用户 · 新用户
任务 · 保存文档
走查 · 点击保存 · 已验证
问题 · 编辑页 · 清空名称再保存 · 提示名称为空 · 无响应 · 无法保存 · 高 · 已验证 · 仅建议
证伪 · 另有快捷键提示
回归 · 正常文件名保存成功
```

```text
入口 · 编辑页
用户 · 新用户
任务 · 保存文档
走查 · 点击保存 · 已验证
S1 · ❌ · 按钮颜色偏好 · 没有可验证的影响
```

✅ 按下方 product 首项字段顺序填写，🟡 追加取舍与倾向。旧 JSON 按模式运行 `node "{SKILL_DIR}/check-report.mjs" code report.json`。

## code

```json
{"confirmed":1,"discarded":2,"items":[
  {"location":"save.js:18","input":"文件名为空","effect":"保存后窗口无响应","fix":"提示填写文件名"}
]}
```

## product

```json
{"confirmed":2,"discarded":0,"counts":[1,0,1],"items":[
  {"id":"S1","verdict":"✅","priority":"P1","type":"反馈","location":"save.js:18",
   "expected":"提示缺少文件名","actual":"无响应","impact":"无法完成保存",
   "change":"显示文件名必填提示","unchanged":"已有文件覆盖规则","verify":"空名提示，正常名保存成功","size":"小","confidence":"高"},
  {"id":"S2","verdict":"❌","problem":"按钮颜色偏好","reason":"没有可验证的影响"}
]}
```

🟡 另填 tradeoff 和 recommendation。

## ux

```json
{"entry":"编辑页","audience":"首次使用者","tasks":["保存文档"],
 "walkthrough":[{"action":"点击保存","evidence":"已验证"}],
 "confirmed":1,"discarded":0,"fixed":0,"cumulative":1,"regression":"正常文件名保存成功",
 "items":[{"location":"编辑页","steps":"清空名称再保存","expected":"提示名称为空","actual":"无响应",
 "impact":"无法完成保存","priority":"P1","evidence":"已验证","fix":"仅建议"}]}
```
