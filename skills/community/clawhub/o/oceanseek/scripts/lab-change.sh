# Sourced by lab-ops.sh with the validated release and original probe.
capacity_cycle() {
    local member id before after
    for member in observer logservice-1 logservice-2 logservice-3; do
        id=$("${DC[@]}" ps -q "$member")
        before=$("${D[@]}" inspect -f '{{.HostConfig.NanoCpus}}' "$id")
        [[ $before =~ ^[23]000000000$ ]] || fail "Unexpected CPU quota for $member"
        after=$((before + 1000000000))
        echo "Temporary quota $member $before -> $after"
        "${D[@]}" update --cpus "$((after / 1000000000))" "$id" >/dev/null
        local ok=true
        [[ $("${D[@]}" inspect -f '{{.HostConfig.NanoCpus}}' "$id") == "$after" ]] || ok=false
        readback "$probe" || ok=false
        "${D[@]}" update --cpus "$((before / 1000000000))" "$id" >/dev/null
        [[ $ok == true && $("${D[@]}" inspect -f '{{.HostConfig.NanoCpus}}' "$id") == "$before" ]]
        echo "PASS original quota $member"
    done
}

helm_revision() {
    "${H[@]}" list -o json | jq -er --arg chart "${pkg%.tgz}" '.[] | select(.name=="oceanseek" and .chart==$chart and .status=="deployed")|.revision'
}
identities() {
    "${KN[@]}" get obclusters,oblogserviceclusters,pvc -o json | jq -r '
      .items[]|select(.metadata.name|startswith("storage-check-")|not)|
      [.kind,.metadata.name,.metadata.uid]|@tsv' | sort
}
revision_cycle() {
    local rev
    rev=$(helm_revision)
    [[ $rev =~ ^[0-9]+$ ]]
    "${H[@]}" get values oceanseek --revision "$rev" -o json >"$tmp/values"
    identities >"$tmp/old"
    echo "Original Helm revision $rev"
    "${H[@]}" upgrade oceanseek "$pkg" -f "$tmp/values" --wait --wait-for-jobs --timeout 35m >"$tmp/upgrade"
    [[ $(helm_revision) -gt $rev ]]
    await_ready
    health
    identities >"$tmp/current"
    cmp "$tmp/old" "$tmp/current"
    "${H[@]}" rollback oceanseek "$rev" --wait --wait-for-jobs --timeout 35m
    await_ready
    health
    identities >"$tmp/current"
    cmp "$tmp/old" "$tmp/current"
    echo "PASS configuration rollback, final revision $(helm_revision), retained database and volume UIDs"
}

# Add one independent LN in an existing AZ and unregister that exact address.
compose_log_cycle() {
    local extra=.log-member.yaml addr=127.0.0.1:50057 service=logservice-drill
    local cli=("${DC[@]}" exec -T logservice-1 /home/admin/oblogservice/bin/ls_ctrl -H 127.0.0.1:50052)
    local overlay=("${DC[@]}" -f "$extra")
    [[ ! -e $extra && ! -L $extra ]] || fail 'Existing LS drill, inspect before resuming'
    [[ -z $("${D[@]}" volume ls -q --filter name=oceanseek_drill) ]]
    [[ -z $("${D[@]}" ps -aq --filter label=com.docker.compose.service="$service") ]]
    "${cli[@]}" show ln >"$tmp/members"
    tail -1 "$tmp/members" | jq -e '
        (.data.ln_list|length)==3 and all(.data.ln_list[];.status=="Active")
        and any(.data.ln_list[];.az=="zone1-1")' >/dev/null
    (set -C; cat >"$extra" <<'YAML'
services:
  logservice-drill:
    image: quay.io/oceanbase/logservice:1.3.4-32026121814
    entrypoint: ["bash", "/opt/oceanseek/logservice-entrypoint.sh"]
    cpus: 2
    mem_limit: 4g
    network_mode: service:cluster-network
    configs:
      - source: logservice-entrypoint
        target: /opt/oceanseek/logservice-entrypoint.sh
    healthcheck:
      test: ["CMD", "bash", "-c", "exec 3<>/dev/tcp/127.0.0.1/50058"]
      interval: 5s
      retries: 60
    environment:
      TZ: Asia/Shanghai
      CLUSTER_ID: "10002"
      LOG_DISK_SIZE: 9G
      MEMORY_LIMIT: 3686M
      RPC_PORT: "50057"
      HTTP_PORT: "50058"
    volumes:
      - drill-store:/home/admin/oblogservice/store
      - drill-log:/home/admin/oblogservice/log
volumes:
  drill-store:
  drill-log:
YAML
    )
    "${overlay[@]}" config --format json | jq -e '
      .services["logservice-drill"] |
      .environment.RPC_PORT=="50057" and .environment.HTTP_PORT=="50058" and
      ([.volumes[].source]|sort)==["drill-log","drill-store"]' >/dev/null
    "${overlay[@]}" up --no-deps --pull never -d --wait "$service"
    "${cli[@]}" add ln "$addr" zone1-1
    for i in {1..120}; do if ls_health 4;then break;fi;sleep 5;done
    ls_health 4
    readback "$probe"
    echo 'PASS 4 Active log nodes and original transaction'
    "${cli[@]}" show ln | tail -1 | jq -e --arg addr "$addr" '
        any(.data.ln_list[];.addr==$addr and .az=="zone1-1" and .status=="Active")' >/dev/null
    "${cli[@]}" delete ln "$addr"
    for i in {1..120};do if ls_health 3; then break;fi;sleep 5;done
    ls_health 3
    "${cli[@]}" show ln | tail -1 | jq -e --arg addr "$addr" '
        all(.data.ln_list[];.addr!=$addr or .status=="Offline" or .status=="Deleted")' >/dev/null
    "${overlay[@]}" stop -t 120 "$service"
    "${overlay[@]}" rm -f "$service"
    "${D[@]}" volume rm oceanseek_drill-store oceanseek_drill-log
    mv "$extra" "$extra.completed"
    echo 'PASS 3 Active log nodes'
}

