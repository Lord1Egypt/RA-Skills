# 接手一笔旧账

以下 C 代表 python -X utf8 -B scripts/close.py。面向有权查完整材料的 FDE。项目编号用于防止错选，不能代替访问授权。按角色取数看[消费复核](assure.md)。

## 从中文问句找到结算依据

首建时在 pack 加 --project 东区维保，在模型顶层登记已核实的别名，例如 {"aliases":{"bill.owner":["停机扣款算谁的","结算归属"]}}。字段须是已定义的计算字段。后续更正可按字段整组替换别名，空列表移除。随业务修订发布。不要把同名表当成通用业务依据。

    C resume --prior LAST --project 东区维保 --question "二月停机扣款算谁的" --period 2026-02 --as-of first --proof
    C resume --prior LAST --project 东区维保 --period 2026-02 --as-of latest --path items W1 owner

lookup 给出匹配词、字段和依据。只有 matched 才按候选取公式。ambiguous 先核对派单方还是结算方，not_found 再查索引、原件或询问。匹配靠词项和来源，未覆盖所有中文问法。明确写出的字段与表仍可直接选择。--path 单独读取指定键路径，不从模糊问题猜主键。

## 什么时候知道的

常规月调用 app/close.py 可选 --issued 2026-03-13 登记已核实的当月交付日。同一条链每月一次。业务生效月由更正 since 确定，两者分别保存。查 --period 的默认视角是 latest。--as-of first 查业务月首次交付，2026-03 查三月交付时，2026-03-12 则在已知三月交付日晚于该日时退到二月。日未知就拒绝日级推断。日期按交付方当地日历，不能回答日内变化。交付日期不能代替上游原件签字日期。

receipt 给出观察月 observed、当期结果最后发布月 changed_at、该版交付日 issued、模型与报告指纹。加 --proof 复查决定出处。历史读取不签发更正用的 on。缺期、项目不符、路径不存在和旧副本不符均停止。原始旧版只看得到存量回执。缺失的更早事实请找当时的交付包。

state.json 只记录首发和变动的引用。superseded/ 只保存被替换的整月主报，按摘要去重。最后一期完整目录和应用可离线查历史，受保护程度与原明细一致。旧程序仍用原运行时，升级在下一次 pack 更正时导入最近可见结果。备份并限制目录访问，指纹不能证明签署人是谁。

## 同一个错误被再次提出

使用专属 history 目录。scope.json 形如 {"project":"东区维保","entity":"甲公司","rule":"停机费-v3","period":"2026-03","evidence":"验收单-19/第二版"}。证据必须准确绑定核定材料和授权范围。不同企业、规则版本、证据或授权不可混批。签发记录由可信审批流程提供。

    C ticket --prior LAST --against LAST.db --db BAD.db --scope scope.json --history history --dest ticket.json --html review.html
    C remember --ticket ticket.json --decision decision.json --scope scope.json --history history --until 2026-06
    C recall --ticket another.json --scope now.json --history history

首次查询需建立空目录。退回决定形如 {"ticket":"本票 revision","approve":false,"reviewer":"李","basis":"该行属于立约后补录，不能按原始快照覆盖"}。单独比对草案时以 --plan plan.json 替代 --ticket，文件只含操作对象，先 recall 获得待绑定 ticket。保存退回只写本地记录。接手时一起交接 history，不能仅传应用。

同项目、企业、规则内，期限含首尾。证据与整组动作完全相同才列 prior_refusal，依据、取值、组合或期限变动提示 reassess，未见同目标为 no_match。三者都不授权写入，不自动否决。共同说明只能用于核对，打开详情逐项检查。例外需要拆单时退回重开。restore 提交仍要针对本票重新核准，带历史的票须传同样的 --scope 和 --history，若依据已变则重新开票。
