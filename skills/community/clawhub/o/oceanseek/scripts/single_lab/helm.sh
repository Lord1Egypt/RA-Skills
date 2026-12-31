tar -xzf helm.tgz linux-amd64/helm
sudo -n install -m755 linux-amd64/helm k3s /usr/local/bin/
sudo -n ln -s /usr/local/bin/k3s /usr/local/bin/kubectl
sudo -n mkdir -p "$base/k3s/agent/images"
sudo -n cp k3s-airgap-images-amd64.tar.gz "$base/k3s/agent/images/"
if [[ $(stat -fc%T /sys/fs/cgroup) != cgroup2fs ]]; then
    report 'Kubelet cgroup v1 compatibility for this lab only'
    printf '%s\n' 'apiVersion: kubelet.config.k8s.io/v1beta1' 'kind: KubeletConfiguration' 'failCgroupV1: false' >compat.conf
    sudo -n install -Dm600 compat.conf "$base/k3s/agent/etc/kubelet.conf.d/10-compat.conf"
fi
cat >oceanseek-k3s.service <<'UNIT'
[Unit]
Description=OceanSeek lab K3s
After=network-online.target
RequiresMountsFor=/data/1
[Service]
ExecStart=/usr/local/bin/k3s server --data-dir /data/1/oceanseek/k3s --default-local-storage-path /data/1/oceanseek/volumes --disable traefik --disable servicelb --prefer-bundled-bin --node-name oceanseek-lab --cluster-cidr 10.242.0.0/16 --service-cidr 10.243.0.0/16 --cluster-dns 10.243.0.10
Delegate=yes
KillMode=process
Restart=on-failure
[Install]
WantedBy=multi-user.target
UNIT
start_service k3s
for i in {1..150}; do
    if sudo -n /usr/local/bin/k3s kubectl get node oceanseek-lab | grep -q ' Ready '; then break; fi
    sleep 2
done
KCFG=$PWD/kubeconfig
sudo -n install -m600 -o "$(id -u)" /etc/rancher/k3s/k3s.yaml "$KCFG"
K=(kubectl --kubeconfig "$KCFG" --context default)
KN=("${K[@]}" -n oceanseek)
H=(helm --kubeconfig "$KCFG" --kube-context default -n oceanseek)
CRI=(sudo -n /usr/local/bin/k3s crictl --config "$base/k3s/agent/etc/crictl.yaml")
"${K[@]}" wait --for=condition=Ready node/oceanseek-lab --timeout=60s
# Ready nodes can precede the bundled K3s add-ons by several seconds.
for addon in local-path-provisioner coredns; do
    "${K[@]}" -n kube-system wait --for=create "deployment/$addon" --timeout=180s
    "${K[@]}" -n kube-system rollout status "deployment/$addon" --timeout=180s
done
"${K[@]}" wait --for=create storageclass/local-path --timeout=180s
"${K[@]}" version
helm version --short
import_images 15
report 'Installing Chart oceanseek-1.0.3'
CHART=./oceanseek-1.0.3.tgz
SC=local-path
helm show chart "$CHART" | grep -E '^(name|version|appVersion):'
V=(--set-string "storageClass=$SC" --set-string "minio.storageClass=$SC"
   --set sqlService.type=ClusterIP --set dashboard.service.type=ClusterIP
   --set dashboard.enabled=false)
helm template oceanseek "$CHART" -n oceanseek "${V[@]}" --show-only templates/sql-service.yaml
"${H[@]}" install oceanseek "$CHART" --create-namespace "${V[@]}" \
  --wait --wait-for-jobs --timeout 35m
"${H[@]}" list -o json | jq -e 'any(.[]; .name=="oceanseek" and .status=="deployed" and .chart=="oceanseek-1.0.3")'
"${KN[@]}" get obclusters,oblogserviceclusters -o json | jq -e '(.items|length)==2 and all(.items[];.status.status=="running")'
"${KN[@]}" get svc oceanseek-sql -o json | jq -e '.spec.type=="ClusterIP" and .spec.ports[0].port==2883'
"${KN[@]}" get jobs -o json | jq -e 'all(.items[]; (.status.succeeded//0)>=1 and (.status.failed//0)==0)'
"${KN[@]}" get pods -o json | jq -e '
    [.items[]|select(.status.phase!="Succeeded")] | length==7 and
    all(.[]; .status.phase=="Running" and any(.status.conditions[]; .type=="Ready" and .status=="True"))'
"${KN[@]}" get pvc -o json | jq -e '
    [.items[]|select(.metadata.name|startswith("storage-check-")|not)] | length==9 and
    all(.[];.status.phase=="Bound" and .metadata.deletionTimestamp==null)'
"${KN[@]}" get pods,jobs,pvc,obclusters,oblogserviceclusters,svc >resources.txt
report 'Helm deployed, 7 Ready pods, 9 Bound data PVCs, SQL svc/oceanseek-sql:2883'
SQL_PORT=12883
db_password() {
  "${KN[@]}" get secret oceanseek-db-root -o json | jq -er '.data.password' | base64 -d
}
"${KN[@]}" port-forward --address 127.0.0.1 svc/oceanseek-sql 12883:2883 >forward.log 2>&1 &
PF_PID=$!
trap 'kill "$PF_PID" 2>/dev/null || true' EXIT
for i in {1..60}; do
  kill -0 "$PF_PID"
  if grep -q '^Forwarding from 127.0.0.1:12883 ' forward.log; then break; fi
  sleep 1
done
grep '^Forwarding from 127.0.0.1:12883 ' forward.log
kill -0 "$PF_PID"
