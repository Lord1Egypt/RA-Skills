# 接手时一次取齐必要信息

下文 C 代表 python -X utf8 -B scripts/close.py。只用有权查看完整原件的工程师身份。本地受信任项目将业务签署、适用范围和纠正原件交给工具，姓名和文件指纹不能代替身份核验。

## 从原件到回归

    C pack --file model.json --start 2026-01 --intake intake.json --dest app
    python app/close.py --month 2026-01 --db jan.db --control jan.json --dest r1
    C brief --prior r1 --batch request.json --file 更正.md
    C pack --prior r1 --file patch.json --intake feb.json --dest app2
    python app2/close.py --prior r1 --month 2026-02 --db feb.db --control ctl.json --policy policy.json --dest r2
    C regress --prior r2 --list

无新业务材料时省略 --intake。月结本身也支持此参数。未变更业务计算时无需为一份回函重新打包。将收到的有据事实和退回决定放进同一批输入，无需让业务人员重复填写。原始模型、变更与独立控制格式见[对象建模](objects.md)。发版写入新目录，失败不改动上一版。

## 业务系统交给 FDE 的资料

intake.json 可只含 facts 或 refusals。示例中的退回 ticket 须替换为本次真实决定绑定的指纹。业务变动时，另起有来源的原件编号，事实不能覆盖原单。事实是解释证据，计算变更仍须改模型和独立核对样例。

~~~json
{"project":"本地维修",
 "facts":{"财函001":{"text":"无有效合约计入未分配。","source":"财务部一月回函第2段","since":"2026-01"}},
 "refusals":[{"scope":{"project":"本地维修","entity":"东区","rule":"归属v1","period":"2026-01","evidence":"核对单6"},
 "plan":{"updates":[["tickets","id","K1","team","乙","甲"]]},
 "decision":{"ticket":"回执指纹","approve":false,"reviewer":"业务主管","basis":"派单不等于最终归属"},
 "until":"2026-06"}]}
~~~

完整工单用 ticket 替换 plan，不能两者并填。独立退回沿用 [remember](history.md)，登记时立即复验原案、换凭据和换主体。以 --history 指向受控目录，在下次 pack 或月结随包带走。也可用完整 intake 直接传入新案。不扫描聊天和周边目录。没有提供的事实不自动补齐。更正与退回自动成为[回归用例](regressions.md)。既往退回只提示，不能代替本次批准。

## 一次查多笔

[brief](briefing.md) 支持同一批请求中包含 questions 与 proposals。使用可信业务单据的真实键路径。问法有歧义时核查角色和路径，命中路径不等于仅凭中文就能答对。request.json 例如

~~~json
{"project":"本地维修","questions":[{"period":"2026-01","path":["items","K1","owner"],"question":"这笔维修款当时算谁的？"}]}
~~~

只需最近完整月结目录与程序。目录中的 superseded、state、交接索引及所有消费者投影均属于交付。缺档时先查已保留的证据，不能从今天的结果推定首次值。旧版没有保留的退回要补原始回函，不能追认。回归只证明已有样例及其结果仍一致，独立控制与模型推导分开查看。