observer_cycle() {
    local overlay=("${DC[@]}" -f "$here/single_lab/observer-extra.yaml")
    local sql="SELECT CONCAT(SVR_IP, ':', SVR_PORT, '/', STATUS) FROM oceanbase.DBA_OB_SERVERS ORDER BY SVR_PORT"
    local original=127.0.0.1:2882/ACTIVE
    local expected=$'127.0.0.1:2882/ACTIVE\n127.0.0.1:3882/ACTIVE'
    [[ $("${SQL[@]}" -e "$sql") == "$original" ]]
    [[ -z $("${D[@]}" volume ls -q --filter name=oceanseek_extra) ]]
    [[ -z $("${D[@]}" ps -aq --filter label=com.docker.compose.service=observer-drill) ]]
    "${DC[@]}" config --format json | jq -e '
      .services.observer.environment |
      if type == "array" then map(capture("^(?<key>[^=]+)=(?<value>.*)$")) | from_entries else . end |
      .CLUSTER_NAME=="oceanseek-compose" and .CLUSTER_ID=="10001" and .ZONE_NAME=="zone1"' >/dev/null
    "${overlay[@]}" up --no-deps --pull never -d --wait observer-drill
    "${SQL[@]}" -e "ALTER SYSTEM ADD SERVER '127.0.0.1:3882' ZONE 'zone1'"
    for i in {1..120}; do [[ $("${SQL[@]}" -e "$sql") == "$expected" ]] && break; sleep 5;done
    [[ $("${SQL[@]}" -e "$sql") == "$expected" ]]
    readback "$probe"
    echo 'PASS two ACTIVE Observers and original transaction'
    [[ $("${SQL[@]}" -e "SELECT COUNT(*) FROM oceanbase.DBA_OB_UNITS WHERE SVR_PORT=3882 OR MIGRATE_FROM_SVR_PORT=3882") == 0 ]] ||
        fail 'New server has units or migration, leave it running'
    "${SQL[@]}" -e "ALTER SYSTEM DELETE SERVER '127.0.0.1:3882' ZONE 'zone1'"
    for i in {1..120}; do [[ $("${SQL[@]}" -e "$sql") == "$original" ]] && break;sleep 5;done
    [[ $("${SQL[@]}" -e "$sql") == "$original" ]]
    "${overlay[@]}" stop -t 120 observer-drill
    "${overlay[@]}" rm -f observer-drill
    "${D[@]}" volume rm oceanseek_extra-data oceanseek_extra-log
}

grow_capacity() {
    local before after old
    local size='SELECT DATA_DISK_CAPACITY FROM oceanbase.GV$OB_SERVERS'
    local parameter="SELECT VALUE FROM oceanbase.GV\$OB_PARAMETERS WHERE NAME='datafile_maxsize'"
    old=$(select_scalar "$parameter")
    [[ $old == 38G ]] || fail "Expected one Observer with baseline 38G"
    before=$(select_scalar "$size")
    [[ $before =~ ^[0-9]+$ ]]
    [[ $(df -B1 --output=avail /data/1 |tail -1) -gt 42949672960 ]] || fail 'Insufficient host space'
    if [[ $mode == helm ]];then
        "${KN[@]}" get pvc -o json | jq -e 'any(.items[];
          (.metadata.name|contains("zone1")) and .status.capacity.storage=="40Gi" and .status.phase=="Bound")' >/dev/null
        local rev
        rev=$(helm_revision)
        [[ $rev =~ ^[0-9]+$ ]]
        identities >"$tmp/old"
        "${KN[@]}" get obcluster oceanseek-ob -o json | jq -e '
          .spec.parameters | select([.[] | select(.name=="datafile_maxsize") | .value]==["38G"]) |
          map(if .name=="datafile_maxsize" then .value="39G" else . end)' >"$tmp/parameters"
        "${H[@]}" get values oceanseek --revision "$rev" -o json |
            jq -e --slurpfile params "$tmp/parameters" '.observer.parameters=$params[0]' >"$tmp/values"
        "${H[@]}" upgrade oceanseek "$pkg" -f "$tmp/values" --wait --wait-for-jobs --timeout 35m >"$tmp/upgrade"
        await_ready
        identities >"$tmp/current"
        cmp "$tmp/old" "$tmp/current"
        "${KN[@]}" get obcluster oceanseek-ob -o json | jq -e '
          [.spec.parameters[]|select(.name=="datafile_maxsize")|.value]==["39G"]' >/dev/null
        echo "Desired capacity 39G at revision $(helm_revision)"
    else
        "${SQL[@]}" -e "ALTER SYSTEM SET datafile_maxsize='39G'"
    fi
    for i in {1..60};do
        after=$(select_scalar "$size")
        if [[ $after =~ ^[0-9]+$ && $after -gt $before ]];then break;fi
        sleep 5
    done
    if [[ $mode == helm ]];then
        sleep 30
        after=$(select_scalar "$size")
    fi
    [[ $(select_scalar "$parameter") == 39G && $after -gt $before ]]
    echo "Database capacity bytes $before -> $after. No volume resize performed."
}

