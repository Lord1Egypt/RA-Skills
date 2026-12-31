#!/usr/bin/env bash
# Day-2 actions for the dedicated, single-lab.py installation only.
set -Eeuo pipefail
set +x
umask 077
export PATH=/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin
unset KUBECONFIG HELM_NAMESPACE DOCKER_CONTEXT DOCKER_HOST MYSQL_PWD
mode=${1:?compose or helm}
action=${2:?status, check, stop, start, detach, backup, restore, restart-ls, cycle-zone, uninstall or destroy}
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$HOME/oceanseek-lab"
fail() { echo "$*" >&2; exit 1; }
[[ $mode == compose || $mode == helm ]] || fail 'Unknown mode'
[[ -O . && ! -L "$HOME/oceanseek-lab" && -f images.verified ]] || fail 'Not an owned single-lab directory'
grep -Fxq "PASS unattended $mode" install.log || fail 'Missing successful install record'
exec 9>.operations.lock
flock -n 9 || fail 'Another operation is running'
target="$mode@$(hostname)"
if [[ $action != status && $action != check ]]; then
    [[ ${3:-} == --confirm && ${4:-} == "$target" ]] || fail "Expected --confirm $target"
fi
tmp=$(mktemp -d)
pf=''
cleanup() {
    if [[ -n $pf ]]; then kill "$pf" 2>/dev/null || :; wait "$pf" || :; fi
    rm -rf -- "$tmp"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
trap 'echo "Failed at line $LINENO. Check current resources before resuming." >&2' ERR
[[ ! -e .destroyed || $action == status ]] || fail 'Original instance destroyed'
if [[ $mode == compose ]]; then
    D=(sudo -n /usr/local/bin/docker --host unix:///var/run/docker.sock)
    project=oceanseek
    if [[ -s .compose-replacement ]]; then
        project=oceanseek-restored
        [[ $action == check || $action == status ]] || fail 'Replacement supports status/check only'
    elif [[ -f .removed ]]; then
        [[ $action == recover-probe || $action == status || $action == destroy ]] || fail 'Original storage retained. Recover separately.'
    fi
    python3 "$here/single_lab/memory.py" --verify
    grep -Fxq "$(sha256sum compose.memory.yaml)" SHA256SUMS || fail 'Memory budget changed'
    compose_files=(--env-file .env -f compose.yaml -f compose.memory.yaml)
    DC=("${D[@]}" compose -p "$project" "${compose_files[@]}")
    [[ $("${D[@]}" info --format '{{.DockerRootDir}}') == /data/1/oceanseek/docker ]]
    pkg=compose.yaml
    port=32881
else
    # Resolve the original deployment from its own manifest. An updated Skill
    # must never select a new chart for maintenance of an older deployment.
    pkg=$(awk '$1=="helm" && $2 ~ /^oceanseek-[0-9]+[.][0-9]+[.][0-9]+[.]tgz$/ {print $2}' files.lock)
    case "$pkg" in
        oceanseek-1.0.3.tgz) ;;
        oceanseek-1.0.0.tgz) ;;
        *) fail 'Missing, ambiguous or unsupported original Chart' ;;
    esac
    K=(kubectl --kubeconfig "$PWD/kubeconfig" --context default)
    namespace=oceanseek
    if [[ -s .replacement-uid ]];then
        namespace=oceanseek-restored
        [[ $("${K[@]}" get ns "$namespace" -o jsonpath='{.metadata.uid}') == "$(cat .replacement-uid)" ]]
        [[ $action == check || $action == status || $action == plan-retained || $action == purge-retained ]] || fail 'Replacement supports status/check only'
    fi
    KN=("${K[@]}" -n "$namespace")
    H=(helm --kubeconfig "$PWD/kubeconfig" --kube-context default -n "$namespace")
    [[ $("${K[@]}" config view --minify -o jsonpath='{.clusters[0].cluster.server}') == https://127.0.0.1:6443 ]]
    [[ $("${K[@]}" get nodes -o name) == node/oceanseek-lab ]]
fi
pin=$(awk -v name="$pkg" -v m="$mode" '$1==m && $2==name {print $3}' "$here/single_lab/files.lock")
if [[ $mode == helm && $pkg == oceanseek-1.0.0.tgz ]]; then
    # Previously shipped 1.0.0. Never use this pin for new installations.
    pin=4ba295011ee636d1d3bac3805ba57dfb1b6d3d937071d920634d06e02ef90c29
fi
[[ ${#pin} == 64 && $(sha256sum "$pkg" | cut -d' ' -f1) == "$pin" ]] || fail 'Unexpected package'
echo "Target $target"
status() {
    if [[ $mode == compose ]]; then
        "${DC[@]}" ps -a --format json | jq -s 'flatten|map({Service,State,Health,ExitCode})'
        "${D[@]}" volume ls --filter label=com.docker.compose.project="$project" --format '{{.Name}}'
    else
        "${H[@]}" list
        "${KN[@]}" get pods,pvc,obclusters,oblogserviceclusters
    fi
}
ready() {
    if [[ $mode == compose ]]; then
        "${DC[@]}" ps -a --format json | jq -se 'flatten | length==14 and all(.[];
          if (.Service|test("-(init|bootstrap)$")) then .State=="exited" and .ExitCode==0
          elif .Service=="cluster-network" then .State=="running"
          else .State=="running" and .Health=="healthy" end)' >/dev/null
    else
        "${H[@]}" list -o json | jq -e 'any(.[];.name=="oceanseek" and .status=="deployed")' >/dev/null || return 1
        "${KN[@]}" get obclusters,oblogserviceclusters -o json | jq -e '
          (.items|length)==2 and all(.items[];.status.status=="running")' >/dev/null || return 1
        "${KN[@]}" get pods -o json | jq -e '[.items[]|select(.status.phase!="Succeeded")] |
          length>=7 and all(.[];.metadata.deletionTimestamp==null and
          any(.status.conditions[]?;.type=="Ready" and .status=="True"))' >/dev/null
    fi
}
await_ready() {
    for i in {1..150};do if ready; then return 0;fi; sleep 5;done
    status; fail 'Readiness timeout'
}
password() {
    if [[ $mode == compose ]]; then
        "${DC[@]}" exec -T observer cat /run/secrets/ob_root_password
    else
        "${KN[@]}" get secret oceanseek-db-root -o json | jq -er '.data.password' | base64 -d
    fi
}
connect() {
    if [[ -n $pf ]] && ! kill -0 "$pf" 2>/dev/null; then wait "$pf" || :; pf=''; fi
    if [[ $mode == helm && -z $pf ]]; then
        "${KN[@]}" port-forward --address 127.0.0.1 svc/oceanseek-sql :2883 >"$tmp/forward" 2>&1 &
        pf=$!
        for i in {1..45};do
            kill -0 "$pf"
            port=$(sed -n 's/^Forwarding from 127.0.0.1:\([0-9]*\) .*/\1/p' "$tmp/forward" |head -1)
            [[ -n $port ]] && break
            sleep 1
        done
        [[ $port =~ ^[0-9]+$ ]] || fail 'SQL forwarding failed'
    fi
    password | python3 -c 'import sys,json
p=sys.stdin.read().rstrip("\r\n")
if not p or "\n" in p: sys.exit(1)
print("[client]\npassword="+json.dumps(p,ensure_ascii=False))' >"$tmp/root.cnf"
    opts=(--defaults-file="$tmp/root.cnf" --protocol=TCP -h127.0.0.1 -P "$port" -u root@sys)
    SQL=(mysql "${opts[@]}" --connect-timeout=12 -BN)
}
probe=$(sed -n 's/^Test database: //p' sql-result.txt)
[[ $probe =~ ^qa_[0-9]+_[0-9]+$ ]] || fail 'Missing original SQL probe'
readback() {
    local result
    result=$("${SQL[@]}" "$1" -e 'SELECT id,note FROM txn_probe ORDER BY id') || return 1
    [[ $result == $'1\tcommitted' ]]
}
ls_health() {
    local expected=$1 pod
    local check=(/home/admin/oblogservice/bin/ls_ctrl -H 127.0.0.1:50052 check cluster)
    if [[ $mode == compose ]];then
        "${DC[@]}" exec -T logservice-1 "${check[@]}" >"$tmp/ls" 2>&1 || return 1
    else
        pod=$("${KN[@]}" get oblogservicenodes -o json | jq -er '
            [.items[]|select(.status.status=="running")|.status.podName]|sort|first') || return 1
        "${KN[@]}" exec "$pod" -- sh -ec 'exec "$@" 2>&1' _ "${check[@]}" >"$tmp/ls" || return 1
    fi
    grep -Fq 'health check for cluster succ' "$tmp/ls" || return 1
    [[ $(grep -F '[AZ] ' "$tmp/ls" |grep -Fc 'status: "Active"') == 3 &&
       $(grep -F '[LN] ' "$tmp/ls" |grep -Fc 'status: "Active"') == "$expected" ]]
}
health() {
    local members=${1:-3}
    ready || fail 'Resources not ready'
    for i in {1..12};do
        if ls_health "$members"; then break; fi
        (( i < 12 )) || fail 'LogService active member check failed'
        sleep 5
    done
    echo "LogService Active $members"
    local deadline=$((SECONDS+300)) consecutive=0
    while :; do
        connect
        if readback "$probe" 2>"$tmp/connect.err" &&
            "${SQL[@]}" -e 'SELECT VERSION(); SELECT ZONE,STATUS FROM oceanbase.DBA_OB_SERVERS;' 2>>"$tmp/connect.err";then
            consecutive=$((consecutive+1))
            if [[ $action != start || $mode != helm || $consecutive -ge 3 ]];then break;fi
            (( SECONDS < deadline )) || fail 'SQL readiness did not stabilize'
            sleep 5
            continue
        fi
        consecutive=0
        grep -Eq '^ERROR (2002|2003|2006|2013) ' "$tmp/connect.err" ||
            fail 'Original transaction mismatch or non-retryable SQL error'
        (( SECONDS < deadline )) || fail 'SQL endpoint not ready after 300 seconds'
        echo 'SQL connection not ready, retrying read-only check'
        if [[ -n $pf ]]; then kill "$pf" 2>/dev/null || :; wait "$pf" || :; pf=''; fi
        sleep 5
    done
    echo "Original transaction verified $probe"
}

# Only for internally defined SELECT statements. DDL and writes are never retried.
select_scalar() {
    local result i
    [[ $1 == SELECT* && $1 != *';'* ]] || return 2
    for i in {1..6};do
        if result=$("${SQL[@]}" -e "$1" 2>"$tmp/query.err");then
            printf '%s\n' "$result"
            return 0
        fi
        grep -Eq '^ERROR (2002|2003|2006|2013) ' "$tmp/query.err" || break
        sleep 5
    done
    cat "$tmp/query.err" >&2
    return 1
}
require_retired() {
    local marker=.retired
    [[ -f $marker ]] || marker=.removed
    [[ -f $marker && ! -L $marker && $(cat "$marker") == "$target/$probe" ]] || fail 'Missing matching retirement record'
}
case "$action" in
    status) status ;;
    check) health ;;
    start)
        if [[ $mode == compose ]];then
            "${DC[@]}" up -d --pull never
        else
            python3 "$here/helm-maintenance.py" resume "$target"
        fi
        await_ready; health ;;
    stop|detach)
        health
        if [[ $mode == compose ]];then
            if [[ $action == stop ]];then
                "${DC[@]}" stop -t 120
                [[ -z $("${DC[@]}" ps -q) ]]
            else
                source "$here/lab-uninstall.sh"
                decommission_compose
            fi
        else
            [[ $action == stop ]] || fail 'Use stop to retain Helm data'
            python3 "$here/helm-maintenance.py" pause "$target"
        fi ;;
    uninstall)
        [[ ${5:-} == --discard-lab-data && ${6:-} == "$probe" ]] || fail 'Requires --discard-lab-data and original probe name'
        health
        readback "copy_$probe" || fail 'Rehearse recovery first'
        source "$here/lab-uninstall.sh"
        if [[ $mode == compose ]];then
            decommission_compose
            printf '%s\n' "$target/$probe" >.removed
        else
            check_helm_release
            remove_helm_release
        fi ;;
    finish-uninstall)
        [[ $mode == helm && ! -e .removed && ! -e .removal-history ]]
        [[ ${5:-} == --discard-lab-data && ${6:-} == "$probe" ]] || fail 'Missing original probe'
        source "$here/lab-uninstall.sh"
        verify_helm_removal ;;
    plan-retained|purge-retained)
        [[ $mode == helm ]] || fail 'Helm only'
        if [[ -s .replacement-uid ]];then
            health
        else
            require_retired
        fi
        python3 "$here/helm-retained.py" "$action" "${5:-}"
        if [[ -s .replacement-uid ]];then
            health
        elif [[ $action == purge-retained && -f .retired ]]; then
            mv .retired .removed
        fi ;;
    destroy)
        [[ ${5:-} == --delete-object-storage && ${6:-} == "$probe" && $# == 6 ]] ||
            fail 'destroy requires --delete-object-storage and the original probe'
        if [[ $mode == compose ]];then
            [[ ! -L .removed && ! -e .retired && ! -e .removal-history && ! -e .compose-replacement ]] || fail 'Unexpected retirement or replacement'
        fi
        if [[ -s .retired || -s .removed ]];then
            require_retired
            state=retired
        else
            health
            readback "copy_$probe" || fail 'Rehearse recovery first'
            source "$here/lab-uninstall.sh"
            if [[ $mode == helm ]];then check_helm_release;fi
            state=live
        fi
        if [[ $mode == compose ]];then
            python3 "$here/compose_destroy.py" "$state" "$target/$probe" "$5"
        else
            python3 "$here/helm-retained.py" destroy "$state" "$5"
        fi
        printf '%s\n' "$target/$probe" >.destroyed ;;
    recover-probe)
        source "$here/lab-uninstall.sh"
        rebuild_probe "${5:?Backup}" "${6:?Digest}" ;;
    restart-ls)
        [[ $mode == compose && ${5:-} =~ ^logservice-[123]$ ]] || fail 'Expected one Compose LS member'
        health
        "${DC[@]}" restart -t 120 "$5"
        await_ready; health ;;
    cycle-ls)
        health
        if [[ $mode == compose ]];then
            source "$here/lab-change.sh"
            compose_log_cycle
        else
            python3 "$here/helm-maintenance.py" ls-grow "$target"
            await_ready; health 4
            python3 "$here/helm-maintenance.py" ls-shrink "$target"
        fi
        await_ready; health ;;
    grow-capacity)
        health
        source "$here/lab-change.sh"
        grow_capacity
        health ;;
    cycle-observer)
        [[ $mode == compose ]] || fail "Compose only"
        health
        source "$here/lab-change.sh"
        observer_cycle
        await_ready; health ;;
    cycle-zone|finish-zone)
        [[ $mode == helm ]] || fail 'Helm only'
        health
        if [[ $action == cycle-zone ]];then
            python3 "$here/helm-maintenance.py" add "$target"
            await_ready; health
        fi
        zone=$(python3 -c 'import json;print(json.load(open(".test-zone"))[1])')
        [[ $zone =~ ^test[0-9a-f]{8}$ ]]
        [[ $("${SQL[@]}" -e "SELECT COUNT(*) FROM oceanbase.DBA_OB_SERVERS WHERE zone='$zone' AND status='ACTIVE'") == 1 ]]
        # Only the system pool placed by the Operator may occupy this new Zone.
        [[ $("${SQL[@]}" -e "SELECT COUNT(*) FROM oceanbase.DBA_OB_UNITS WHERE zone='$zone'
             AND (TENANT_ID IS NULL OR TENANT_ID<>1 OR RESOURCE_POOL_ID<>1 OR STATUS<>'ACTIVE')") == 0 ]] ||
             fail 'Unexpected unit in test zone, not removing'
        [[ $("${SQL[@]}" -e "SELECT COUNT(*) FROM oceanbase.DBA_OB_RESOURCE_POOLS
             WHERE RESOURCE_POOL_ID<>1 AND INSTR(ZONE_LIST,'$zone')>0") == 0 ]]
        [[ $("${SQL[@]}" -e "SELECT COUNT(*) FROM oceanbase.DBA_OB_TENANTS
             WHERE TENANT_ID<>1 AND INSTR(LOCALITY,'$zone')>0") == 0 ]]
        python3 "$here/helm-maintenance.py" remove "$target"
        await_ready; health
        [[ $("${SQL[@]}" -e "SELECT COUNT(*) FROM oceanbase.DBA_OB_SERVERS WHERE zone='$zone'") == 0 ]] ;;
    monitor-rollback)
        [[ $mode == compose ]] || fail "Compose only"
        health
        source "$here/lab-change.sh"
        monitor_rollback ;;
    capacity-cycle|revision-cycle|rejection-cycle)
        health
        source "$here/lab-change.sh"
        if [[ $mode/$action == compose/capacity-cycle ]]; then capacity_cycle
        elif [[ $mode/$action == helm/revision-cycle ]]; then revision_cycle
        elif [[ $mode/$action == helm/rejection-cycle ]]; then rejection_cycle
        else fail "Wrong deployment type"; fi
        health ;;
    sql-drill)
        health
        python3 -u "$here/lab-drill.py" "$port" "$tmp/root.cnf" "$probe"
        health ;;
    physical-drill)
        health
        python3 -u "$here/tenant-drill.py" "$port" "$tmp/root.cnf" "${5:?Private store JSON required}" ;;
    backup|restore)
        health
        db=${5:-}
        [[ $db =~ ^[a-zA-Z][a-zA-Z0-9_]{0,62}$ ]] || fail 'Expected one database name'
        [[ ${db,,} != @(mysql|oceanbase|information_schema|sys|performance_schema) ]] || fail 'Reserved database'
        file=${6:?Absolute SQL file required}
        [[ $file == /* ]] || fail 'Absolute path required'
        if [[ $action == backup ]];then
            [[ ! -e $file && ! -L $file ]] || fail 'Refusing to overwrite an existing backup'
            mysqldump "${opts[@]}" --single-transaction --quick --skip-lock-tables --no-tablespaces \
              --skip-add-drop-table --hex-blob "$db" >"$tmp/dump"
            [[ -s $tmp/dump ]]
            (set -C; cat "$tmp/dump" >"$file")
            sha256sum "$file"
        else
            [[ -f $file && ! -L $file && -s $file && ${7:-} =~ ^[0-9a-f]{64}$ ]] || fail 'Trusted dump and digest required'
            [[ $(sha256sum "$file"|cut -d' ' -f1) == "$7" ]] || fail 'Backup mismatch'
            "${SQL[@]}" -e "CREATE DATABASE \`$db\`"
            "${SQL[@]}" --binary-mode "$db" <"$file"
            "${SQL[@]}" "$db" -e 'SHOW TABLES'
            readback "$probe"
            if [[ $db == copy_"$probe" ]]; then readback "$db"; echo 'PASS restored original transaction'; fi
        fi ;;
    *) fail "Unsupported action: $action" ;;
esac
echo "PASS $mode $action"
