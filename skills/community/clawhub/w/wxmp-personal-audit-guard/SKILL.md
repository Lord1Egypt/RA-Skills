---
name: wxmp-personal-audit-guard
version: 1.0.0
description: 个人主体微信小程序过审安检器（2026版）。提审前 100% 离线扫描小程序全仓，自动避开类目错配、AI/深度合成敏感词误判（has_ai: false 去敏自检）、强制登录与打包误传雷区，并直接根据源码真实 wx.* 调用反推出《用户隐私保护指引》后台逐项勾选对照单与一键整改指令。
compatibility: workbuddy, skillhub, red-skill, clawhub, agent-skills-v1
---

# 个人主体微信小程序过审安检器（`wxmp-personal-audit-guard`）

> **核心价值**：把个人主体微信小程序一线真实提审排雷经验工程化为纯本地确定性扫描器——**提审前 10 秒抓出秒拒雷区 + 源码反推《用户隐私保护指引》该勾哪几项、不该勾哪几项**。

## 适用场景

当你是个人主体小程序开发者（或用 AI 辅助写好工具小程序准备发版），遇到以下痛点时触发本技能：
1. **怕被误判「涉深度合成 / AI 问答」驳回**：明明是纯本地公式算账/查询工具，却因页面文案含 `AI 助手`、`大模型`、`Agent`、`Token` 等词触发个人主体资质拒审；
2. **不知道后台《用户隐私保护指引》到底该勾什么**：勾少了报“接口未申报”，勾多了触发人工复审拉长周期；
3. **类目没配齐或打包漏配忽略规则**：漏选 `工具 > 计算器` / `工具 > 办公` 免资质类目，或把 `tests/` 与内部 Markdown 文档打进代码包；
4. **首屏强制登录弹窗**：一打开就要用户登录或授权手机号导致直接体验驳回。

---

## 执行工作流（提审前 3 步体检）

### 第 1 步：定位小程序源码根目录
向用户确认小程序工程路径（包含 `app.json` 与 `project.config.json`；若配置了 `miniprogramRoot`，脚本会自动识别）。

### 第 2 步：运行确定性静态安检脚本（严禁靠肉眼排查）
```bash
# 1) 扫描指定小程序工程并输出完整 Markdown 体检单 + 隐私反推表
python3 scripts/wxmp_audit_guard.py --project <你的小程序目录> --format markdown

# 2) 运行内置演示样例查看典型排雷与隐私反推效果
python3 scripts/wxmp_audit_guard.py --project examples/demo_risky_miniprogram --format markdown

# 3) 输出结构化 JSON（适配本地发版 CI / pre-upload 门禁）
python3 scripts/wxmp_audit_guard.py --project <你的小程序目录> --format json --fail-on blocker
```

### 第 3 步：按四项输出收口后再点微信后台「提交审核」
1. **核对裁定与 `estimated_has_ai`**：若 `verdict == BLOCKED` 或 `estimated_has_ai == true`，先将报告第四节的「一键去敏修复指令包」喂给 AI 编程助手修改并复扫归零；
2. **照抄《用户隐私保护指引》反推勾选单**：严格只勾选源码真实调用的条目（例如纯本地计算器仅用了复制按钮则只勾「剪切板」，海报分享推荐改用免权限的 `wx.showShareImageMenu` 避开相册写入弹窗）；
3. **一次配齐 2–3 个个人主体免资质类目**：参考 `rules/personal_categories_2026.json`（推荐主营 `工具 > 信息查询` + `工具 > 计算器` + `工具 > 办公` 覆盖工具计算与自查场景，无需企业资质）；
4. **套用提审备注并清理旧表单残留**：套用 `templates/submit_notes_template.md` 填写提审说明——**关键实操提醒**：驳回重提时微信提审页输入框常自动回填上版本旧简介，务必手动覆盖清空旧敏感描述后再点提交！

---

## 随包规则库与实用模板清单

- `rules/personal_categories_2026.json`：2026 个人主体免资质推荐类目 / 慎选类目 / 必拒类目决策矩阵；
- `rules/sensitive_words_replace.json`：深度合成/AI、虚拟支付、UGC 社交、金融医疗高危词正则与 1 对 1 安全替代词典；
- `rules/wx_privacy_api_map.json`：22 项常用微信 `wx.*` 隐私 API 到后台勾选条目、现成用途话术与免权限替代方案映射；
- `templates/submit_notes_template.md`：首次提审 & 去敏重提（`has_ai: false`）说明标准话术模板；
- `templates/rejection_fix_checklist.md`：8 大高频个人主体驳回条款逐项排雷修复清单。

---

## 合规边界与免责声明

- **100% 本地离线**：本工具纯本地只读静态扫描工程源码，**不发起任何网络请求、不读取微信后台 Cookie、不上传任何代码与 AppID**。
- **合规声明**：本工具基于公开规范与个人主体一线提审实操经验提供静态排雷与清单辅助，**最终审核结果以微信公众平台官方审核为准，不承诺“绝对必过审”，不提供任何绕过平台监管、隐藏真实功能或伪造资质的能力**。
