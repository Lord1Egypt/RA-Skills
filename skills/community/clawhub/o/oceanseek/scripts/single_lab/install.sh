#!/usr/bin/env bash
# Only invoked in the newly created, private lab directory.
set -Eeuo pipefail
set +x
umask 077
exec </dev/null
mode=$1
export PATH=/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
base=/data/1/oceanseek
trap 'echo "FAILED at ${BASH_SOURCE[0]}:$LINENO. See ~/oceanseek-lab/install.log" >&2' ERR
exec 3>&1
exec >>install.log 2>&1
report() { echo "$*"; echo "$*" >&3; }
start_service() {
    local unit="oceanseek-$1.service"
    sudo -n install -m644 "$unit" /etc/systemd/system/
    sudo -n systemctl daemon-reload
    sudo -n systemctl enable --now "$unit"
}
import_images() {
    local archive ref expected actual n=0
    while read -r archive ref expected; do
        report "Import $ref"
        if [[ $mode == compose ]]; then
            "${DOCKER[@]}" load -i "$archive"
            actual=$("${DOCKER[@]}" image inspect --format '{{.Id}}' "$ref")
        else
            sudo -n /usr/local/bin/k3s ctr -n k8s.io images import --platform linux/amd64 "$archive"
            actual=$("${CRI[@]}" inspecti "$ref" | jq -er '.status.id')
        fi
        [[ "$actual" == "$expected" ]]
        printf '%s %s\n' "$ref" "$actual" >>images.verified
        n=$((n+1))
    done <images.list
    [[ $n == "$1" ]]
    report "$n images verified"
}
report "Starting $mode on $(hostname)"
source "./$mode.sh"
source ./sql.sh >sql-result.txt
grep -Fxq 'SQL PASS' sql-result.txt
cat sql-result.txt >&3
if [[ -n ${PF_PID:-} ]]; then
    kill "$PF_PID"
    wait "$PF_PID" || true
    trap - EXIT
fi
# Print commands only. The private terminal runs them later.
if [[ $mode == compose ]]; then
    printf -v prefix '%q ' "${DC[@]}"
    command_hint='cd "$HOME/oceanseek-lab" && '"${prefix}exec -T observer cat /run/secrets/ob_root_password && echo"
else
    printf -v prefix '%q ' "${KN[@]}"
    # JSONPath errors can include the Secret. Only display a complete, non-empty value.
    command_hint='(set +x; set -o pipefail; pw=$('"${prefix}"'get secret oceanseek-db-root --allow-missing-template-keys=false -o "jsonpath={.data.password}" 2>/dev/null | base64 -d) && test -n "$pw" && printf "%s\n" "$pw" || { echo "Cannot read database password" >&2; exit 1; })'
    printf 'Keep this running in another terminal on the target host:\n%sport-forward --address 127.0.0.1 svc/oceanseek-sql %s:2883\n' "$prefix" "$SQL_PORT" >&3
fi
printf 'SQL login on the target host:\nmysql -h127.0.0.1 -P%s -uroot@sys -p\n' "$SQL_PORT" >&3
printf 'Database initial password (run privately on the target host): %s\n' "$command_hint" >&3
report "PASS unattended $mode"
