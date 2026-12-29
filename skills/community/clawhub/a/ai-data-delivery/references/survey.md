# 第一次到场，先试一笔

业务说“月底要算入账额”，先问这笔数用来做什么、哪张原件能定归期。AI 从获准的访谈和原件整理初判，保留有分歧的原话和出处。不要让项目经理填配置，也别把两人说法一致当作证据。

下例使用合成材料。AI 将初判另存为 `survey.json`，在安装目录运行 `python -B scripts/close.py field survey --file survey.json --batch batch`。没有数据时也能运行，`batch` 可指向尚未收到文件的目录。

```json
{
  "project":"pilot", "month":"2026-01",
  "cards":[{
    "id":"fees", "goal":"财务月结前核对当月入账金额",
    "hypothesis":"逐笔按入账日归月，金额单位元",
    "evidence":["结算办法第 2 页，按入账日确认","开票组访谈第 4 条，按开票月报送"],
    "assets":{"bills":{"key":["id"],"required":["amount","client_id"],"clocks":["posted"]}},
    "conflicts":[{
      "owner":"财务主管","a":"按入账日","b":"按开票日","original":"银行回单、发票和月结底稿",
      "table":"bills","clocks":["posted","issued"]
    }],
    "alternatives":[{
      "name":"客户编号缺失时试旧编号","from":"bills","fields":["old_no"],
      "to":"clients","target":["legacy_no"]
    }]
  }]
}
```

每项先有 `id` 和 `goal` 就能开始。按需指定业务裁决人 `owner`、数据负责人 `steward` 和已知批次 `batch`（与 `month` 同层）。表约定与[分批验收](commissioning.md)共用。只提供已授权的冻结 `batch/ledger.db` 和对应的 `batch/receipt.json`。缺回执仍可查表、查列和试关联。快照里的最后一笔不能证明整月到齐。已知项目、批次或指纹冲突时先核对文件。

- 看 `results.fees.issues` 的对象、`owner` 和 `next`。两列日期顺序对应 A、B。若找到 1 月开票、2 月入账的单，`witness.kind=observed` 给出业务键、日期和 `in_month=[false,true]`。拿这笔问财务主管，两张表是否服务于不同决定，哪份底稿定本次口径。找不到时标为 `example`。非日期争议可用 `"example":"一箱两件按箱还是按件？"` 代替争议中的 `table` 和 `clocks`。
- 看 `alternatives`。按整份快照的来源行数试等值关联，复合键按顺序配对。每行只计一次，分为唯一匹配 `matched`、多配或隐式转换 `ambiguous`、未配 `unmatched`。空键和不支持的键计入未配。5 行中 2 行唯一、1 行多配、2 行未配，就先核查余下 3 行。缺列为 `UNTESTED`，空来源为 `EMPTY`。即使全部唯一也要核对真实归属、跨期和重名反例。程序不会采用候选方案。
- `advance` 可先建模，`hold` 暂缓对应口径。补件后用新批次目录重跑。争议裁决后保留原稿，把原件出处、适用范围和结论记入新稿的 `evidence`，更新假设和映射，仅移去已解决的争议。另行编包、授权、验收和发布。诊断含内部证据和可能的业务键，按原件权限保存。

期末还有几天复核能改变结果？在对应表的 clocks 下登记时间列，并用同级 `"lag_days":{"ruled_on":3}` 试查。按期后自然日计算，日期截止为不含当天。未配置时只核整月，不从观测最大日期推测回执完整。

涉及未决、重开或外部原件时按[定案与反证](finality.md)配置。纠正计算时可附[业务判例](memory.md)保留新旧口径的实际差异。
