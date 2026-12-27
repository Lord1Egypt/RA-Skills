# 手动模式：脚本管不到的源（浏览器下载 + 补台账）

以下站点脚本不自动接入（实测直连失败或下载按钮为 JS 触发），遇到时用浏览器手动下载，
再把文件放进输出目录，手动补 `provenance.json` 条目（字段见 SKILL.md 的 Output Layout）。

## 实测已失效（别浪费时间直连，2026-12 验证）

淘声网 tosounder.com（DNS 失效）、Chosic / Bensound（403）、DOVA（接口变更 404）、
FreeSFX（404）、台州/湖北文旅开放平台（无媒体直链、证书过期）。

## 可直连但需浏览器点下载（JS 触发下载按钮，curl 拿不到直链）

> 授权状况为撰写时的页面标注，**政策会变，商用前请逐条到源站核实**。

| 站点 | 类型 | 说明 |
|------|------|------|
| 耳聆网 erlingwang.com | 音效/配乐 | 国内免费音效，页面标注可商用 |
| 淘声网 tosounder.com | 音乐/音效 | 国内免费音乐（旧域名；新域名请以实际访问为准） |
| 新CG儿 newcger.com | 特效/片头/转场 | AE 模板、特效素材 |
| 觅元素 51yuansu.com | 免抠图片 | PNG 透明素材、海报 |
| Iconfont iconfont.cn | 图标 | 阿里矢量图标，800 万+ |
| IconPark iconpark.oceanengine.com | 图标 | 字节跳动图标库 |
| 字由 hellofont.cn | 字体 | 免费商用字体集合（以站点当前标注为准） |
| 100font.com | 字体 | 免费商用字体合集（以站点当前标注为准） |
| 场选素材 changxuan.com | 视频/图片/音效 | 页面标注 CC0 正版认证 |
| 光厂 vjshi.com | 视频/音效 | 每日限 5 条，音效免费 |
| 千图网 58pic.com | 模板/图片 | 部分免费可商用 |
| 中国音像著作集 chnmus.net | 音乐/戏曲 | 正版经典音乐、民乐 |

## 手动补 provenance.json 条目的最小示例

下载后把文件放进关键词目录，在 `provenance.json` 的 `items` 数组中追加一条
（`md5` 用命令计算，如 `certutil -hashfile 文件.md5 MD5` 或 Python `hashlib.md5`）：

```json
{
  "file": "erlingwang_风声.wav",
  "source": "erlingwang",
  "page": "https://www.erlingwang.com/sound/12345",
  "url": "https://www.erlingwang.com/download/12345",
  "author": "（页面标注的作者）",
  "license": "unknown（商用前人工核实）",
  "md5": "（实际计算所得）",
  "downloaded_at": "2026-12-07T22:00:00+08:00"
}
```

补完条目后运行一次 `--verify-existing` 即可纳入巡检（文件会重新计算 md5 并回写校正）。