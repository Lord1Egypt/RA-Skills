# Woodcut tutorial contract 1.0.0

Schema 为 [tutorial.schema.json](tutorial.schema.json)，使用 JSON Schema 2020-12。包结构为 tutorial.json、tutorial.md、assets/。文本 UTF-8。尺寸及深度单位为毫米，时长单位为分钟；时间为带时区 ISO 8601。slug 为小写 ASCII 字母及连字符。

## 唯一内容来源

JSON 是网站、Markdown 和下载资源的内容来源。主体几何以 design.view_box、silhouette_path、detail_paths 和 regions 定义；SVG path 使用 view_box 坐标。view_box 对应整块木板，不是纸张。背景 region 的复合路径使用 evenodd 填充规则，扣除保留主体；边框不属于去料区。detail_paths 表示线刻而非通孔。

states 描述连续工件状态；steps 必须从 1 连续编号，每一步 before_state_id 等于上一步 after_state_id。state.stage 是非负状态序号，没有八步上限；附带渲染器按实际步骤与状态生成 120 × 160 mm 浅浮雕图解。其他板面尺寸或工艺需自行绘制图片，不从 stage 推断物理正确性。

步骤的 instructions 是操作主体，需明确区域、浅削深度、开始和停止条件、木纹处理与检查点。depth_mm 是本步的目标切入深度，不是每刀去料厚度；整理、描图、夹持等非下刀步骤为 null。圆雕等多表面任务应在 instructions 与 design 中明确坐标和朝向。

## 难度能力（2026-12-02）

继续使用协议 1.0.0 的 craft.difficulty：beginner 对应 L1、intermediate 对应 L2、advanced 对应 L3。详细设计依据见 [难度与精修](difficulty-and-finish.md)。这些是教学能力标签，不新增 l1/l2/l3 枚举或版本字段，也不改变历史数据。按等级调整几何、过渡、刀具、木料、教学拆分和表面质量；不限定所有教程的步数。

craft.estimated_minutes 为 steps.duration_minutes 的合计，均表示主动操作估时；需要的产品干燥、试样等待与固化条件写进 instructions、checkpoints 或 assumptions。不能把未知产品的等待伪装成固定分钟数。下刀步骤的 instructions 应包含刀型与刃宽、起止区域、分层和单次薄削限制、弱连接保护与撕裂恢复；非下刀步骤不填虚构刀深。

浅浮雕的 steps.depth_mm、regions.target_depth_mm 及 states.background_depth_mm 均须小于板厚；沿步骤引用的状态链，背景深度不可减小。具体背板余量和连接宽度需在 design / instructions 中按材料与几何说明，程序没有通用安全毫米数。其他工艺不强套浅浮雕背景和单面深度语义。

## 图片与模板

assets.id 唯一；steps.image_ids 引用 role=step 的资源。资源路径使用相对 POSIX 路径，不能包含绝对路径、盘符、反斜杠或 ..。所有 ready 资源需真实存在。SVG 的 width/height 数据取 viewBox 尺寸；模板的实际物理单位由 SVG width="210mm" height="297mm" 等属性指定。PNG/JPG/WebP 以真实像素尺寸为准。

每个步骤至少引用一张属于本步的图，不能重复使用其他步骤的同一资产或文件来假装覆盖全部步骤。所有 role=step 的资产应被相应步骤引用。检查图里的步号、起止状态与步骤真实对应；不按资产 ID 命名模式强制推测步号。成品封面不展示夹具，工序图仍展示必要的有效固定。封面、步骤及 A4 模板使用同一份几何；SVG 不宣称照片级，AI 图不宣称实刻。

图片 alt 描述主体与操作状态；source 标明确定性图解、AI 效果图或真实摄影。辅助 AI 图若与几何模板不同，不可当作教程完成图，须明确仅为氛围示意。模板包含纸张、100% 打印说明、校准线与板材尺寸，不能以屏幕显示尺寸推断打印大小。

## 质量状态

- quality.status：ready 表示请求范围内资源齐全且人工图文审核通过；partial 表示还有缺失或审核尚未完成。
- schema_validation：程序校验结果，pending/passed/failed。
- visual_review：逐图审核结果，pending/passed/failed。需检查主体、朝向、操作进度和模板一致性。
- physical_trial：not_tested/passed/failed；passed 必须附 physical_trial_record，不接受图片模型生成图作为试刻记录。
- limitations：始终记录几何图不包含木材物性和试刻边界；missing_items 列出缺失资源及原因。

验证依赖：`python -m pip install -r <skill>/scripts/requirements.txt`。
验证命令：`python <skill>/scripts/validate_tutorial.py <package>/tutorial.json`。
程序检查 Schema、ID 唯一性、资源尺寸、目录安全、引用、逐步图像覆盖、估时合计、状态衔接与浅浮雕深度界限；它不证明教学可行性或工具操作安全，仍需人工图文审核和真实试刻。

## 来源与兼容

provenance 包含来源与素材许可，历史素材独立标注。新增可选字段也需考虑 strict Schema 的兼容；本版不允许未知字段，变更协议应发布新 schema_version 并显式迁移旧案例。

平台应有文件读写与图片/SVG 输出能力才能完整执行。只有聊天文本的平台可读 instructions，但不能声称已生成资源或完成程序校验。案例以通用 JSON/SVG/Markdown 分发，不依赖网站后台。
