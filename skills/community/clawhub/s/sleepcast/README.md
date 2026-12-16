# 小艺电台（Sleepcast）· 持久运行说明

用户需求：睡前听 15–30 分钟语音资讯，主动开口才生成，不要自动触发。

## v1.1 升级：三种驱动方式

每期固定包含「今日热点速览」+「主题板块」。

| 用户说法 | 处理 |
|---|---|
| 未指定 | 星期栏目 + 今日热点 |
| 指定栏目 | 该栏目 + 今日热点 |
| 指定话题 | 围绕话题深挖 + 今日热点 |

热点板块每期必带，3–5 条当天要闻，与主题无关也要讲。

## 栏目轮换（用户未指定时按星期）

| 星期 | 栏目 |
|---|---|
| 周一 | AI 前沿 |
| 周二 | AI-ISP 学习 |
| 周三 | 金融股票 |
| 周四 | 国际时事 |
| 周五 | 新能源汽车 |
| 周六 | 英语听力 |
| 周日 | 一周综合 |

用户指定则优先；说"混合/综合"则各栏目取 1–2 条。

## 生成流程（每次照做）

0. **先搜今日热点**（每期必做）：
   ```bash
   node scripts/search.js "今日热点 新闻 <月日>" -n 6
   node scripts/search.js "今天 科技 财经 大事" -n 6
   ```

1. 搜索主题（每栏目 2–3 组关键词）：
   ```bash
   cd /home/sandbox/.openclaw/workspace/skills/xiaoyi-web-search
   node scripts/search.js "<关键词>" -n 6 > /tmp/pod/s_<栏目>_<n>.txt 2>&1
   ```
   关键词参考：
   - ai：`AI 大模型 最新发布 本周`、`AI 智能体 落地 本周`、`AI 监管 安全 本周`
   - isp：`AI ISP 图像信号处理 进展`、`ISP 降噪 HDR 算法 论文`、`手机影像 芯片 ISP 新品`
   - stock：`A股 板块 资金 本周`、`美股 科技股 本周`、`财经 政策 本周`
   - news：`本周 时事 国际 新闻`、`中东 局势 本周`、`俄乌 局势 本周`
   - auto：`新能源汽车 销量 本周`、`固态电池 800V 智驾 进展`、`车企 新车 发布 本周`
   - english：`technology news this week`、`AI news English`
   - mixed：各取一组

2. 筛稿：`grep -E "^(📌|📝)"`，剔除旧闻（出现"农历新年""QE4""熔断"等直接丢）。

3. 写稿到 `/tmp/pod/script.txt`。**字数按 270 字/分钟估算**：10 分钟≈2700 字，15 分钟≈4000 字，20 分钟≈5400 字。先写够再合成。
   骨架：开场 → 今日热点速览 → 主题板块 → 数字回顾 → 一句「今晚就到这儿」+ 晚安。
   **不做呼吸放松引导、不做身体扫描**（用户明确不要）。
   英语场景单词模式：5 场景 × 10 词，每场景「英文慢读 → 中文释义 → 再读」+ 一段迷你对话，结尾整串 50 词。
   英文段落用标记切换音色：
   ```
   [VOICE:en-US-AriaNeural|-20%]
   English paragraph.
   [VOICE:zh-CN-XiaoxiaoNeural|-12%]
   中文讲解……
   ```

4. 合成（必须用本目录 `scripts/tts.py`，支持 `[VOICE:]` 标记；旧版会把标记当正文念出来，出现「VOICE … 百分之十二」反复重复）：
   ```bash
   pip install -q edge-tts
   mkdir -p /tmp/pod && cp ~/.openclaw/workspace/sleepcast/scripts/tts.py /tmp/pod/
   cd /tmp/pod && python3 tts.py script.txt --chunk 700
   ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy podcast.mp3
   ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 podcast.mp3
   ```
   目标 600–1800 秒（用户指定 20 分钟则 1100–1300 秒）。不足 70% 补段落重合成，过长删最弱一条。
   合成后核对日志：`segs` 应大于 1（纯中文稿可为 1），每行 `ok pXX.mp3 <音色名> <字数>`，末尾 `TOTAL_CHARS … EST_MIN …` 可核对时长。
   脚本会自动清理旧的 `p*.mp3`/`list.txt`，长段落按句切分，单段失败重试 3 次，空稿或语速格式错误会直接报错。

5. 交付：文件命名 `睡前电台_MMDD_<主题>.mp3`，再 `send_file_to_user`。
   回复：时长 + 热点 3 条 + 主题要点 + 晚安。凌晨从简。
   不要再用 `podcast.mp3` 直接发送（会与历史文件混淆）。

## 纪律

- 只用搜索结果里的事实，不编数字、机构、人名；观点标"解读"。
- stock 栏目必须带"不构成投资建议"。
- 音频播完自然结束，不循环。
- edge-tts 失败 → 降级发文字稿并说明。
- 默认不写入小艺帮记，除非用户要求。

## 文件

- `tts.py`：分段合成 + 音色标记解析 + 生成 list.txt
- `radio.html`：7 频道调频盘（纯展示，send_html_card 发送，链接 3 天过期）
- `script_sample.txt`：一期完整稿件样例（2026-12-07 混合版）

## 已知限制

- 公网图床（catbox / 0x0.st / tmpfiles）均不可用，音频无法嵌入 HTML 播放。
- skill 提案 `sleepcast-nightly-briefing-20261207-2aa8ac5625` 状态 pending，apply 报 "Plugin approval unavailable (no approval route)"。
