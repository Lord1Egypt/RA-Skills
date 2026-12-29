---
name: gitops-helm-syncwave-audit
display_name: "GitOps / Helm 清单漂移、Sync-Wave 依赖拓扑与生产环境配置差异审计器"
version: "1.0.0"
description: "Offline dependency, drift, environment parity and release readiness checks for rendered manifests."
description_zh: "离线核对同步依赖、在线漂移、有状态资源清理风险与环境差异，给出发布就绪度。"
---
# GitOps / Helm 清单漂移、Sync-Wave 依赖拓扑与生产环境配置差异审计器

用于发布前复核、漂移排查和自动清理预检。仅作静态辅助工具，不构成最终审计结论。漂移原因及删除影响需人工核实。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 UTF-8 文件 `input.json`。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。仅当原始路径参数恰为 `-` 时读取标准输入。`./-` 和指向同一文件的绝对路径均读取名为 `-` 的文件。文件与标准输入均使用 UTF-8，可带 BOM。
可选 `--format json|md` 默认 json，`-h/--help` 查看帮助。
输入或参数错误返回 1。成功默认返回 0，加 `--strict-exit` 后存在 CRITICAL 返回 2，仅 WARN 或无告警仍返回 0。

```json
{
  "policy": {"min_revisions": 3, "critical_cap": 59},
  "environments": {
    "prod": {
      "auto_prune": true,
      "revisions": 3,
      "values": {"feature": true},
      "desired": [
        {"id":"ns","kind":"Namespace","spec":{},"metadata":{"annotations":{"argocd.argoproj.io/sync-wave":"-1"}}},
        {"id":"cfg","kind":"ConfigMap","spec":{"feature":true},"depends_on":["ns"]}
      ],
      "live": [
        {"id":"ns","kind":"Namespace","spec":{}},
        {"id":"cfg","kind":"ConfigMap","spec":{"feature":true}}
      ]
    }
  }
}
```

上方 JSON 得分 100，无告警。`--demo` 含逆序、在线漂移和 PVC 清理风险，得分 0，严重 3 条、警告 5 条，严格模式返回 2。

## 输入约定

只接收规范化 JSON。固定结构拒绝多余字段，所有层级拒绝重复键。解码后的键和字符串值均拒绝 C0（U+0000–001F）、DEL 和 C1（U+007F–009F）、孤立代理码位、U+2028 和 U+2029。

- 对象和数组的可用嵌套深度取决于 Python 解释器、递归上限和当前调用栈。解析、校验或比较时触发递归深度限制，CLI 向标准错误输出“JSON 嵌套过深”，返回 1，不出具评分。在 Python 3.11.9 默认设置下单独运行 CLI，将上例 `prod.values.feature` 换成用 980 层数组包裹的 `0` 时通过，换成 1,000 层时返回 1。其他运行环境的边界可能不同。
- 所有 JSON 数字禁用科学计数法和非有限数。凡数值为整数（含小数部分全为零），绝对值不得超过 `999999999999999999999999999999`（30 个 9）。此限制覆盖所有环境、嵌套对象和数组，包括 `values`、两侧 `spec` 和其他注解，即使两侧相同或路径已豁免也会校验。非整数的小数不受此整数上限约束。
- 整数参数 `min_revisions`、`critical_cap`、`revisions` 和 `sync-wave` 也可用匹配 `-?[0-9]+(?:\.[0-9]+)?` 的字符串。数字和数字串均须满足上述整数上限及各字段范围，允许小数部分全为零和负零，拒绝布尔值。业务配置中的字符串保留字面含义。

|字段|类型和约束|
|---|---|
|environments|对象，必填 prod，可选 dev、staging。各环境按下列相同结构提供|
|policy|可选对象，可选整数 min_revisions ≥ 1、critical_cap ∈ [0,100]|
|desired / live|必填资源数组，分别为 Git 期望和受管在线快照，不可同时为空|
|values|必填对象，合并后的 Helm 环境配置|
|auto_prune / revisions|必填布尔值及非负整数，分别表示开启自动清理、可回滚历史版本数|
|allowed_diff|仅 dev、staging 可选，无重复的精确差异路径字符串数组，默认空|
|id / kind / spec|每个资源必填。前两项匹配 `[A-Za-z0-9][A-Za-z0-9._:/-]*`，spec 为规范化对象|
|depends_on|仅 desired 可选，无重复的同环境期望资源 ID 数组，默认空|
|metadata|仅 desired 可选对象，唯一可选字段 annotations 为对象，其他注解不参与排序|
|stateful|仅 live 可选布尔值，默认 false，true 用于补充自定义有状态资源|

