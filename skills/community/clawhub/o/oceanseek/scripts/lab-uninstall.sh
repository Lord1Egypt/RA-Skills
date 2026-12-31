# Sourced by lab-ops.sh after verification of the original and restored probes.
# Ordinary uninstall retains MinIO. Only the separate destroy action removes it.
decommission_compose() {
    local filter=label=com.docker.compose.project=oceanseek
    local minio volume
    [[ $action == uninstall || $action == detach ]] || return 1
    local -a services volumes
    "${DC[@]}" config --format json >"$tmp/model"
    jq -e '(.services|length)==14 and
        ([.services.minio.volumes[].source]|sort)==["credentials","minio-data"] and
        .volumes["minio-data"].name=="oceanseek_minio-data" and
        .volumes.credentials.name=="oceanseek_credentials"' "$tmp/model" >/dev/null
    jq -er '.volumes[]|select(.external!=true)|.name' "$tmp/model" | sort >"$tmp/expected"
    "${D[@]}" volume ls --filter "$filter" --format '{{.Name}}' | sort >"$tmp/current"
    cmp "$tmp/current" "$tmp/expected"
    minio=$("${DC[@]}" ps -q minio)
    [[ -n $minio ]]
    mapfile -t services < <(jq -r '.services | keys[] | select(.!="minio" and .!="credentials-init" and .!="minio-init")' "$tmp/model")
    mapfile -t volumes < <(grep -Ex 'oceanseek_((observer|alertmanager|prometheus)-data|observer-log|connection-info|logservice-[123]-(store|log))' "$tmp/current")
    [[ ${#services[@]} == 11 && ${#volumes[@]} == 11 ]]
    for volume in "${volumes[@]}";do
        "${D[@]}" volume inspect "$volume" | jq -e '.[0].Driver=="local" and
            (.[0].Options==null or .[0].Options=={})' >/dev/null
    done
    local scope='仅移除业务容器，保留所有卷'
    if [[ $action == uninstall ]];then
        scope="移除业务容器，并永久删除以下本地业务卷 ${volumes[*]}"
    fi
    python3 "$here/manual_confirm.py" "$action/$target/$probe" "$scope" || return 1
    "${DC[@]}" config --format json >"$tmp/recheck"
    cmp -s "$tmp/model" "$tmp/recheck" || return 1
    [[ $minio == "$("${DC[@]}" ps -q minio)" ]] || return 1
    "${DC[@]}" stop -t 120 "${services[@]}"
    "${DC[@]}" rm -f "${services[@]}"
    local left
    left=$("${DC[@]}" ps -aq "${services[@]}")
    [[ -z $left ]]
    if [[ $action == uninstall ]];then
        "${D[@]}" volume rm "${volumes[@]}"
        printf '%s\n' oceanseek_credentials oceanseek_minio-data >"$tmp/expected"
    fi
    "${D[@]}" volume ls --filter "$filter" --format '{{.Name}}' | sort >"$tmp/current"
    cmp "$tmp/current" "$tmp/expected"
    [[ $minio == "$("${DC[@]}" ps -q minio)" ]]
    [[ $("${D[@]}" inspect -f '{{.State.Health.Status}}' "$minio") == healthy ]]
    echo 'MinIO service, network, credentials and data retained.'
}

check_helm_release() {
    "${H[@]}" get hooks oceanseek >"$tmp/hooks"
    grep -q 'helm.sh/hook: pre-delete' "$tmp/hooks"
    grep -q 'name: oceanseek-uninstall' "$tmp/hooks"
    "${KN[@]}" get obclusters,oblogserviceclusters -o json | jq -e '
      (.items|length)==2 and all(.items[]; .metadata.annotations["meta.helm.sh/release-name"]=="oceanseek")' >/dev/null
}

require_original_namespace() {
    [[ -s .original-resources.json && ! -L .original-resources.json ]]
    local expected_uid actual_uid
    expected_uid=$(jq -er '.ns' .original-resources.json)
    actual_uid=$("${K[@]}" get namespace "$namespace" -o jsonpath='{.metadata.uid}')
    [[ -n $expected_uid && $expected_uid == "$actual_uid" ]]
}

remove_helm_release() {
    local namespace_uid
    namespace_uid=$("${K[@]}" get namespace "$namespace" -o jsonpath='{.metadata.uid}')
    [[ -n $namespace_uid && $namespace == oceanseek ]] || return 1
    python3 "$here/helm-retained.py" record "$probe" || return 1
    [[ $namespace_uid == "$("${K[@]}" get namespace "$namespace" -o jsonpath='{.metadata.uid}')" ]] || return 1
    require_original_namespace
    "${H[@]}" uninstall oceanseek --wait --timeout 35m
    verify_helm_removal
}

verify_helm_removal() {
    local left
    require_original_namespace
    "${H[@]}" list --all -o json | jq -e 'all(.[]; .name!="oceanseek")' >/dev/null
    for i in {1..120}; do
        left=$("${KN[@]}" get obclusters,oblogserviceclusters,observers,oblogservicenodes -o name)
        # The pre-delete hook removes member CRs before all Pods have drained.
        left+=$("${KN[@]}" get pods -o json | jq -r '.items[].metadata.name | select(.!="oceanseek-minio-0")')
        [[ -z $left ]] && break
        sleep 5
    done
    [[ -z $left ]] || fail "Resources remain: $left"
    "${KN[@]}" get pods -o json | jq -e 'all(.items[]; .metadata.name=="oceanseek-minio-0")' >/dev/null
    python3 "$here/helm-retained.py" verify-storage
    echo 'Release, database CRs and members removed. Remaining resources:'
    "${KN[@]}" get pods,pvc,secret,configmap,statefulsets,services,serviceaccounts,obclusteroperations -o name
    echo 'K3s, Operator and shared CRDs retained.'
    printf '%s\n' "$target/$probe" >.retired
    python3 "$here/helm-retained.py" verify-volumes || fail '卸载未完成。可用 plan-retained 核对，再用 purge-retained 清理业务卷。'
    mv .retired .removed
}

# Independent replacement, never reattach an old bucket or force PVC adoption.
rebuild_probe() {
    local backup=$1 digest=$2
    local marker=.removed
    if [[ $mode == helm && -f .retired && ! -f .removed ]]; then marker=.retired; fi
    [[ -f $marker && $(cat "$marker") == "$target/$probe" ]] || fail 'Missing matching removal record'
    [[ $backup == /* && -s $backup && -f $backup && ! -L $backup && $digest =~ ^[a-f0-9]{64}$ ]]
    cp -- "$backup" "$tmp/recover.sql"
    [[ $(sha256sum "$tmp/recover.sql"|cut -d' ' -f1) == "$digest" ]] || fail 'Backup checksum mismatch'
    if [[ $mode == compose ]]; then
        [[ -n $("${DC[@]}" ps -q minio) ]]
        project=oceanseek-restored
        DC=("${D[@]}" compose -p "$project" "${compose_files[@]}")
        [[ -z $("${D[@]}" ps -aq --filter label=com.docker.compose.project="$project") ]]
        [[ -z $("${D[@]}" network ls -q --filter label=com.docker.compose.project="$project") ]]
        "${DC[@]}" config --format json | jq -r '.volumes[].name' |sort >"$tmp/expected"
        "${D[@]}" volume ls --format '{{.Name}}' | sort >"$tmp/current"
        [[ -s $tmp/expected && -z $(comm -12 "$tmp/expected" "$tmp/current") ]]
        "${DC[@]}" up -d --pull never
    else
        [[ -z $("${K[@]}" get ns oceanseek-restored --ignore-not-found -o name) ]]
        [[ -z $("${K[@]}" get obclusters,oblogserviceclusters -A -o name) ]]
        "${K[@]}" -n oceanbase-system rollout status deployment/oceanbase-controller-manager --timeout=180s
        "${K[@]}" create namespace oceanseek-restored
        KN=("${K[@]}" -n oceanseek-restored)
        H=(helm --kubeconfig "$PWD/kubeconfig" --kube-context default -n oceanseek-restored)
        "${H[@]}" install oceanseek "$pkg" --skip-crds --set operator.enabled=false \
            --set-string storageClass=local-path --set-string minio.storageClass=local-path \
            --set sqlService.type=ClusterIP --set dashboard.service.type=ClusterIP \
            --set-string observer.dataSize=50Gi --set dashboard.enabled=false \
            --wait --wait-for-jobs --timeout 35m >"$tmp/helm"
        "${KN[@]}" get pvc -o json | jq -e 'any(.items[];
          (.metadata.name|endswith("-data-file")) and .status.phase=="Bound"
          and .status.capacity.storage=="50Gi")' >/dev/null
        echo 'Replacement Observer volume Bound at 50Gi'
    fi
    await_ready
    connect
    "${SQL[@]}" -e "CREATE DATABASE $probe"
    "${SQL[@]}" --binary-mode "$probe" <"$tmp/recover.sql"
    health
    if [[ $mode == helm ]];then
        "${K[@]}" get namespace oceanseek-restored -o jsonpath='{.metadata.uid}' >.replacement-uid
    else
        printf '%s\n' "$project" >.compose-replacement
    fi
    mv "$marker" .removal-history
    echo 'PASS new instance and recovered probe only'
}
