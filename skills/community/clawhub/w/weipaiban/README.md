# weipaiban

微排版公众号 SVG 交互作品：为微信公众号制作并可直接发布的整篇 SVG 互动图文。选择 format 后完成创意设计、图片准备、交互 HTML 制作和发布。

图片默认从微排版 AI 素材库按一个 tag 取全量已发布图，再分配到背景、透明装饰和场景槽位。用户可以改为提供图片，或点名自己的生图技能。需要入库时用技能自带的 `scripts/upload_images.py`，不另装上传技能。tag 没有图时，图片槽位只用占位图。

当前 format：带中间固定内容层的三层视差滑动（`layered-scroll`），背景容器加多层不同速度的 3D 视差滑动（`parallax-scroll`），后层上色板加竖向镂空滑动的滑动上色（`coloring-scroll`），每题一个正确选项、选择后锁定的计分答题（`quiz`），左右封面点选展开的选择其一（`choice-expand`，二选一、四选一或六选一），点击播放后画布高度归零的场景转场（`scene-transition`）、[点击弹窗](references/formats/click-popup.md)（`click-popup`）和[自由流式互动](references/formats/free-flow.md)（`free-flow`），以及[爆炸展开可收回](references/formats/explosion-expand.md)（`explosion-expand`）和[点击定格抽签](references/formats/tap-to-freeze.md)（`tap-to-freeze`）。

例如「点一下，抽一张新年祝福」。查看[祝福签示例](examples/formats/tap-to-freeze/)。也可以在正文画布里用[序列帧](references/components/sequence.md)展示连续动作或产品转动。

例如「点开旅行相册，让三张照片飞到各自的介绍旁，按下收回」。[完整相册](examples/formats/explosion-expand/)演示长画布联动。[卡片示例](examples/components/round-trip-animation-group.html)则在固定画布内散开和归位。

例如「展开夜观指南，先看星图，再点开辨认方法」。[夜观示例](examples/formats/free-flow/)把插图、富文本和点击切换放在同一展开层。三层滑动和 3D 视差也可在正文层加入展开或切换。

例如「做一张古城地图，点城门、石桥和码头看故事」。[古城探索示例](examples/formats/click-popup/)演示整组点击、分散热区和动效按钮。三种滑动版式也能插入[高级弹窗](references/components/click-popup.md)。弹窗未订阅可预览，导出需订阅。

[组件路径动画](references/components/motion-path.md) 支持让图片、文字、图形及编组沿自定义轨迹移动，可自动转向、点击出发或循环环绕。新模板默认使用绘制路径，复制后可拖动终点和曲线控制点，单独修改缩放时长。查看[可导入示例](examples/components/motion-path.html)。

入口与工作流见 [SKILL.md](SKILL.md)。

## 获取密钥

取素材、上传图片和发布作品都要读取环境变量 `WEIPAIBAN_API_KEY`。

1. 登录 [微排版](https://weipaiban.cn)。
2. 打开 [API 密钥](https://weipaiban.cn/settings/api-keys)，创建或复制一把以 `sk-` 开头的密钥。
3. 把它设到当前环境，例如：`export WEIPAIBAN_API_KEY=sk-...`

密钥只放在环境变量里。不要贴进对话，也不要写进作品或任务文件。

## 开源

源码仓库：[https://github.com/21epub/weipaiban-skill](https://github.com/21epub/weipaiban-skill)

许可证：[Apache License 2.0](LICENSE)。Copyright 2026 21epub。

## 交流群

使用问题、格式反馈可以进微信群。用微信扫描下面的二维码加入。

![微排版交流群二维码](assets/contact-me-qr.png)
