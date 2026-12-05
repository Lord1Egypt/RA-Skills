# Web 端实时手部动捕 × Three.js 特效合成（可落地能力）

> 来源：仙侠手影项目（vanilla JS + Three.js + MediaPipe），经多轮迭代与浏览器实测。
> 本文件是把「成功与失败经验」提炼成可复用规则的沉淀，配合 `scripts/web-mocap/` 下的代码模板使用。

## 一、能力清单（可直接复用）

| 能力 | 代码模板 | 关键点 |
| --- | --- | --- |
| 摄像头权限诊断 | `scripts/web-mocap/cameraDiagnostics.js` | 四步体检 + 错误名翻译成中文可操作指引 |
| 手部坐标对齐 | `scripts/web-mocap/handSpace.js` | 数据自校准轴向，不靠猜；形状用世界坐标、位置用图像坐标 |
| 3D 红色粒子场 | `scripts/web-mocap/aetherField.js` | GPU shader，不规则团块 + 球面明暗小球 + 手速/张开度形变 |
| 四法术动效 | `scripts/web-mocap/confirmedSpells.js` | 守护神/爆破/天气/火焰，与粒子场联动（染色 + 爆发） |
| 骨架主视图 | `scripts/web-mocap/skeletonView.js` | 可拖拽旋转、滚轮缩放、左右手分色、辉光关节 |
| 浏览器验收模板 | `scripts/web-mocap/verify-template.mjs` | puppeteer-core + Chrome fake device，断言式验收 |

## 二、铁律（失败经验换来的）

### 1. MediaPipe 资源必须本地化
- 不要依赖 jsdelivr / unpkg CDN：国内网络不稳，wasm/tflite 断流会让 `getUserMedia` 之后卡死在授权页。
- 做法：下载 `hands.js`、`hands.binarypb`、`hands_solution_packed_assets.data`、`hands_solution_simd_wasm_bin.js/.wasm`、`hand_landmark_full.tflite` 等全量到本地；`locateFile` 指向本地路径。
- 资源清单可用 `https://unpkg.com/@mediapipe/<pkg>/?meta` 拉取，逐个下载。

### 2. Pose 模型复杂度必须用 0
- 实测 `modelComplexity=1` 的 Pose wasm 在 headless/部分环境 100% 触发 `Aborted(native code called abort())`，且实例不可恢复。
- `modelComplexity=0`（lite）全环境稳定；抽帧（每 3 帧 1 次）下精度足够。Hands 的 complexity=1 无此问题。

### 3. wasm abort 后不能重试同实例
- 推理循环 catch 到 abort 后必须停该路并只记一次日志；继续重试 = 错误风暴 = 页面卡死。恢复需重建实例。

### 4. 镜像在 CSS 层做
- `canvas` 和 `video` 一起 `scaleX(-1)`。绝不对几何做 x 取反——那会翻转三角形绕序，导致背面剔除出错、手变黑面。
- 材质加 `side: THREE.DoubleSide` 兜底。

### 5. MediaPipe 世界坐标轴向不靠猜
- 各版本/模型的世界坐标轴向可能翻转。用「腕点→中指掌指」等向量在世界/图像两套坐标里的点积符号做数据自校准，累计 8 帧后锁定。
- 千万别写死 `x=-wx, y=-wy, z=-wz` 这类硬编码。

### 6. 形状与位置的合并方式
- 形状（关节角度、真实比例）取 `worldLandmarks`（米制）；
- 画面位置取 `landmarks`（归一化）反投影到标称深度平面；
- 深度由手的投影跨度反推（越大越近），让近大远小成立。

### 7. 摄像头权限排查顺序
1. `window.isSecureContext`（file:// 直接死）
2. `navigator.mediaDevices?.getUserMedia`
3. `navigator.permissions.query({name:'camera'})`
4. `enumerateDevices()` 数量与 label
5. 最后才 `getUserMedia`，按错误名给指引（NotAllowed / NotFound / NotReadable / Overconstrained）
- 特别注意：应用内嵌预览面板通常拿不到摄像头权限；必须 `http://127.0.0.1` + 系统浏览器。附一个双击启动脚本（起本地服务器 + `open` 浏览器）。

### 8. 粒子「一坨粉光」的成因与解法
- 成因：大面积星云 Sprite / 辉光底叠加 AdditiveBlending → 糊成一片。
- 解法：去掉大面积 Sprite，只保留真粒子；片元着色器用球面法线近似（lambert + 高光 + 边缘环）画「立体小球」；开 `depthTest`；粒子初始分布用低频噪声变形的不规则团块 + 18% 触须拉长。

### 9. ESM 陷阱
- class 基类必须先于子类声明（TDZ 报错）。
- 浏览器里 three 是 ESM import，不挂 `window.THREE`；自动化脚本要用 `Object.getPrototypeOf(camera.position).constructor` 之类方式构造向量。
- puppeteer-core 用 `createRequire` 显式定位工作区 node_modules。

### 10. POSE_CONNECTIONS 是 35 条，不是 33
- 验收断言别写 33。HAND_CONNECTIONS 是 21。

## 三、验收方法

- `tools/test-handspace.mjs` 风格：纯 Node 数学单测（轴向自校准、深度方向、比例估算、掌面法线）。
- `tools/verify-camera.mjs` 风格：Chrome `--use-fake-device-for-media-stream` 走真实 `getUserMedia`，验授权→推理→渲染；再注入 `NotAllowedError` 验诊断面板。
- `tools/verify-final.mjs` 风格：逐个触发四法术，断言 active/visible/以太染色/回落。
- 所有验收都要断言「零 console error + 零 pageerror + 零 failed request」。

## 四、已知边界

- 演示模式的手势脚本会自动施法，可能打断手动触发（同一时刻只播一个法术）——这是设计如此，不是 bug。
- 大型粒子场（2 万级）在低端机掉帧时，优先降 `count` 与 `uSize`，不要关 depthTest。
- 法术效果参考影视风格时，只描述视觉特征（颜色/形态/运动），不复制具体角色或镜头。
