# close.py 最短路径

可信、只读、独立 SQLite 累计快照，标准库。以下用 C 代指 python -X utf8 -B scripts/close.py。只选当前一步，可批量读资料和取证。产物 app 自带 close.py 和 flow.py。运行时仅需 app，快照与历史结果须受控留存。

**首建** C pack --start YYYY-MM --file spec.json --dest app

```json
{"scope":"按出票月","evidence":{"a":["原件.md",2]},
"nodes":{"src":["月内票据","a","select id,dept,qty,flag from tickets where day>=:start and day<:end","id"]},
"outputs":{"month":"$month","total":{"from":"src","value":"sum qty"},"items":{"from":"src","by":"id","value":["dept","qty","flag"]},"groups":{"from":"src","by":"dept","value":{"by":"flag","fields":{"n":"count","units":"sum qty"}}}},
"views":{"cash":["month","total"],"care":{"fields":["month","items"],"exclude":["items","flag","OK"]}},
"reconcile":{"control_qty":["one","total"]}}
```

证据填相对文件与唯一原句或非空行号（从 1 起）。节点依次为定义、空格分隔证据 ID、一条 SELECT 或 WITH、可省的空格分隔唯一键。直接引用上游节点名，不与表同名。:end 为下月初。按易变口径拆节点。控制文件含 month、对账数及 expect 独立断言。

**更正** C card --prior LAST 取 base 和索引，末尾加节点 ID 仅看相关 SQL。focus 另含引文。C pack --prior LAST --file patch.json --dest app

```json
{"base":"填指纹","since":"2026-02","allow":["items","groups","total"],"evidence":{"b":["更正.md",2]},"edits":{"src":["只计已签","b","day<:end","day<:end and flag='OK'"]}}
```

edits 只替换唯一原 SQL 片段并追加依据。也可用 nodes 增补节点、覆写整条或传 {"sql":"...","cite":["a","b"],"definition":"..."}。since 之前自动保留。allow 仅列受影响输出。更正需独立一变一稳断言。

**运行** python app/close.py --db CURRENT.db --month YYYY-MM --control control.json --dest NEW，后续加 --prior LAST，仅更正月加 --policy notice.json（effective_from 为生效月首日）。

**漂移** python app/close.py diagnose --prior LAST --against LAST.db --db CURRENT.db。schema 比较候选，需业务核实。history 为实际变化端，probes 中 effects 是单字段还原后消失的结果差异。routes 为静态路径。空 effects 不能排除联合作用。详见 [限制](close.md)。
