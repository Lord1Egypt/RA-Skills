```bash
npx skills add lisayaka/person-to-cat
```

[English](README.md) | [简体中文](README.zh-CN.md)

# person-to-cat

将人物照片转成有辨识度的拟人猫咪，保留发型、神态、服装和配饰。

默认采用大头小身、圆眼短吻的萌系幼猫造型，结合细腻的毛发与衣料质感。用户指定风格或提供风格参考图时，按对应要求调整比例和表现方式。

## 安装

运行顶部命令，在 Skills CLI 安装器中选择使用的 agent。也可以把本仓库地址发给 Codex，要求安装这个 skill。

## 使用

上传人物照片后说明期望的形象。

> 把这个人生成萌系拟人猫咪，保留发型、衣服和淡定神态。

同时上传人物图和风格参考图时，说明各图用途。

> 第一张是人物，第二张是猫咪风格参考。保留人物的发型与服装，采用参考图的圆脸和大头小身比例。

也可以上传生成结果，要求分析差异、调整表情或修改场景。技能支持中文提示词、English prompt、负面提示词和迭代修改。

## 效果示例

<img width="1440" height="958" alt="16afb2db2cd15a5358b7bbce4af84ea6" src="https://github.com/user-attachments/assets/71dd91f0-d9fd-4d2d-97e8-367be5d9106e" />

<img width="1536" height="1024" alt="image" src="https://github.com/user-attachments/assets/54fd75db-c465-4207-8626-51ad07d5d2a6" />

## 生图能力

运行环境需要提供生图工具才能直接生成图片。工具不可用时，技能提供提示词，供你选择的生图工具使用。可用模型和出图质量取决于运行环境。

## 目录结构

```text
person-to-cat/
├── SKILL.md
├── LICENSE
├── references/
│   ├── feature-mapping.md
│   └── diagnose-and-fix.md
├── README.md
└── README.zh-CN.md
```

`SKILL.md` 包含工作流程与默认风格。两份参考文档分别说明人物特征转译和生成结果诊断。单个技能保留根目录 `SKILL.md`，方便安装器直接发现。

## 许可证

采用 [MIT-0](LICENSE)，允许使用、修改和再分发，无需署名。
