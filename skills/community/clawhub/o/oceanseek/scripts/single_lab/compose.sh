tar -xzf docker.tgz
for binary in docker/*; do
    [[ ! -e "/usr/local/bin/${binary##*/}" ]]
done
rpm2cpio compose.rpm | cpio -id --quiet './usr/libexec/docker/cli-plugins/docker-compose'
sudo -n install -Dm755 usr/libexec/docker/cli-plugins/docker-compose /usr/local/lib/docker/cli-plugins/docker-compose
sudo -n install -m755 docker/* /usr/local/bin/
cat >oceanseek-docker.service <<'UNIT'
[Unit]
Description=OceanSeek lab Docker
After=network-online.target
RequiresMountsFor=/data/1
[Service]
Environment=PATH=/usr/local/bin:/usr/sbin:/usr/bin
ExecStart=/usr/local/bin/dockerd --data-root=/data/1/oceanseek/docker
Delegate=yes
Restart=on-failure
[Install]
WantedBy=multi-user.target
UNIT
start_service docker
DOCKER=(sudo -n /usr/local/bin/docker --host unix:///var/run/docker.sock)
for i in {1..60}; do
    if "${DOCKER[@]}" info >/dev/null; then break; fi
    sleep 2
done
"${DOCKER[@]}" version
"${DOCKER[@]}" compose version
import_images 8
report "Starting Compose project oceanseek"
printf '%s\n' OBSERVER_SQL_BIND_ADDRESS=127.0.0.1 OBSHELL_BIND_ADDRESS=127.0.0.1 > .env
# Match the tested 6 GiB layout and stay within two-CPU Docker hosts.
budget=$(python3 -c 'from pathlib import Path; from memory import OVERLAY, verify; print(verify(Path(OVERLAY)))')
if [[ $(nproc) == 2 || $budget == 6 ]]; then echo OBSERVER_CPUS=2 >>.env; fi
DC=("${DOCKER[@]}" compose -p oceanseek --env-file .env -f compose.yaml -f compose.memory.yaml)
"${DC[@]}" config --format json | python3 memory.py --check-model
"${DC[@]}" config --images
"${DC[@]}" config --format json | jq -e '
  [.services[].ports[]?] | length == 2 and
  all(.[]; .host_ip == "127.0.0.1" and .protocol == "tcp") and
  (map([.target, (.published | tonumber)]) | sort) == [[2881,32881],[2886,32886]]
' >/dev/null
existing=$("${DOCKER[@]}" ps -aq --filter label=com.docker.compose.project=oceanseek)
test -z "$existing"
for kind in network volume; do
  names=$("${DC[@]}" config --format json | jq -er --arg k "${kind}s" '.[$k][] | .name')
  current=$("${DOCKER[@]}" "$kind" ls --format '{{.Name}}')
  while read -r name; do
    if grep -Fxq "$name" <<<"$current"; then echo "Already exists: $name"; exit 1; fi
  done <<<"$names"
done
"${DC[@]}" up -d --pull never
"${DC[@]}" ps -a
compose_ready() {
  "${DC[@]}" ps -a --format json | jq -se '
    flatten | length == 14 and all(.[];
      if (.Service | test("-(init|bootstrap)$")) then
        .State == "exited" and .ExitCode == 0
      elif .Service == "cluster-network" then .State == "running"
      else .State == "running" and .Health == "healthy" end)
  ' >/dev/null
}
for i in {1..60}; do
  if compose_ready; then break; fi
  sleep 5
done
"${DC[@]}" ps -a
"${DC[@]}" logs --tail=40 observer-bootstrap
"${DC[@]}" port cluster-network 2881
"${DC[@]}" port cluster-network 2886
compose_ready || { echo "Compose not ready"; exit 1; }
[[ $("${DC[@]}" port cluster-network 2881) == 127.0.0.1:32881 ]]
[[ $("${DC[@]}" port cluster-network 2886) == 127.0.0.1:32886 ]]
"${DC[@]}" ps -a --format json | jq -s 'flatten|map({Service,State,Health,ExitCode})' >services.json
mapfile -t containers < <("${DC[@]}" ps -aq)
"${DOCKER[@]}" inspect -f '{{index .Config.Labels "com.docker.compose.service"}} {{.HostConfig.Memory}}' \
    "${containers[@]}" | python3 memory.py --check-limits
report 'Compose ready, SQL 127.0.0.1:32881'
SQL_PORT=32881
db_password() {
  "${DC[@]}" exec -T observer cat /run/secrets/ob_root_password
}
