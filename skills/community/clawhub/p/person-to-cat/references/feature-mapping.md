# 人 → 猫 特征转译表

## 目录
1. 转译表
2. 用词注意事项
3. 常用风格词
4. 提示词骨架（中英）
5. 按风格选择负面提示词

## 1. 转译表

| 人物特征 | 转译成猫的写法 | 注意 |
|---|---|---|
| 发型（短碎发、刘海、分缝） | 棕褐色柔软刘海与头顶猫毛自然衔接，保留参考人物的分缝、层次和标志性发束 | 萌系风格适当简化发型体积与发丝，减少独立假发感 |
| 发色 | 具体颜色词，如"棕褐色""深棕色发丝" | 别只写"棕色"，容易变金色 |
| 眉形 | 淡淡的眉纹或眼周毛色传达平直、轻扬等神态 | 强度随风格调整，萌系幼猫降低成人浓眉与眼睑的存在感 |
| 眼睛 | 萌系幼猫采用较大偏圆的深棕色猫眼，深色眼珠占比高，视线朝人物图对应方向 | 明确目光与睁眼程度，成年写实猫可采用自然大小的杏仁形眼睛 |
| 表情 | 用行为描述，镇定、略带玩味，嘴部放松闭合，像在安静听别人说话 | 在短小猫嘴上轻微表达嘴角变化，保留参考中的自然开合状态 |
| 肤色 | 面部毛色："浅奶油色/奶白色" | 脸和头顶"发型"颜色要有区分 |
| 唇色 | 转译成小粉鼻与猫嘴周围的细微暖色 | 维持猫鼻和短吻部结构 |
| 痣 | "右脸颊下方只有一颗很小的深色小点，没有其他斑点" | 写位置、数量、大小 |
| 脸型 | 萌系幼猫采用圆润脸颊、短下巴、短小猫吻部和细胡须 | 用视线、刘海与服装建立人物联想，成年猫的脸宽与吻部长短依用户目标调整 |
| 耳朵 | "两只尖尖的猫耳完整露出，从头发中立起来，耳廓内侧粉色" | 靠前写 |
| 身体 | 萌系幼猫采用大头小身、短脖子、小肩膀、短前肢和圆猫爪 | 保留衣服款式与姿势，控制成人宽肩和长脖子的保留程度 |
| 服装 | 照搬：款式、颜色、水洗质感、卡扣、内搭颜色 | 内搭颜色要写准，如"浅灰白色长袖" |
| 配饰 | 照搬：帽子、麦克风、项链等，写位置 | 如"胸前别着黑色小领夹麦克风" |
| 背景光线 | 沿用参考图或用户指定 | 夜景要加"暖色柔光打在脸上"，避免脸太暗 |

## 2. 用词注意事项

| 词 | 使用条件与可能偏差 | 调整方式 |
|---|---|---|
| cute / kawaii / 可爱 | 适合萌系目标，单独使用时造型和表情不够明确 | 补充大头小身、圆眼短吻、具体视线和嘴部状态 |
| moist eyes / watery / 湿润 | 含泪、眼角流泪 | `eyes with natural catchlight, no tears` |
| half-lidded / 半垂眼 | 眯成一条缝，像在犯困或哭 | `eyes fully open, calm alert gaze` |
| round face / chubby cheeks / 圆润脸颊 | 适合幼猫造型 | 配合短吻、小粉鼻与短下巴描述，保留立体猫脸结构 |
| slim face / defined jawline / defined cheekbones | 容易增加成人感并削弱幼态 | 幼猫目标采用 `rounded kitten cheeks, short chin, tiny feline muzzle` |
| awkward / wry / 尴尬 | 可怜、八字眉 | `composed, subtly amused` |
| smile / 微笑 | 傻笑 | `one corner of the mouth slightly raised, lips closed` |
| fluffy bangs / 蓬松刘海 | 可增强软萌与毛发融合感，长度过大可能盖眼 | 写清长度、分缝和眼睛露出程度，按参考保留蓬松度 |
| anthropomorphic（单独使用） | 人脸猫 | 配合"clear feline face structure" |
| 棕色（单独使用） | 偏金色或整张脸变棕 | "棕褐色短发造型，仅在头顶，面部为奶白色" |

## 3. 常用风格词

- 幼猫结构采用 `rounded kitten cheeks`, `short chin`, `tiny pink nose`, `short feline muzzle`, `both cat ears clearly visible`
- 幼猫眼睛采用 `large round dark eyes`, `large dark pupils`, `natural catchlights`，再按参考限定目光
- 成年猫结构可采用 `natural feline face proportions`, `almond-shaped cat eyes`
- 眼神采用 `eyes naturally open`, `calm alert gaze`, `looking off to one side`
- 表情：`composed`, `knowing`, `subtly amused`, `not sad`, `not worried`
- 毛发采用 `soft layered bangs blended into kitten fur`, `side-parted`, `fluffy fur`
- 幼猫比例采用 `oversized head`, `small compact body`, `short neck`, `small rounded cat paws`
- 质感采用 `stylized kitten proportions with photographic fur and fabric textures`, `soft natural light`, `shallow depth of field`

## 4. 提示词骨架

**中文**

> 一只拟人化的［面部毛色］幼猫，采用［用户指定或默认的造型比例］与［材质风格］。圆润脸颊、短下巴、小粉鼻和短猫吻部，两只猫耳清晰可见。［发色］的柔软刘海与猫毛自然衔接，保留［分缝与标志性发束］。［眼睛大小、形状和颜色］，视线［方向］，［具体神态与嘴部状态］，［轻微眉纹及需要保留的小点］。大头小身、短脖子和圆猫爪，［姿势］，穿［服装］，内搭［颜色款式］，［配饰与位置］。［场景与光线］，毛发与布料细腻，［构图］。

**English**

> An anthropomorphic [face fur color] kitten with [requested or default stylized proportions] and [material style]. Rounded kitten cheeks, a short chin, a tiny pink nose, a short feline muzzle and clearly visible cat ears. Soft [hair color] bangs blend naturally into the fur, preserving [part and signature strands]. [Eye size, shape and color], gaze [direction], [specific expression and mouth position], [subtle brow markings and any small distinctive spot]. An oversized head, small compact body, short neck and rounded cat paws, [pose], wearing [outfit] over [inner layer], [accessory and position]. [Setting and lighting], detailed fur and fabric textures, [composition].

骨架示例采用默认萌系幼猫风格。选择成年写实猫或其他风格时，同步调整脸型、眼睛、头身比与材质描述。

## 5. 按风格选择负面提示词

负面词围绕当前目标和实际偏差选择。基础候选词如下。

`human facial anatomy, human hands, extra limbs, deformed paws, unintended text, watermark`

- 萌系幼猫目标可按需追加 `adult human shoulders, long human neck, angular adult jaw, elongated muzzle, wig-like hair`。
- 萌系目标保留圆脸、饱满脸颊、大眼、幼态和适度玩偶化比例，检查负面词与这些正面要求是否冲突。
- 卡通、手办、3D 风格按用户要求保留相应材质词。摄影质感幼猫可按偏差限制塑料光泽。
- 眯眼、含泪、张嘴等词只在它们与目标神态冲突时加入负面提示。
