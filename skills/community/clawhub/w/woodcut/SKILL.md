---
name: woodcut
version: 1.0.0
display_name: 木刻教程
display_name_en: Woodcut Tutorials
description: Generate practical hand wood-carving tutorials from short requests such as 我想刻一条狗, with step text, actual diagrams, printable templates, and versioned JSON. Use for 木刻教程、浅浮雕、阴刻、圆雕 or 木版画刻版 lessons; not papercutting, laser/CNC toolpaths, or generic standalone artwork.
description_zh: 把一句愿望变成图文对应、可检查的手工木刻教程：步骤文本、实际图解、毫米级可打印模板与版本化 JSON。适用于木刻教程、浅浮雕、阴刻、圆雕、木版画刻版；不适用于剪纸、激光/CNC 刀路或通用独立艺术图。
description_en: Turns a short request into an illustrated, checkable hand wood-carving tutorial with step text, real diagrams, millimetre-accurate printable templates, and versioned JSON. For relief carving, intaglio, round carving, and woodblock printing lessons; not for papercutting, laser/CNC toolpaths, or generic standalone artwork.
---

# Woodcut

把一句愿望变成图文对应、可检查的木刻教程包。先读 [数据约定](references/contract.md) 和 [JSON Schema](references/tutorial.schema.json)；设计难度、层次和收尾时读 [难度与精修](references/difficulty-and-finish.md)。参考 [小狗案例](examples/dog-tutorial.json)；[叶片案例](examples/leaf-tutorial.json)用于检查协议对不同主体的适用性。能力指引更新于 2026-12-02，数据协议仍为 1.0.0。

## 确定工艺

默认中文、成人初学者、手工浅浮雕、无节疤椴木与固定于工作台的小板材。将所有推断记录到 request.assumptions。明确的工艺、尺寸、主体、刀具和受众要求优先；圆雕、阴刻与木版画不能套用浅浮雕步骤。木版画需说明印迹反向、阴阳版关系和试印；圆雕需多视角、稳定夹持及分阶段体块。仅对影响可行性的缺失信息提问。

使用现有 craft.difficulty：L1=beginner、L2=intermediate、L3=advanced。结合用户经验、主体最弱连接、可用刀具和木料决定等级；升级应改变可刻几何、层次过渡、刀具与材料说明、步骤和精修标准，不能只改标签或加深同一个槽。按请求降低难度或先简化主体，并记录取舍。新浅浮雕案例可参考 L1 八步、L2 约十步、L3 约十二步，按真实操作拆合；它们不是所有主体、所有工艺的固定步数。

## 工作顺序

1. 设计可刻的主体、材料与尺寸，标明木纹、保留／去料区域、浅刻深度和脆弱连接。初学者设计避免细长悬空、深倒扣及不必要的镂空。深度是设计参数，需废木试刀调整。
2. 先建立同一几何数据和连续的工件状态，再写步骤。下刀步骤说明起止区域、刀型与刃宽、分层目标与单次薄削上限、顺逆纹试切、保留的弱连接、预期状态及检查点；说明撕裂时停刀、换向、减薄与修复边界。非下刀步骤说明固定、描图或收尾的开始与完成条件，不虚构刀深。深度与背板余量结合板厚和木材设计，不能把示例尺寸当通用安全阈值。
3. 每步生成至少一张实际图片，优先采用同一几何路径绘制的 SVG 状态图；标明操作前后、木纹、夹持、轮廓和去料区域。刀路需要可靠的起止点与顺逆纹依据；没有模拟时明确图是状态图，不伪装刀路模拟。图例不能仅靠颜色。
4. 生成毫米单位打印模板，声明纸张和 100% 打印比例，提供 20 mm 校准线。浅浮雕模板不镜像。可用 [图解渲染器](scripts/render_diagrams.py) 渲染已编写的 120 × 160 mm 浅浮雕几何；按真实步骤与状态生成全部图，可处理八、十、十二等不同步数，板厚读取 craft.board_mm，背景目标深度读取对应 region。它不设计轮廓、不进行物理模拟，也不支持其他工艺或任意板面尺寸。超出范围请手工编写对应 SVG，保留单位和比例。
5. 成品封面只展示作品、层次和表面，不画夹具；操作步骤仍需显示有效夹持和安全刀具位置。按需用当前环境可用的图像工具生成辅助效果图，并标记 illustrative；不要求特定服务商或密钥。SVG 是确定性几何示意，不能称照片级成品或实刻证据。图像工具不可用时仍交付 SVG 图解；如果用户要求的图片仍缺失，记录 partial 和原因，不能以提示词替代图片。
6. 写入 UTF-8 tutorial.json、tutorial.md 和 assets/。Markdown 与 JSON 步序一致，嵌入真实相对图片路径，并列材料、工具、注意事项、检查点和模板。
7. 安装校验依赖后运行 `python <skill>/scripts/validate_tutorial.py <package>/tutorial.json`。修复错误，再人工逐步查看图文。仅当资源齐全且图文审核通过时将质量状态设为 ready；校验通过与真实试刻是独立维度。

## 操作与质量边界

- 工件固定于稳定工作台，双手在刃口后方，刀路避开身体；薄削而非强推，逆纹撕裂时停刀换向。儿童需要熟悉木刻的成人现场指导。写具体操作相关的注意事项。
- 不生成数控 G-code 或可直接驱动机器的刀路；用户明确要求时说明本 Skill 的范围。
- physical_trial 默认 not_tested。只有可追溯的真实试刻记录才可标 passed，不能把 AI 图片或几何图当证据。
- 精修检查体块轮廓、连续过渡、背景平整与弱连接完整性；先用适合纹向的小刀清理横纹毛刺，再局部细磨，避免粗砂整面磨平。涂饰需同材废料试样、薄涂，并按具体产品说明安排干燥和再涂；不能以统一几分钟宣称干透。duration_minutes 表示主动操作估时，另在正文说明产品相关等待时间。
- 遇到缺失资源或图文不一致先修复；仍无法完成则交付可用部分并列出缺失项，不无限重试外部生成。
- 返回教程、JSON、模板和图片所在目录的可用链接，说明未实刻及尚未完成的资源。
