# 环境检查

先读取选定包的要求；下面的版本和资源数值仅是 [历史基线](compatibility.md)，用于识别明显不足。检查结果分为 PASS、BLOCKED、UNKNOWN；权限不足或未检查不记作通过。

在目标文件系统创建含凭据的临时目录时，先用 `mktemp -d` 建立专用目录并确认权限为 0700。文件系统可能继承默认 ACL，此时单独设置 `umask 077` 仍可能创建组可读文件。临时客户端配置、含密码的 values 和私钥用 `mktemp` 或显式 0600 创建，再写入内容。用 `stat` 核对，必要时用 `getfacl` 检查实际访问权限。

## OCP

全新四机联测先读[专用测试机要求](ocp-lab.md)。已有站点先按 [OCP 部署](ocp.md) 核对站点、Agent、软件包、主机互通、对象存储和路径。主机资源检查可复用下列 Linux 命令，OCP 管理的主机无需先安装 Docker 或 Kubernetes。

## Linux / Compose

在目标主机执行只读检查；按实际权限使用 sudo，不自动将用户加入 docker 组：

```bash
cat /etc/os-release
uname -m
nproc
free -h
df -hT
df -i
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT
ip route
timedatectl status
docker context show
docker version
docker compose version
docker info --format '{{.DockerRootDir}}'
docker compose ls
docker ps --format 'table {{.Names}}\t{{.Ports}}'
ss -ltn
```

