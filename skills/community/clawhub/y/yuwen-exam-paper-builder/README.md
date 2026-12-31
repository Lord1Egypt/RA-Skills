# yuwen-exam-paper-builder

语文阅读组卷 skill（原卷 + 解析卷 PDF）。从扫描版教辅、试卷截图或口头要求中提取篇目，组装成可打印试卷。

## 安装（ClawHub）

```bash
clawhub install yuwen-exam-paper-builder
```

## 安装（手动）

把整个文件夹放到 `~/.workbuddy/skills/yuwen-exam-paper-builder/`。

## 依赖

- **pymupdf**（Python）— PDF 渲染与核验：`pip install pymupdf`
- **puppeteer-core**（Node）+ 本机 Chrome/Edge — HTML 打印 PDF；没有时脚本会给出 Chrome headless 兜底命令
- Agent 需具备**视觉读图能力**（扫描版转录靠看图，不靠 OCR）

## 文件结构

```
yuwen-exam-paper-builder/
├── SKILL.md                       # 技能入口（触发词+流程总览+硬性红线）
├── references/
│   ├── workflow.md                # 8步工作流（定位→转录→编号闭环→组卷→打印→核验→交付）
│   └── transcription.md           # 扫描版PDF转录方法论（偏移定位/缓存去重/易错点清单/编号闭环）
├── assets/
│   ├── template-yuwen-yuanjuan.html   # 原卷版式模板（banner/篇目头/画线句/加点字/答题横线）
│   └── template-yuwen-jiexi.html      # 解析卷版式模板（速查表/三段式解析/答题公式卡片）
└── scripts/
    ├── print_pdf.js               # puppeteer打印（跨平台浏览器探测，BROWSER_PATH可覆盖）
    └── verify_pdf.py              # PDF核验（乱码/页眉页脚/越界/分值闭环）
```

## 使用示例

对 Agent 说：
- "把《一本阅读训练五合一》记叙文第一单元的三测真题组装成卷子，打印用"
- "对应的答案册整理成解析卷"
- "把这张语文试卷截图整理成练习卷"

## 核心约束（防返工）

1. 扫描版一律视觉转录，不用 OCR
2. 答案册解析引用的段落编号必须与题册实际分段闭环核对
3. 分值闭环：各篇之和 = 卷头总分
4. 原卷不出现答案；速查表只在解析卷
