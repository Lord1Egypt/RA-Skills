# Helm / Kubernetes 部署

## 启动前检查版本

有网络且没有指定 Chart 时，从 Skill 目录执行版本检查。此工具依赖 Python 3、PyYAML 和 curl。第一条只查版本，第二条用于已有 Kubernetes 的新装，第三条用于指定版本，按任务选择一条。

```bash
python3 scripts/helm-release.py
python3 scripts/helm-release.py --download ./charts
python3 scripts/helm-release.py --version 1.0.3 --download ./charts
```

- 从[官方索引](https://oceanbase.github.io/ob-operator/index.yaml)选择最高的非弃用稳定版，忽略预发布版本。仅下载官方仓库中对应版本的文件。工具检查 SHA-256、Chart 名称、版本和归档路径，不覆盖已存在的文件。核对输出中的版本、来源和摘要，保存到本次记录。索引和摘要来自同一发布方，不是独立签名。
- 已有 Kubernetes 新装时，使用输出的 `Verified` 文件作为 `CHART_FILE`。核对以下包契约、镜像可用性、资源和存储，继续 lint、渲染及安装验证。新版本需按其实际模板重新确认参数。下载成功本身不能证明部署兼容。
- 专用机 `single-lab.py helm` 固定打包 Chart、K3s 和镜像清单。若官方版更新，明确告诉用户两个版本。用户明确要求最新版时，不得静默安装旧版。改用符合要求的已有 Kubernetes 部署流程，或使用已同步新版锁文件的 Skill。
- 已有集群查询版本只读。升级另按[生命周期流程](lifecycle.md)检查原版本、变更、备份和回退。无法联网核验时说明最新版本未知。专用机部署需按固定清单联网下载，下载失败或摘要不符时停止。
- 发布维护时，更新 `single_lab/files.lock`、Chart、许可证及第三方声明的下载地址和摘要，按目标架构复查 `images.lock`，同步部署与运维脚本及测试。旧实例的原始包校验必须保留。先跑离线用例和 Helm 渲染，再在专用机完成实际验收。

## 确定目标和包契约

先解析本地已校验 Chart 的元信息、values、schema（如果提供）、USAGE/NOTES 和依赖。Chart 文件名可保留旧 lakehouse 命名，不根据 OceanSeek 产品名推断包名、资源名或仓库名。

记录明确的 `CONTEXT`、`NAMESPACE`、`RELEASE`、`CHART_FILE`、全部 values。避免通过改全局 current-context 影响其他工作；使用显式参数：

```bash
HELM=(helm --kube-context "$CONTEXT" -n "$NAMESPACE")
KUBE=(kubectl --context "$CONTEXT" -n "$NAMESPACE")
VALUES=(-f values.yaml)
# 有其他覆盖时，按实际顺序追加：VALUES+=(-f values.external.yaml)
helm show chart "$CHART_FILE"
helm show values "$CHART_FILE"
"${HELM[@]}" lint "$CHART_FILE" "${VALUES[@]}"
```

values 只覆盖用户要求的项；合并后的列表行为见 customization.md。检查渲染的实际对象和 images，不能只靠 lint。官方 Helm 文档规定 `helm template` 的 `lookup` 返回空对象；离线渲染只用于无 `lookup` 的对象或与真实安装结果对照，不能宣称会看到已有资源。server dry-run 需目标集群权限并可能显示 Secret，私密保存输出。首次 CRD/hook 引导不一定能被单次 dry-run 完整验证；说明限制，不能因此跳过真实安装后的就绪检查。

## 安装和验证

基线安装等待 35 分钟；新版本等待值应大于其初始化/就绪 Job 预算。示例前提是本次任务已授权安装、环境检查通过：

```bash
"${HELM[@]}" upgrade --install "$RELEASE" "$CHART_FILE" \
  --create-namespace "${VALUES[@]}" \
  --wait --wait-for-jobs --timeout 35m
"${HELM[@]}" status "$RELEASE"
"${KUBE[@]}" get pods,jobs,pvc,svc
"${KUBE[@]}" get obclusters,oblogserviceclusters
"${KUBE[@]}" get events --sort-by=.lastTimestamp
"${HELM[@]}" get notes "$RELEASE"
```

CR 短名先从版本包/API discovery 核对。部署成功要检查 CR 就绪、常驻 Pod 就绪、PVC Bound、初始化 Job Complete、SQL 可认证。基线成功 readiness hook Job 会删除，成功后 NotFound 不一定是故障。

慢环境需要分别设置 Job 和 Helm 客户端的时限。公开 1.0.0 的一个发布包支持以下组合。先核对本地包的 schema 和模板，再把这三个值放入本次覆盖文件，沿用全部 values 执行 lint/template。

```yaml
initialization:
  deadlineSeconds: 1800
prerequisites:
  timeoutSeconds: 1800
native:
  readiness:
    timeoutSeconds: 3300
```

在该包中，存储初始化与前置 Job 的 `activeDeadlineSeconds` 各为 1800，前置任务的 schema 上限也是 1800。就绪进程等待 3300 秒，其 Job 加 30 秒余量。对应安装可使用 `--wait --wait-for-jobs --timeout 60m`。检查事件和实际 Job 的时限，区分镜像拉取消耗的时间、Job 超时和 API 中断。Helm 的时限按 Kubernetes 操作计算，整条安装命令的总时长可能超过这个值。

失败诊断时不默认使用 `--atomic` 或自动 rollback；保留最早事件和失败 Job。先区分 Chart 问题和节点/沙箱问题：cert-manager 或初始化 Job 卡在 `ContainerCreating`、拉取 pause/coredns 等系统镜像失败时，修复基础设施镜像可达性或导入匹配 airgap 包；随后用同 release/namespace/Chart/values 重试，不删除已创建的保留资源。数据库 CR 已进入 failed 时，先读匹配版本 Operator 恢复说明；重复 upgrade 不会重置 failed 状态。不猜测 patch status 的恢复命令。

K3s 默认通过 Kine 使用 SQLite（`<data-dir>/server/db/state.db`）保存 Kubernetes 对象；这不是 OceanSeek 业务库，也不是 PostgreSQL。若 Helm 首次创建 CRD 超时，先看 K3s 日志中的 SQLite/Kine 慢查询、`database is locked`、API TLS handshake timeout、containerd 启动超时、时钟跳变、`hrtimer` 或 TSC 告警。共享宿主冻结时先停止 K3s 防止崩溃循环，保存日志、SQLite/WAL 完整性检查和 data-dir 同步写基线；可在另一块健康盘重建集群后重试，但不要在冻结宿主上反复重装或删除失败 release。

同 release、namespace、values 重试的前提是基础设施已修复且保留资源仍与 release 匹配。先核对失败 Hook 的 Job 状态、退出码及 Helm 历史，只记录脱敏结果。卸载中断后，从 Kubernetes API 核对两个数据库 CR 的 UID、删除时间、finalizer 和从属资源，再与卸载前快照对照。`meta.helm.sh/release-name` 和 `meta.helm.sh/release-namespace` 仅记录归属，不含 revision。已有 CR 的更新不会重新初始化数据库。需要保留数据时按选定版本的恢复说明处理，保留原桶和卷，避免通过修改 CR status 或删除资源来强行初始化。

用 `sudo env KUBECONFIG=... helm ...` 时先执行 `sudo env ... helm env` 并脱敏核对 `HELM_KUBETOKEN`、`HELM_KUBECONTEXT` 和 `HELM_KUBEAPISERVER`。外层继承的这些变量会覆盖 kubeconfig；发现非空值时用 `sudo env -u HELM_KUBETOKEN -u HELM_KUBECONTEXT -u HELM_KUBEAPISERVER ...`，并用 `kubectl` 和目标 context 核对身份。不要因 kubeconfig 可读就假定 sudo 后的 Helm 使用同一认证。

## 共享组件

基线发布 Chart 可以引导 CRD、cert-manager 和 Operator；源码 Chart 与发布 Chart 默认行为可能不同。已有共享组件由其管理员维护，不能为一个实例替换镜像或删除 CRD。

公开 1.0.0 核对包复用兼容 Operator 的参数为 `--skip-crds --set operator.enabled=false`，并兼容旧基线的 `skip-operator=true`。按目标 Chart 的依赖条件和引导模板选用，不能把 `prerequisites.enabled=false` 当作关闭 Operator 的同义开关。仅在所需 CRD、cert-manager、Operator 和 webhook 已就绪且兼容时复用；`--skip-crds` 不会安装缺少的 CRD。Dashboard、对象存储和 ODP 复用/关闭见 customization.md。

## 访问

先读取实际 `get svc` 和 NOTES 中的查询命令。Helm NOTES 可能在 NodePort 分配前渲染，`helm get notes` 不会重新渲染；将 NOTES 中的查询改写为前文的 `"${KUBE[@]}"` 或 `"${HELM[@]}"` 命令前缀，按选定 context 和 namespace 获取当前端口及凭据引用。检查示例自带的 namespace 或 context，避免重复参数覆盖目标。Service 重建后端口可能变化。

公开 1.0.0 核对包的 SQL Service 为 `<release>-sql`，默认 Service port 是 2883，客户端从集群外访问的是实际 NodePort。默认两个 ODP 副本，Service 指向 ODP:2883；`obproxy.enabled=false` 只把后端切到 Observer:2881，Service port 仍取 `sqlService.port`。不要因关闭 ODP 就把 port-forward 的 Service 端口写成 2881。Dashboard 的 Service 为 `oceanbase-dashboard-<release>`，默认 Service port 为 80；仍以目标集群实际对象为准。

仅当用户选择集群内访问或端口转发时，才叠加 [values-clusterip.yaml](../assets/values-clusterip.yaml)，并将其加入完整 values 记录。资源调优不改变原访问方式。ClusterIP 场景先找到本 release 对应的 Service 和实际端口，赋值 `SQL_SERVICE`、`SQL_SERVICE_PORT`、`LOCAL_SQL_PORT`：

```bash
"${KUBE[@]}" port-forward --address 127.0.0.1 \
  "svc/$SQL_SERVICE" "$LOCAL_SQL_PORT:$SQL_SERVICE_PORT"
```

浏览器在其他电脑且 kubectl 在远程主机时，还需浏览器电脑到该主机 loopback 的 SSH 隧道。Dashboard 单独转发；不能用 SQL 端口打开页面。

基线 Dashboard 的 `admin` 初始密码与数据库 `root@sys` 密码独立。用 NOTES 和实际配置定位 Secret，支持自定义 rootExistingSecret，不固定自动生成的 Secret 名。已授权验收时，可通过不回显的目标环境安全凭据通道，将 Secret 直接供客户端使用或写入权限 0600 的临时客户端配置，用后清理；禁止密钥进入命令参数、工具输出、环境转储和报告。只有缺少安全通道时才转交用户在私有终端完成取密和验证。部署记录只保存凭据引用。部署成功后的最终答复按[交付要求](../SKILL.md#交付结果)另附供用户在私有终端执行的数据库初始密码获取命令。是否要求首次改密取决于实际 Dashboard 配置；公开 1.0.0 核对包的 `dashboard.requirePasswordResetOnFirstLogin` 默认为 false。需要改密时按 Dashboard 流程执行，凭据轮换另见 operations.md。

### 获取数据库初始密码

以下 Bash 命令仅供用户在私有终端执行。交付前将示例中的 kubectl 上下文、命名空间、Secret 名和键替换为实际值，沿用部署使用的 kubeconfig。含点号的键需按 JSONPath 规则转义。仅在读取、解码均成功且结果非空时打印密码并换行。

```bash
(set +x; set -o pipefail; pw=$(kubectl --context default -n oceanseek get secret oceanseek-db-root --allow-missing-template-keys=false -o "jsonpath={.data.password}" 2>/dev/null | base64 -d) && test -n "$pw" && printf "%s\n" "$pw" || { echo "Cannot read database password" >&2; exit 1; })
```

## 运维边界

通过 single-lab.py 安装的**独占单节点测试机**可按[单机启停](lab-ops.md#停止和恢复)执行整机维护。该流程会暂停节点调度，仅适用于可回收的专用环境。

基线没有整套湖库暂停开关，没有 `helm stop/start`。删 Pod 会被控制器重建；缩容 Operator 会影响所有受管实例。停机需求先检查目标版本是否提供暂停能力，否则报告限制并制定管理员认可的停机方案。

需要重启 Dashboard 时，先发现属于本 release 的 Deployment，再执行 `rollout restart` 和 `rollout status`；它可能与监控组件同 Pod，会一起短暂中断。

普通卸载和清理旧业务卷是两项独立操作，每项都需输入一次 `Y` 或 `y` [确认](lifecycle.md#卸载前确认)。这两项操作都保留 MinIO 及其数据卷、桶、对象和访问凭据。仅在明确选择删除内置对象存储和桶内数据时，使用[单机完整销毁](lab-ops.md#完整销毁)。卸载以已安装 revision 记录的 Hook 为准。部分版本即使标记 CR 为 keep，也会先通过 pre-delete Job 删除数据库。保留业务数据时，先核实下述版本差异。[卸载与数据保留](lifecycle.md#卸载和删除数据)
