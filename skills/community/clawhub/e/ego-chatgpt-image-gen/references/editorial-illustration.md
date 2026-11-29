<!-- Ported from codex-imagegen 1.0.4 (MIT). This skill generates through the ChatGPT website in Ego, not codex exec. -->
# editorial-illustration（博客封面 / 文章配图）

> 状态：✅ 已实验验证（2026-09-07，服务器房三轮对照实验：字面执行 → 模板化；按本文件扩写 → 追平 Codex App）

## 专业评判标准

- 有景深层次（前景/中景/背景），不是平面拼贴
- 光影有叙事（光源可见、光晕、投影方向一致）
- 至少 3 个"值得第二眼看"的小细节
- 色彩纪律：整图一个主色 + 一个强调色
- 画面无文字（imagegen 画字必乱码）

## 六轴要点

- **主体具体化**：名词 → 动作/状态（"服务器" → "正被拔掉电源、指示灯尚在闪烁的服务器"）
- **环境三层**：前景（虚化元素）/ 中景（主体）/ 背景（陈设、空间结构：地面、天花板、墙面）
- **光影**：光源位置 + 时间 + 色温；暖琥珀主光 + 冷蓝环境光是经过验证的高级组合
- **细节清单**：材质纹理、指示灯、线缆走线、桌面杂物
- **风格锚**：minimal editorial tech illustration, flat vector style 或带质感的插画风格，二选一并贯穿
- **约束**：no text, no letters, no words；宽幅 16:9

## 提示词骨架

```
Blog cover illustration about: <主体+动作/状态>.
<环境三层描述>. <光影描述>.
Minimal editorial tech illustration, flat vector style,
dark navy background with warm amber accent lighting,
clean composition, no text, no letters, no words. Wide 16:9 composition.
```

## 反模式

- 纯抽象隐喻拼贴（脱离上下文看不懂——A/I 文章多米诺图的教训）
- 多种风格混用（扁平矢量 + 写实质感打架）
- 在图里期待特定文字内容

## 验证记录

- 2026-09-07：服务器房场景（邮件服务器被拔电源），CLI 字面执行 vs App vs 扩写后 CLI 三轮对比；扩写后环境/光影/景深追平 App
- 2026-09-07：书架自托管机柜场景，纯 prompt + 方向参数走 gen.sh，出图氛围达标
