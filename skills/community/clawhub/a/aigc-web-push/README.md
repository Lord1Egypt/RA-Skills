# aigc-web-push · AI内容生成与全网推送

**版本 3.9.3**

支持通过 AI 生成文章、图文卡片与视频，并推送到微信公众号或经由云电脑推送至全球任意站点。

## 功能特性

- **扫码配置** — 授权公众号 / 默认云电脑（不预选环境或账号）
- **一作品一目录** — 产出放在 `works/<日期>-<主题>/`，技能目录只留技能与配置
- **图文生成** — `design.md` + `Humanizer-zh.md` / `Humanizer.md`
- **视频创作** — 统一按 `design-video.md` 与 Remotion 官方 Skills 程序化制作，推送前完成成片验收
- **地理与数据可视化** — `geo-viz/`：地理主叙事时用；按提示词智能选路径与镜头（无 Key 默认本地；服务 Key 增强本地；Web 端 Key+安全密钥且要真高德推镜才在线）
- **灵活推送** — 可按名称指定云电脑 / 环境 / 账号
- **版本检查** — 推送前并行对照 GitHub + 国内 SkillHub，取较高版本；有新版本只问是否升级
- **问题反馈** — [GitHub Issues](https://github.com/lihengdao/AIGC-Web-Push/issues/new)

## 快速开始

### 1. 配置

打开 https://design.pcloud.ac.cn/aigc-web-push.html ，扫码后把 JSON 存为技能目录下的 `config.json`。

### 2. 建作品目录并创作

```text
works/20261117-demo/
  demo.html                # 主题相关名，不用 main 这类通用名
  demo_cover.html          # 可选
  cover.png                # 可选封面图（有则优先）

works/20261117-gugong-ye-you/
  remotion/  audio/  out/gugong-ye-you.mp4  cover.html / cover.png
```

- 文章 / 贴图：按 `design.md`
- 视频：见 SKILL「视频」

### 3. 推送

在技能目录执行（路径按实际作品目录调整）：

```bash
cd aigc-web-push
node push.js wechat - html ../works/20261117-demo/demo.html
node push.js wechat "我的订阅号" html ../works/20261117-demo/demo.html
node push.js cloud - html ../works/20261117-demo/demo.html article draft
node push.js cloud - video ../works/20261117-gugong-ye-you/out/gugong-ye-you.mp4 "故宫夜游指南" "三条路线带你逛亮灯后的故宫。" draft account "抖音主号"
node push.js cloud - list-targets video
node push.js cloud - resolve video "抖音主号" account
```

## 文档

- **SKILL.md** — 完整说明
- **design.md** — HTML（文章 / 贴图 / 封面）
- **design-video.md** — 视频成片完整规范
- **geo-viz/** — 地理与数据可视化（见其 `SKILL.md` 与 `templates/`）
- **shotkit/** — 通用镜头积木库（8 个可选 Remotion 组件）
- **scripts/qa-video.mjs** — 成片机器质检与 3×3 抽帧拼图
- **config.example.json** — 配置字段

## 注意

- 云电脑：入队即完成，勿轮询、勿重推
- 视频仅云电脑；目标名称歧义时先确认再推
- 勿提交真实 `config.json` / `skillKey`
