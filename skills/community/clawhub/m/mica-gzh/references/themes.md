# 排版风格参考

三个方向的样式令牌，给手写 HTML 路径用。注意这三套是手写风格名，不是 `theme` 参数值——`theme` 只认 default/ocean/warm/forest/mono 五个 id，别把下面的风格名传给 theme。排版时把令牌写进每个元素的内联 style，不要指望容器继承。同一账号固定一种风格形成识别度。

## 通用基线

- 正文：`font-size:16px;line-height:1.8;color:#333;letter-spacing:0.02em`
- 段落：`margin:0 0 18px`
- 小字/图注：`font-size:13px;color:#888;text-align:center;margin:6px 0 18px`
- 图片：`max-width:100%;display:block;margin:18px auto;border-radius:6px`
- 分隔线：`border:none;border-top:1px solid #e5e5e5;margin:28px 0`

## 墨绿笔记风

适合机制拆解、学习笔记，温和可信。主色 `#1a6b4a`，浅底 `#eef5f1`。

- h2：`font-size:19px;font-weight:700;color:#1a6b4a;border-left:4px solid #1a6b4a;padding-left:10px;margin:30px 0 14px`
- h3：`font-size:17px;font-weight:700;color:#222;margin:24px 0 10px`
- 引用：`background:#eef5f1;border-left:3px solid #1a6b4a;padding:12px 16px;color:#2c4a3a;margin:18px 0`
- 行内代码：`background:#eef5f1;color:#1a6b4a;padding:1px 5px;border-radius:3px;font-size:14px`
- 代码块：`background:#1e2b25;color:#d7e8dd;padding:14px 16px;border-radius:6px;font-size:13px;line-height:1.6;overflow-x:auto`

## 极简黑白风

适合观点文、复盘文，靠文字立住。主色 `#111`，灰阶 `#666/#999/#e5e5e5`，段间距放大。

- 段落：`margin:0 0 22px`，正文 `line-height:1.9`
- h2：`font-size:19px;font-weight:700;color:#111;margin:36px 0 16px`
- h3：`font-size:17px;font-weight:700;color:#111;margin:28px 0 12px`
- 引用：`border-left:2px solid #111;padding:4px 0 4px 16px;color:#444;margin:22px 0;font-size:17px`
- 行内代码：`background:#f4f4f4;color:#111;padding:1px 5px;border-radius:3px;font-size:14px`
- 代码块：`background:#111;color:#f0f0f0;padding:14px 16px;border-radius:6px;font-size:13px;line-height:1.6;overflow-x:auto`

## 蓝灰工程风

适合教程、工具实测、带代码与数据的文章。主色 `#2f5d8a`，浅底 `#eef3f8`，边框 `#d5e0ec`。

- h2：`font-size:19px;font-weight:700;color:#2f5d8a;margin:30px 0 14px;padding-bottom:8px;border-bottom:2px solid #d5e0ec`
- h3：`font-size:17px;font-weight:700;color:#1f3a56;margin:24px 0 10px`
- 引用/提示卡：`background:#eef3f8;border:1px solid #d5e0ec;border-radius:6px;padding:12px 16px;color:#2c4258;margin:18px 0`
- 步骤卡片：每步一个段落，`background:#f7fafc;border:1px solid #d5e0ec;border-radius:6px;padding:12px 16px;margin:0 0 12px`，序号写真实文本（如「1. 」）并加粗主色
- 行内代码：`background:#eef3f8;color:#2f5d8a;padding:1px 5px;border-radius:3px;font-size:14px`
- 代码块：`background:#16222e;color:#d6e4f0;padding:14px 16px;border-radius:6px;font-size:13px;line-height:1.6;overflow-x:auto`
