# cli.md — 统一命令行(0.70)

> 何时读我:要一条命令跑通"选方向→出页面→验四闸→复算清单→对比截图→积累偏好"时。
> 最短路径:七个子命令 → golden → 退出码约定。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 七个子命令

```bash
python engine/cli.py cards   --brief brief.json [--out concepts.html] [--top 3]   # 概念卡
python engine/cli.py render  --doc doc.json [--out page.html] [--check]            # 渲染/纪律检查
python engine/cli.py wow     --doc doc.json                                        # 惊艳闸(0/1)
python engine/cli.py assets  --dir docs/demo/assets [--strict]                     # 素材校验(0/1)
python engine/cli.py manifest [--write|--check] [--json]                           # 12 世界清单复算(0/1)
python engine/cli.py diff    base.png current.png [--cell 24] [--fail-on review]   # L2 diff(0/1)
python engine/cli.py arena   --db x.json add|show|vote|report …                    # L3 竞技场
```

退出码约定:成功 0;校验类失败(wow/assets/manifest/diff 超阈值)非 0——可以直接接进
CI 或发布 wrapper 的门禁链。`render --check` 是渲染+纪律扫描的快捷方式,与
`render.py --doc x --check` 等价。

## golden 主样本

`tests/golden/pages.sha` 存了 12 张成品页的 sha256(六个手写骨架页 + 六个渲染器页)。
`tests/test_v07000.py` 逐张重算比对:任何**非故意**的字节变化都会被测试拦下;
故意改动页面后,重新生成 golden 并在提交说明里写明原因。

```bash
# 重新生成(改页面后)
python - <<'PY'
import hashlib
pages = ["nocturne-hokusai.html", …]
print("\n".join(f"{hashlib.sha256(open('docs/demo/'+p,'rb').read()).hexdigest()}  docs/demo/{p}" for p in pages))
PY
```

注意:golden 与 manifest 是两道不同的闸——golden 锁"文件没被意外改动",
manifest 锁"页面能被源码/内容模型复现"。两者都过,页面才算受控。

## 发布链路

0.63–0.70 的发布走 82 的 wrapper(`~/bin/aesthete_*_release.sh`):守门 tag →
rsync staging → 哨兵 → release_check → unittest → preflight → golden → 三平台。
本地等效链:

```bash
python engine/cli.py manifest --check && python -m unittest discover -s tests
```
