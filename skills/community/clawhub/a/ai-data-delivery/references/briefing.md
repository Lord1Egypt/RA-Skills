# 一次完成接手查询

供有权查阅完整交付物的 FDE 与本地 Agent 使用。在可信目录中运行，不连接数据库。面向受限角色的输出另走[消费核验](assure.md)。

    python -X utf8 -B scripts/close.py brief --prior LAST --project 东区 --file 纠正.md --batch 问题.json

LAST 指最新完整交付目录。可用已交付程序中的 app/close.py。查询只读一次回执，相同历史主报按摘要复用。批量结果按输入顺序返回。JSON 示例包含一条按路径核对的问句、一条按含义检索的问句和一份提案。

~~~json
{
  "project":"东区",
  "questions":[
    {"question":"这笔费用初次交付和现在分别记到哪家","period":"2026-02","path":["items","A7","department"]},
    {"question":"哪条规定决定结算部门"}
  ],
  "proposals":[
    {"scope":{"project":"东区","entity":"甲公司","rule":"扣款-v3","period":"2026-05","evidence":"验收单-19"},
     "plan":{"updates":[["orders","id","A7","price",100,90]]}}
  ]
}
~~~

- 使用 --batch - 可从 UTF-8 标准输入读取 JSON。也可只传问题数组。已知更正原文时可在 JSON 顶层加 notice，省略 --file 文本。--file 请求.json 等效于 --batch 请求.json。项目编号用于校验，不能充当访问授权。
- 单问可用 --question "费用计给谁" --period 2026-02 --path items A7 department。path 必须是实际输出的单值路径。单独核对提案可用 --proposal 提案.json，内容为上例 proposals 的一个元素或数组。
- questions 中 first 和 latest 分别对应原始交付与最新重述。路径值区分零、空值和缺失。模型短标识只用于定位，--proof 返回完整回执引用。指定中间月份或签发日用[按期回查](history.md)。
- lookup 给出当前所查版本的候选和依据。若首次口径与最新口径不同，first.lookup 单列原公式。via 为 path 时，公式来自已指定的明细输出列和逐层透传关系。不会从自由问句猜测主键或补写公式。ambiguous 要确认口径，conflict 要核实问句与显式路径是否一致。未经确认不可将路径值当作问题的答案。
- facts 是当前交接中的已确认原文及其生效期。纯历史批次只带截至所问最后一个可见业务月生效的事实，不能据此认定首次交付时已取得某份原件。默认最多八条，可重复传 --fact 原件编号 精选，或用 --proof 查看全部。无事实可见不代表业务否认。
- proposals 分别返回退回依据与差异。旧版缺退回材料时为 unavailable。任何状态都不自动授权操作。完整语义见[退回与重审](history.md)。
- change 只为新通知提供当前对象、已有连接、透传字段、相关表和输出。on 绑定当前交付，仅在有新通知或当前问句时提供。纯历史查询不发更正凭据。提交更正仍须用原件和完整交付重新核对，见[语义月结](objects.md)。
- 某个时点未留存、某份主报文件遗失或路径不存在时，该项显示 unavailable 和原因。按需补取对应原件，不能用最新值代填。回执或主报摘要冲突、项目错配会中止整批。该预览只核对请求涉及的结果，发布与回归需重新核验整包。
