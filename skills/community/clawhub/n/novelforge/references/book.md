# 作品控制
以下命令均以 `python3 scripts/novelforgectl.py` 为前缀。旧项目保持原流程，首次 `book advance ROOT` 显式启用；`book status ROOT` 查询。记录保存在 `.novelforge/state/book.json`。

1. 立项后 advance 到规划，`book plan ROOT plan.json` 输入 `{"chapters":["v01-c01","v02-c01"],"group":5}`，按顺序列全章，以连字符前缀分卷。再次 advance 到创作。
2. 按章节流水线完成结算。每组及卷末不足一组时执行 `book review ROOT record.json`，示例 `{"kind":"group","chapter":"v01-c01","issues":[],"evidence":"第一章末主角拒绝交易，代价已出现"}`。卷末另交 volume。问题未清空不得推进。
3. 有伏笔时全部结算后 `book hooks ROOT hooks.json`，如 `{"events":[{"id":"h1","chapter":"v01-c01","state":"introduce","quote":"正文原句","required":true,"window":[0,1]}]}`。按章节顺序补齐 progress、payoff 或 retire，窗口为从零起的闭区间，结算 hook 事实需有同名 state。必收不能废弃。
4. advance 到收束，末章提交 ending 复盘，额外要求 main_closed、characters_checked 均为 true。advance 到精修，末章依次交 structure、characters、pacing、language 四轮记录，再 advance 定稿。`book reopen ROOT` 返回创作并清空复盘，先保存旧记录。
5. `replan preview ROOT request.json` 接受 `{ "chapter":"v01-c01", "blueprint":{} }`（填完整蓝图），`replan confirm ROOT request.json --preview-hash HASH` 确认。已结算转回改。
6. `retcon preview ROOT CHAPTER --text FILE` → `retcon start ROOT CHAPTER --text FILE --confirm TOKEN`。在返回的隔离工作区按序重审，`retcon resume ROOT ID --settlement FILE` 逐章重结算；再依次执行 `retcon verify ROOT ID`、`retcon commit ROOT ID`。查询 status，中断切换用 rollback，参数均为 ROOT ID。切换时暂停其他写入。