ID 区分大小写，在每个清单内唯一，跨快照和环境使用相同逻辑标识。将非 spec 的受管字段投影到 spec，预先清除服务端默认值和敏感信息。
明确声明 CRD、Namespace、Secret 和迁移 Job 等依赖，工具不从名称推断依赖。
annotations 内 `argocd.argoproj.io/hook` 仅支持 PreSync、Sync（默认）、PostSync 三者之一，
`argocd.argoproj.io/sync-wave` 为有符号整数，默认 0。
注解键逐字匹配，区分大小写，不去除空格或零宽字符。波次键改为大写、末尾加空格或 U+200B 时均按其他注解处理，缺少精确键时波次仍为 0。

## 判定规则和边界

所有策略及评分均为**拟议 / PENDING_POLICY_PARAM**。

|条件|结果|
|---|---|
|阶段按 PreSync、Sync、PostSync 排序，同阶段按波次升序。使用者早于、等于、晚于前置资源|分别为 CRITICAL ORDER_INVERSION、WARN SAME_WAVE、通过|
|缺少前置资源或存在依赖环（含自环）|CRITICAL MISSING_DEPENDENCY 或 CYCLE，按 DFS 回边报告闭环，自环不重复报同波|
|同 ID 类型冲突、期望资源在线缺失、同类型 spec 差异|分别为 CRITICAL KIND_CONFLICT、WARN MISSING_LIVE、WARN SPEC_DRIFT|
|仅在线存在且自动清理开启且有状态|CRITICAL STATEFUL_PRUNE，其他仅在线资源为 WARN LIVE_ONLY|
|dev 或 staging 与 prod 的 values 或期望 kind、spec 存在未豁免差异|每路径 WARN ENV_DIFF|
|期望主容器数组空或缺失、单个镜像缺失或未固定摘要|分别为 WARN IMAGE_UNKNOWN、WARN IMAGE_UNPINNED|
|revisions 小于、等于、大于 min_revisions（默认 3）|分别为 WARN LOW_RETENTION、通过、通过|

内置有状态 kind 精确匹配 PersistentVolumeClaim、PersistentVolume、PVC、StatefulSet、Database、DB、PostgreSQL、MySQL、MongoDB，stateful=false 不覆盖内置判断。
例如仅在线存在、开启自动清理且未指定 stateful 时，`PVC` 触发 STATEFUL_PRUNE，`pvc` 触发 LIVE_ONLY。
工作负载按 kind 精确匹配。Pod 取 `spec`，Deployment、StatefulSet、DaemonSet、ReplicaSet、Job 取 `spec.template.spec`，CronJob 取 `spec.jobTemplate.spec.template.spec`。检查其中的 containers、initContainers、ephemeralContainers。
desired 和 live 均校验类型，包括仅在线存在或同 ID 类型冲突的资源。已提供的模板路径节点须为对象，容器组须为对象数组，image 须为字符串。类型错误返回 1，不出具评分。
仅 desired 触发 IMAGE_UNKNOWN 和 IMAGE_UNPINNED。缺失的模板节点按空对象处理。主容器组 containers 缺失或为空时报告前者。任一容器缺少 image 或其值未整体匹配 `[a-zA-Z0-9][a-zA-Z0-9._:/-]*@sha256:[0-9a-f]{64}` 时报告后者，只核对格式。

对象按键、数组按索引比较，缺项报告首个缺失节点。布尔与数值不同。路径按 JSON Pointer 转义，~ 写作 ~0，/ 写作 ~1。
环境豁免只精确匹配 `/values/...` 或 `/resources/...`，例如 `/resources/api/spec/replicas`，不影响在线漂移检查。
每条严重扣 25、警告扣 5，从 100 起扣至最低 0，有严重风险再取与 critical_cap（默认 59）的较小值。

## 输出

JSON 顶层字段如下，整数均为无小数位的十进制字符串。

- title、policy、disclaimer 分别为标题、拟议标记、辅助工具声明。
- min_revisions、critical_cap、critical、warnings、score 分别为生效阈值、封顶值、严重数、警告数、综合分。
- schedule 为对象数组，每项含 env、resource（ID）、phase、wave。环境顺序 dev、staging、prod，同阶段同波按 ID 展示，不保证实际先后。
- alerts 为对象数组，每项含 level（CRITICAL 或 WARN）、code、env、resource、detail。环境级资源标识为空串，detail 为路径、依赖、环、类型或说明文本。
- Markdown 展示声明、评分、同步顺序和告警。顺序表和告警中的资源 ID（含前置资源及环路径中的 ID）用行内代码显示。ENV_DIFF 的 `/resources/...` 路径整体用行内代码显示，例如 `/resources/cfg/spec/feature`。`/values/...` 路径按转义后的普通文本显示。两类路径在 JSON 中均保留原始 JSON Pointer，resource 为空串。

工具不连接集群，不渲染 Helm、不读取原始 YAML，不验证签名或运行健康度。差异不能证明发生过手工 kubectl edit。

## 资源索引

- `engine.py` — 离线入口及内置演示
- `test_engine.py` — 单元测试与 CLI 验证
- `SKILL.md` — 输入协议、示例与判定规则