- 明确 Docker context 指向哪台主机。若是远程 daemon，CPU/磁盘/端口检查必须在 daemon 所在主机完成，而非只检查客户端电脑。
- 本版单机 Compose 体验环境按 Linux amd64、Engine 24+、Compose v2.23.1+、至少 2 vCPU（建议 4 vCPU 或以上）检查。建议预留 250 GiB SSD 空间。单机轻量体验已在 24 GiB 独立数据盘上完成首装和停启回读，空白机安装器要求格式化后至少 23 GiB 可用。小盘提示用户持续关注数据文件、对象存储和日志的共同增长，避免写满。已有镜像的主机应按剩余可用空间及待新增内容核算。已有 Docker 可复用，先核对项目名、端口、网络和卷。空白机安装器另有专用机要求。
- 按[内存预算](compose.md#整套服务的内存预算)检查整套服务。扣除系统和其他应用需要保留的空间，核对 Docker 所在 Linux 主机的 `MemAvailable`、虚拟机和父 cgroup 的剩余额度，取可用量中的最小值并向下取整到 GiB。宿主机或 Docker 虚拟机的总内存不能代替可用量。用户只描述整机容量时自动选档，无法取得可用量时再请用户补充。用户指定的部署预算必须满足 6 GiB 下限并且能放入可用量。预算已含对象存储、监控及初始化任务。容器上限之和不代表启动时会立即占用同等内存。
- 对 DockerRootDir、实际 bind mount、命名卷分别检查所在挂载点容量和 inode；目录在大盘路径下不代表大盘已挂载。已有 daemon 的 data-root 迁移影响所有容器，不属于自动修复。
- 从最终 Compose 配置提取实际发布端口。历史默认只有主机 SQL 32881 和 obshell 32886；2882、50051/50052、9000 等容器内部端口不需预留同号主机端口。`ss` 无监听不证明 Docker NAT 端口空闲，结合已有容器映射检查。
- 对每个待发布的地址、协议和主机端口核对现有占用。例如对 TCP 执行 `ss -H -ltn "sport = :$PORT"` 并核对 Docker 端口映射。通配地址还要比对具体地址上的监听。新装时存在重叠就记录服务和端口并停止；已有项目重试时先确认占用者是否为本项目应复用的容器。保留其他服务，释放测试监听或使用获准的新端口后，重新渲染并复核。
- 用实际目标目录的 `df -Pk -- "$DATA_PATH"` 取 Available 列（KiB），和发布包对该文件系统要求的空闲容量统一单位后比较。路径不存在、预期挂载缺失或结果无法读取时停止；空间不足时记录路径、实际余量和所需余量，在修正挂载或扩容后重查。同一文件系统的可用空间只计算一次。
- 在线 Compose 安装先用同一项目和完整配置执行 `docker compose ... pull`，单个依赖失败时记录服务、镜像摘要和 registry 错误。修复仓库访问后沿用相同配置重试。若要证明仓库当前可达，应从节点用已认证的 registry 客户端读取该平台清单并核对摘要。有缓存的节点对固定摘要执行 Compose pull 可能成功，即使仓库已对该引用返回 404。单独记录本地缓存可用和仓库可用两项。离线路径核对运行时已有的同平台同摘要镜像，并使用与本版兼容的本地拉取策略。恢复后再检查相应 Job 或服务是否实际完成，保留原卷和凭据。
- 新建实例检查 Compose subnet 与主机路由、VPN、其他 Docker 网络冲突；换子网必须同时校验固定 IP。
- 检查发布源、所有镜像仓库和对象存储的 DNS、代理、CA、凭据及实际目标节点可达性。客户端能下载 Chart 不代表 kubelet 能拉镜像。
- 嵌套平台容器即使能申请机器，也可能因只读 cgroup、缺少 cgroup/SYS_ADMIN 能力或 Docker daemon 无法启动而不能承载 Compose。发现这些迹象时不要反复重装 Docker；改用 baremetal/KubeVirt VM 或平台 K3s Lab。
- SELinux 保持当前安全策略；先查标签、挂载权限、运行 UID/GID 和相关 AVC，不直接执行 `setenforce 0`。

缺 Docker/Compose 时按识别到的发行版，读取 [Docker 官方安装说明](https://docs.docker.com/engine/install/) 与 [Compose plugin 安装说明](https://docs.docker.com/compose/install/linux/)。先检查已有 Docker/Podman/containerd 用途，安装匹配版本；不要默认卸载其他运行时或套用另一发行版的软件源。

## Kubernetes / Helm

```bash
kubectl config get-contexts
# CONTEXT、EXPECTED_API 取自独立确认的部署目标。不要从待检 kubeconfig 反填预期值。
: "${CONTEXT:?先选择目标 context}" "${EXPECTED_API:?先确认目标 API 地址}"
KUBE=(kubectl --context "$CONTEXT")
actual_api=$("${KUBE[@]}" config view --minify -o jsonpath='{.clusters[0].cluster.server}') || exit 1
if [ "$actual_api" != "$EXPECTED_API" ]; then
  printf 'BLOCKED: context %s 的 API 地址与部署目标不符\n' "$CONTEXT" >&2
  exit 1
fi
"${KUBE[@]}" version -o yaml
"${KUBE[@]}" get nodes -o wide
"${KUBE[@]}" get storageclass
"${KUBE[@]}" get pv
"${KUBE[@]}" get pvc -A
"${KUBE[@]}" get svc -A
helm version --short
helm --kube-context "$CONTEXT" list -A
"${KUBE[@]}" get crd obclusters.oceanbase.oceanbase.com oblogserviceclusters.oceanbase.oceanbase.com
```

CRD 名称先由实际包确认；首次安装时不存在不自动判失败，已有共享 Operator 时必须检查存在、版本和 webhook 可用性。根据具体资源分别执行 `"${KUBE[@]}" auth can-i`，不要只用是否拥有 cluster-admin 判断可部署。需要查节点、StorageClass、CRD、RBAC 和部署命名空间内的工作负载/Secret/PVC；共享基础设施安装另需集群级权限。

- 历史基线为 Helm 3、Kubernetes 1.33–1.36；单机体验约 16 vCPU/32 GiB/350 GiB 空闲数据盘。版本兼容性必须看目标包，不从这个范围推断未来版本。
- 公开 1.0.0 核对包的 Observer、三个 LogService 和两个 ODP 的配置预算合计 11 CPU/26 GiB；默认 Observer OBAgent 另需 500m/512 MiB，还要加 Dashboard、对象存储、控制器、初始化 Job 和系统余量。16 vCPU/32 GiB 不能作为任何节点负载下均可调度的保证。该包新集群路径携带的 cert-manager 要求 Kubernetes 1.33–1.36；复用其他兼容组件的路径另行核实。
- 统计节点 allocatable 与已分配 requests；没有 metrics-server 时 `kubectl top` 不可用不代表节点空闲。逐节点检查调度标签、污点、拓扑、亲和性和架构。
- 检查 StorageClass provisioner、访问模式、volumeBindingMode、回收策略和扩容能力；`local-path` 仅是历史体验选项，本地 PV 绑定节点，不意味着跨节点 HA。
- 数据盘预算包含 Observer、三套 LogService、对象存储和 Dashboard/监控 PVC，以及镜像层和日志。共享磁盘上的多个 PVC 标称容量不代表已预留物理空间。
- 根据包判断 cert-manager/Operator 是预装还是由 Chart 安装；复用时检查版本/API/webhook 和作用域，不自动升级已有共享组件。
- 从实际 Service type 检查入口。NodePort 范围取自集群配置并核对已分配 Service；不要将 Compose 默认端口用于 Helm。ClusterIP 需明确用户端的 port-forward/Ingress/代理路径。
- 若需要新建 Kubernetes，先按用户已授权的发行版/拓扑准备，再读对应官方文档；不把安装 K3s、重置 kubeconfig 或停止现有集群作为默认步骤。
- 远程安装 Kubernetes 前记录 SSH 客户端地址和回程路由（Linux 用 `ip route get <客户端地址>`）。选择 Pod/Service CIDR 时避开宿主、管理网络和这条路由；即使 VM 网卡与 Pod CIDR 不重叠，网关另一侧的管理地址也可能落入 Pod CIDR。
- 新建或复用 K3s/Kubernetes 时，先检查宿主 `/sys/fs/cgroup` 的 cgroup 版本，并对照目标 K3s/Kubernetes 明确版本要求。例如 cgroup v1 宿主可能不被某个较新的 K3s kubelet 支持；不能因集群文档的宽泛大版本范围而跳过版本核对。
- 共享 KubeVirt/共享宿主先做 60 秒稳定性基线：记录 `date +%s.%N` 前后差值、`uptime`、`iostat -x 1 5`、`dmesg -T` 中的 `hrtimer`/`TSC`/时间跳变；在 K3s data-dir 和根文件系统分别做 1 MiB `conv=fsync oflag=sync` 基准并设置外层 `timeout`。SQLite/Kine 空闲时读 1–10 秒、正常盘 1 MiB 同步写约 1 秒、异常窗口同一命令超过 40 秒，是宿主冻结信号；只看 CPU、内存和空闲 I/O 会漏判。宿主级冻结是部署阻塞项，不能靠重启 K3s 或修改 Chart 修复。
- kubelet/节点 Ready 不证明 Pod sandbox 镜像可拉取。检查 pause/coredns/local-path/metrics-server 等系统镜像的节点可达性、缓存或 airgap 导入状态。离线导入时记录 airgap 包来源和 SHA256；修复后删除一个可丢弃的测试 Pod 或执行 Job 验证 sandbox 创建，再安装业务 Chart。
- 业务镜像也要做节点级可达性或离线导入预算。Chart 指向 quay.io 且目标节点直连只有 KB/s 时，慢层下载会在 ImagePullBackOff 内持续占时；先核对本机或可信源的完整镜像摘要与架构，再用 `skopeo copy`、SHA256 和 `ctr images import` 导入目标运行时。导入后用可丢弃 Job 或 `ctr images list` 证明目标引用可解析，不要只验证本地文件存在。
- 多架构 OCI airgap 包可能只保留当前架构 blob，但顶层 index 仍声明其他平台；直接导入会报 child digest not found。先校验每个 index/manifest/config/layer 的 digest、size 和架构，再裁剪并重新计算父级 digest 与 size。用当前 K3s 自带的 `ctr images import --all-platforms` 完成导入；不要加 `--local --digests`，K3s 1.34 实测会在 checkpoint 检查中查找匿名导入名并导致 `CreateContainerError`。
- 在 sudo 下执行 helm/kubectl 时，`KUBECONFIG` 可能被丢弃。使用 `sudo env KUBECONFIG=/path/kubeconfig ...`，或把 kubeconfig 放入 sudo 保守路径；从实际生效的 kubeconfig 的 `config get-contexts` 列表选择已确认的目标。即使默认 context 指向其他集群，后续命令也沿用显式目标。
- `sudo` 也可能继承 `HELM_KUBETOKEN` 等客户端覆盖变量。preflight 必须核对 `sudo env ... helm env` 的实际取值；非空时显式 `sudo env -u HELM_KUBETOKEN ...`。用 `kubectl auth whoami` 或等价命令确认目标身份，不要用 token 冒充 kubeconfig 客户端证书。
- NodePort 可达性不要用 `ss -ltn` 判断：kube-proxy 使用 iptables/eBPF 时可能没有同号监听 socket。用实际客户端协议访问该 IP:NodePort，或从集群外执行等价连接测试。
- 新建单节点 K3s 后，安装器返回成功不等于 SSH 服务仍可用。当前共享 KubeVirt 环境连续两次复现：K3s 首次启动后数分钟内 SSH 端口失联，即使短时探测/看门狗也无法完成验证；平台订单仍显示 READY，但 SSH 端点已不可达。此时不要把“平台 READY”当成交付健康，应保留安装前校验、启动配置和失联时间线，按失败释放订单。若必须继续验收，申请新订单后改为平台 K3s Lab、裸金属或其他已验证宿主，不要在同一类共享 KubeVirt 宿主上反复重试。

通过后生成资源/入口/存储计划，再进入相应部署步骤。网络策略和防火墙仅针对实际客户端来源及必要端口修改。
