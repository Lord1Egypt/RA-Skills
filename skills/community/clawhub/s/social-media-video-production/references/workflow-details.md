# 执行细则与工具参考

通过主文连接检查后，按任务读取相关小节。文中脚本和素材路径以 Skill 根目录为基准。

## 制作流程

1. **整理需求**：提取目标、素材、平台、时长、画幅、语言、声音、字幕及不可改变的事实。只问会改变结果的缺口，必要时一次集中询问。合理默认值说明后继续。
2. **选一条主路线**：读[路由表](routing.md)，再读对应路线，不一次加载全部12条。用一句话说明选择理由。只有用户确实需要且前一产物是后一输入时才串联。
3. **建立可执行方案**：脚本和镜头表明确每段目的、画面、时间、参考素材、文字、声音来源与检查项。读[公共制作规范](production-contract.md)，按需要锁定角色、产品、空间和声音连续性。
4. **落实确认范围**：分步制作通常合并为方案确认、主视觉确认两个节点；已给定终稿或已授权“直接做完／不用问”就连续执行，不在每张图、每镜头、每次合成前重复确认。只在关键事实缺失、超出授权范围或必须改变已明确约束时询问。
5. **生成与追踪**：先读[工具契约](mcp-tools.md)，以当前schema为准。镜头节拍不等于接口请求数；按模型时长限制提交并持续查询已有任务，取得成功结果再使用。无法播放或任务处理中都不能标完成。
6. **声音与合成**：按用户要求和路线默认处理，不给所有视频统一加旁白、音乐或字幕。需要成片时完成时间线渲染并获取结果；缺少合成能力时明确交付已完成片段与缺口。
7. **核验与交付**：按[质量与恢复规则](quality-recovery.md)检查媒体、事实和声音。先展示或链接真实视频，再简述规格与未完成项；不堆内部路由名、参数和日志。

## 环境与能力边界

- 默认媒体路径依赖小题MCP；不要求用户预装Python、FFmpeg、Node、Remotion、浏览器录制环境或其它Skill，不内置模型客户端、第三方Key和素材包。
- 宿主文件功能用于保存文档与结果清单；没有画布或卡片功能就用文件链接或普通对话，不把画布当必需条件。无文件功能可直接交付可访问的媒体链接和文案。
- 网页URL不等于已有页面截图。没有网页读取或录制能力时请用户提供截图/录屏，不把AI界面当真实产品演示。
- 精确品牌文字、锁版海报和UI不保证能由生成模型完整保真；可用真实素材叠加、片尾锁版或合成修正。能力不足须说明，不声称像素级还原。
- 不负责发布、账户授权、投放和数据复盘。静态图用于视频制作；不得擅自上传无关私人素材或修改原始文件。

## 按需资源

以下文件都可从入口直接读取，路径相对Skill根目录。

- 公共规则：[路由](routing.md)、[制作规范](production-contract.md)、[工具契约](mcp-tools.md)、[质量与恢复](quality-recovery.md)。
- 12条路线：[B-roll](broll-planning.md)、[动态海报](poster-motion.md)、[产品广告](minimalist-product-ad.md)、[数字产品](digital-product-promo.md)、[Vox解释](vox-explainer.md)、[线条科普](line-doodle-explainer.md)、[纸拼贴](paper-collage-explainer.md)、[3D动画](3d-animation-short.md)、[POV](pov-short-film.md)、[发光手绘实拍](handdrawn-live.md)、[实景手绘显影](live-sketch-motion.md)、[IP潮玩六宫格](ip-toy-grid.md)。
- 专业资料：[3D连续性](animation-continuity.md)、[海报动效方向](poster-motion-directions.md)、[Vox写作与视觉](vox-style-guide.md)。
- IP专用模板：[静态六宫格](ip-static-six-grid-prompt-template.cn.md)、[动态六宫格](ip-motion-six-grid-prompt-template.cn.md)、[提示词保真](ip-prompt-fidelity-rules.cn.md)。
