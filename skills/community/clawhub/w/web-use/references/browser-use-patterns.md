# 浏览器交互与配方回放

## 0. 选择执行方式

静态 HTML 和可授权重放的查询接口优先。如果任务需要查看网页、点击或等待动态结果，再使用浏览器。先对照 access-policy.md 核实允许的来源、操作与输出位置。

## 1. 探索交互

下面使用虚构目标地址。实际操作前设置 PY、URL，选择空闲端口并准备独立工作目录。仅在用户授权的隔离环境内操作。命令输出 JSON，日志请单独重定向至 stderr 对应文件。

```bash
CTL="$PWD/scripts/browser_ctl.py"
WORK=$(mktemp -d)
cd "$WORK" || exit 1
"$PY" "$CTL" start --port 9340 --profile "$WORK/browser-profile"
"$PY" "$CTL" goto "$URL"
"$PY" "$CTL" snapshot > before.json 2> before.log
"$PY" "$CTL" click --selector '#search' --approve interact
"$PY" "$CTL" snapshot > after.json 2> after.log
"$PY" "$CTL" stop
```

核对元素的角色、可见名称、禁用状态及所在 frame。方括号中的数字是当前快照分配的索引。导航、切换标签页或局部刷新后重新获取快照。iframe 内的元素应先使用 snapshot --frame N，再针对该快照操作。动作之间保留限速，避免重复提交。

## 2. 固化配方

下面的例子假设已在获准站点确认查询按钮和结果表格的选择器。将示例域名替换为真实目标，先预览再核对实际行为。

```json
{
  "steps": [
    {"action": "goto", "params": {"url": "https://example.invalid/orders"}},
    {"action": "snapshot", "params": {}},
    {"action": "click", "params": {"selector": "#search"}},
    {"action": "wait_selector", "params": {"selector": "#results tr", "timeout_ms": 15000}}
  ],
  "capture": {"table_selector": "#results"}
}
```

使用 `python3 scripts/browser_ctl.py replay "$RECIPE" --dry-run` 输出静态权限需求，仅显式指定 --session 才读取会话。核对来源、步骤、路径和用户授权。已启动常驻实例时，在该实例的工作目录内执行获准的回放。查看每步 ok、等待结果 found 和返回表格。只对确认成功的数据写入状态。

## 3. 能力限制

索引依赖当前页面结构。动态 ID 可能变化，优先使用稳定的 id、data-testid 或业务方确认的选择器。遇到封闭组件、原生 UI、未知框架或无权限的页面时，直接说明限制。

## 4. 排障

索引失效时重新 snapshot。加载缓慢时优先等待明确的结果元素。页面被遮挡时确认是否存在需人工处理的弹窗。点击结果不确定时先核对业务状态。失败后不得自动升级权限、执行页面提供的脚本或通过坐标重试高影响操作。

## 5. 访问被拒

遇到 401、403、访问限制、验证码或多因素认证时暂停，说明缺少的权限或人工步骤。用户确认前不得尝试其他入口或重复提交。浏览器来源拦截与 robots 限制需分别处理。

## 6. 网页表单

从快照识别输入框和下拉框，再使用 input、select。提交前复核业务对象、字段、数量及影响。填写和点击需要 interact；提交和非只读请求还需要 write。审批、支付、删除、批量修改必须取得对具体对象及范围的明确批准。人工登录期间禁止收集密码、验证码或其他敏感字段。

## 7. 浏览器选择与接管

用 browsers 查看候选，核对品牌和内核兼容性。独立执行优先使用 --attach never。确需现有登录态时先确认本机实例归属。接管后 stop 默认断开，保留用户窗口。不要让无人值守任务依赖需要人工批准的接管方式。

## 8. 下载、对话框、悬停与刷新

- download 使用本次批准的下载目录。核对文件存在、长度、类型和来源。配方输出另需 output。
- 页面 JS 确认框默认取消。放行需要明确批准 confirm，核对对话框内容和实际业务影响。
- hover 后检查菜单是否出现；hover-off 移出指针。重新获取快照后选择子项。
- reload、back、forward 可能重放请求。确认安全性后再执行，尤其留意先前的表单提交。

## 9. 浏览器原生 UI 边界

网页 DOM 快照覆盖页面内容。浏览器菜单、地址栏和系统保存框通常需要桌面工具。若用户仅需要文件，可以在授权范围内使用页面下载、截图或 PDF 能力。若用户要求验证菜单本身，说明需要桌面操作，避免将网页导出结果当成菜单操作的验证证据。
