# Easy Search

无需 API Key 的网页搜索工具：单引擎自动选引擎与健康/故障切换，多引擎并行聚合与相关性重排，GitHub / Stack Overflow 免 key 真实结果，链接兜底。默认只用 Python 标准库，`ddgs` / `requests` 是可选增强。

## 快速开始

```bash
python3 scripts/search.py "Python asyncio tutorial"                      # 单引擎，JSON
python3 scripts/search.py "AI 新闻" --region cn --time day --format md   # 国内网络
python3 scripts/search.py "国产大模型 发布" --engines bing-cn,baidu,sogou --format md
python3 scripts/search.py 'site:github.com "asyncio" -tutorial' --format md
python3 scripts/search.py "asyncio" --vertical github,stackoverflow --format md
python3 scripts/search.py "RAG 评测 filetype:pdf" --links --format md    # 零网络链接
python3 scripts/search.py --check-engines
python3 scripts/search.py --diagnose
python3 scripts/search.py -i
```

退出码：`0` 有结果或链接模式 ｜ `1` 无结果或引擎失败（聚合全失败也是 1）｜ `2` 参数错误。stdout 只输出结果，诊断走 stderr。

## 输出与语言

`json`（默认）/ `md` / `csv` / `simple`。`EASYSEARCH_LANG=zh|en|auto` 决定提示与 md/simple 标签语言；代理提示仅在网络失败时出现。三种非 JSON 输出样例见 [SKILL.md](SKILL.md#outputs)。

## 文档

- [SKILL.md](SKILL.md) — 完整调用规范、参数、边界、FAQ 与版本记录
- [references/engines.md](references/engines.md) — 18 个引擎入口、分组、垂直站与可用性
- [references/operators.md](references/operators.md) — 操作符、时间过滤与查询构造
- [references/troubleshooting.md](references/troubleshooting.md) — 排障 FAQ

## 版本

当前 **v1.4.3**，变更记录见 [SKILL.md](SKILL.md#versions)。

## License

MIT License
