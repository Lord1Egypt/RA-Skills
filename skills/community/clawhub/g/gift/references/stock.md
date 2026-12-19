# 双仓库存作业

仅运营密钥。团队密钥没有库存工具。

## 回答口径

先核对 get_context 及 tools/list，再读 get_stock，未开账不报零库存。按两仓实存、占用、冻结、可用、调拨在途、待补、全项目缺口和运营预留分开回答。给出可执行建议，不把下单量当入库，不把仓内可用和预留相加。按需用 get_stock_orders 查归属。内部对账 PDF 用 report --project 项目标识 --basis stock --out 库存.pdf。按 references/workflows.md 生成 preview_stock 待办，包含出库、清仓、报损等敏感动作。仅在明确指示和有实际交接依据时准备。完整链接仅私发，持有人可执行该批，助手禁止代点。用 get_operation_status 和最新流水复核，不自动重试。

## 今日待办与收尾

先调 get_today。每项含 priority、title、detail、tool，部分带 args 提示（例如 accept 的调拨 ref、建议调拨份数、待交寄批次 ref）。args 不是授权：准备待办前先用 get_stock 取最新 version 并复核。closeout.steps 是收尾清单，phase 为 before_close 时全部完成才可准备 close；after_close 时 leftover 步骤要求用 leftover 登记余量去处（keep 留存、carry 结转、return 退回供应商，return 不超过未用预留）。closeout.ready 为真才建议进入结算。

## 作业规则

仅运营。先 get_stock 读取 active、version、defaultSite、sites、totals、transfers、alerts。active 为假先请运营盘点，两个仓都必须实报。free 是扣本仓冻结和已分仓占用后的数量，gap 含在途且扣未分仓待补，负值代表缺口。reserve 为额度。extraLimit 是现场新增上限，还须核对个人待补和原单。moreEvents 为真时 get_stock 可传 before 为本页最小 seq 读取更早流水。核对项目和版本，get_stock_orders 可按 site 或 memberId 过滤，每页 100，offset 从 0 开始。员工 ref 用已核实的 memberId，订单 ref 用订单 id，调拨 ref 用 transfers.id 字符串。不要用姓名猜编号。读取报表不产生待办。

每笔 preview_stock 必须传 action、最新 version、reason（真实凭据摘要，不写联系方式），以下为附加参数。不要自行补造收货或交寄事实。

- open 传 supplier 和 office 两个实存整数，不含以前已出库的货。receive 传本次新增到货 quantity。
- transfer 传实际发往公司的 quantity。accept 传 ref 和实际到达 quantity，可分批。short 同参数，仅已确认损失。close 将供应商剩余全部转在途并更改新单默认仓，实收仍用 accept。reopen 恢复新单默认仓。
- route 传 ref 和 site（supplier 或 office）。dispatch 传已制单且交寄的 ref。导出、打单不能当作出库。
- consign 传发货批次 ref（get_stock_orders 返回的 batches[].id），仅在供应商或仓库明确确认整批已交快递后准备，批次内未出库的邮寄单整批转运输中并扣减对应仓，不需要运单号。
- mail 传未导出、未打单的邮寄单 ref，可选 tracking，仅在运营确认已从公司存放点寄出后准备，一步完成换仓、出库和费用，不自动通知提单人。buffer 传公司仓缓冲 quantity（可为 0），只影响 suggestTransfer 和预警。
- 开账、清仓、恢复供应商、盘点、报损、短交只返回登录确认链接，没有 link_holder，提示运营登录运营中心确认。
- 回答补货与收尾时读 get_stock 的 officeTarget、suggestTransfer、extraLimitBy 和 closeout.steps，按未完成步骤逐条给建议，closeout.ready 为真才建议清仓或结算。
- shortfall 传 quantity，仅在供应商明确确认不再交付时准备。采购总量和运营预留同时减少，已到实物不变；预留不足时先按调拨规则回收额度，不自动取消员工明细。
- pickup 传自提订单 ref 和 quantity。pending 使用员工待补，extra 扣运营预留，两者用员工 ref 和 quantity。代领加 collector。batch 传 collector 和 items 数组，每项只含 ref、quantity，不超过 50 条不同自提单。
- count 传 site 和含冻结的实盘总量 quantity。freeze、restore、loss 分别冻结、解冻、冻结品报损，传 site 和本次数量 quantity。back 另传原单 ref，验收入仓仅冲减净出库。
- 一批一个待办。逐项说明数量变化、实际领取人、费用归属及预留影响。查 get_operation_status 后复读 get_stock 和关联订单。如版本已变、超时或结果未知，停止并核对，禁止自动重提。