# Failure injection for the pinned Chart's immutable startup parameter.
rejection_cycle() {
    local rev state
    rev=$(helm_revision)
    [[ $rev =~ ^[0-9]+$ ]]
    "${H[@]}" get values oceanseek --revision "$rev" -o json >"$tmp/values"
    identities >"$tmp/old"
    if "${H[@]}" upgrade oceanseek "$pkg" -f "$tmp/values" \
        --set-string 'logService.parameters[0].name=log_level' \
        --set-string 'logService.parameters[0].value=WARN' \
        --wait --wait-for-jobs --timeout 35m >"$tmp/rejected" 2>&1; then
        fail 'Unexpectedly accepted change. Inspect the installed revision.'
    fi
    grep -Eqi 'startup parameters cannot be changed|parameters.*immutable' "$tmp/rejected" ||
        fail 'Unexpected upgrade error. Inspect release and task state.'
    state=$("${H[@]}" history oceanseek -o json | jq -r 'last|[.revision,.status]|@tsv')
    [[ $state == "$((rev+1))"$'\tfailed' ]] || fail 'Unexpected history after admission refusal'
    echo "Admission refused startup parameter change. Failed revision $((rev+1))"
    readback "$probe"
    # A failed upgrade can leave both storage-init Jobs. A direct rollback then
    # attempts to patch the previous Job's immutable selector. Render fresh names.
    "${H[@]}" upgrade oceanseek "$pkg" --reset-values -f "$tmp/values" \
        --wait --wait-for-jobs --timeout 35m >"$tmp/recovery"
    [[ $(helm_revision) == "$((rev+2))" ]]
    "${H[@]}" get values oceanseek -o json |jq -S . >"$tmp/current-values"
    jq -S . "$tmp/values" |cmp - "$tmp/current-values"
    local job=oceanseek-storage-init-$((rev+1))
    if [[ -n $("${KN[@]}" get job "$job" --ignore-not-found -o name) ]]; then
        "${KN[@]}" wait --for=condition=Complete "job/$job" --timeout=180s
        "${KN[@]}" get job "$job" -o json | jq -e '
          select(.metadata.annotations["meta.helm.sh/release-name"]=="oceanseek" and
            .metadata.labels["app.kubernetes.io/component"]=="storage-init" and
            .status.succeeded==1 and (.status.active//0)==0 and .metadata.uid) |
          {apiVersion:"v1",kind:"DeleteOptions",propagationPolicy:"Foreground",
           preconditions:{uid:.metadata.uid}}' >"$tmp/delete"
        "${KN[@]}" delete --raw "/apis/batch/v1/namespaces/oceanseek/jobs/$job" -f "$tmp/delete" >/dev/null
        "${KN[@]}" wait --for=delete "job/$job" --timeout=120s
    fi
    await_ready
    health
    identities >"$tmp/current"
    cmp "$tmp/old" "$tmp/current"
    echo "Recovered revision $(helm_revision). Original CR/PVC identities and data verified."
}

# Rehearse failed configuration rollout without changing database storage.
monitor_rollback() {
    local before id revision
    before=$("${DC[@]}" ps -q observer)
    [[ -n $before ]]
    revision="$tmp/failed-monitor.yaml"
    cat >"$revision" <<'YAML'
services:
  prometheus:
    restart: "no"
    entrypoint: ["/bin/sh", "-ec"]
    command: ["exit 19"]
YAML
    local ok=false
    if "${DC[@]}" -f "$revision" up -d --no-deps --pull never prometheus; then
        id=$("${DC[@]}" -f "$revision" ps -aq prometheus)
        if [[ -n $id && $(timeout 60 "${D[@]}" wait "$id") == 19 ]] && readback "$probe"; then
            ok=true
            echo 'Expected failed monitoring revision, original transaction still readable'
        fi
    fi
    "${DC[@]}" up -d --no-deps --pull never --force-recreate prometheus
    await_ready
    [[ $ok == true && $before == "$("${DC[@]}" ps -q observer)" ]]
    health
}
