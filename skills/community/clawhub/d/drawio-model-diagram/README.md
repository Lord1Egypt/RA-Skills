# drawio-model-diagram — draw.io 模型图制作技能

手写 draw.io XML 制作管理模型图/方法论文（SWOT、SMART、OKR、艾森豪威尔、贝尔宾……），并用本机 draw.io 桌面版 CLI 一键导出高清 PNG。

核心理念：**内容决定形式**——每张图用自己的结构语言（矩阵归矩阵、链条归链条、轮盘归轮盘），拒绝同质化模板；**字少字号大**——按手机可读标准设计。

## 成品示例

### SWOT 分析矩阵 — 字母徽章 + 内外/利弊双轴 + SO/WO/ST/WT 策略胶囊

![SWOT 分析矩阵](assets/examples/swot-matrix.png)

### SMART 目标设定原则 — 五字母横向链条 + 五色准则卡 + 正反例对比

![SMART 目标设定原则](assets/examples/smart-principles.png)

### OKR 目标管理框架 — 纵向级联树：O 横幅 → 分叉线 → KR 卡 → 打分胶囊

![OKR 目标管理框架](assets/examples/okr-framework.png)

### 贝尔宾团队角色模型 — 九角色环形轮盘：中心圆 + 辐条连线 + 三类型分区

![贝尔宾团队角色模型](assets/examples/belbin-team-roles.png)

### 艾森豪威尔四象限矩阵 — 显式坐标轴 + 动词主导四象限 + 彩点图例

![艾森豪威尔四象限矩阵](assets/examples/eisenhower-matrix.png)

## 技能包含什么

- **环境准备引导**：drawio.com 下载桌面版 → drawio.com/mcp 配置 MCP → WorkBuddy 自定义连接器"信任"确认，三步完成
- **结构选择方法论**：模型本质 → 结构语言对照表（2×2 矩阵 / 横向链条 / 纵向级联树 / 环形轮盘 / 流程循环）
- **drawio XML 骨架与样式速查**：最小可用模板、色块/胶囊/菱形/水印/辐条连线样式、多字号 HTML 写法
- **中文渲染五大避坑**（实战踩坑总结）：
  1. value 属性双重转义 → 图上显示原始 HTML 代码
  2. style 缺 fontSize 时正则替换静默失败
  3. Unicode 罗马数字（Ⅰ Ⅳ）字体回退不一致 → 用 ASCII 的 I II III IV
  4. 导出 PNG 裁边 → 隐形 padframe 防裁
  5. HTML 内联字号与 style 字号混用冲突
- **手机可读字号规范**：标题 48px / 核心词 34~44px / 短句 26~30px / 胶囊 20~28px，配 2x 导出
- **批量修改安全脚本模式**：set_fs / set_val 可复用函数（XML 校验 + 一次转义）

## 快速开始

安装后对 WorkBuddy 说：

- "做一个 PDCA 循环模型图"
- "把 OKR 框架做成一张图，手机上能看清"
- "帮我画 SWOT 矩阵，风格和之前的 SMART 图区分开"

技能会自动引导环境准备（如已装桌面版则跳过），选结构 → 手写 XML → CLI 导出 → 看图验证 → 交付 `.drawio` + `.png`。

## 导出命令

```bash
"/e/Program Files/draw.io/draw.io.exe" -x -f png -s 2 -o "输出.png" "输入.drawio"
```

## License

MIT
