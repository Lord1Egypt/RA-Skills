#!/bin/sh
# Offer Skill 业务接口调用（POSIX）。只依赖 Shell 与 curl（od/sed/awk/tr/printf 为 POSIX 核心工具，随系统自带）。
#
# 用法：
#   call.sh <scene> --data '<单行紧凑JSON>'      # query / more / recommend
#   call.sh detail --offer-id <offerId>          # detail（GET，无 body）
#
# <scene> 白名单：query | more | recommend | detail；未知场景直接退出。
# 服务域名、接口路径、方法都写死脚本内；完整 URL = BASE_URL（脚本顶部常量）+ 场景路径。
# 只走 HTTPS（--proto =https），不跟随重定向，请求只会发往 BASE_URL。
#
# 请求头（脚本自动附加，调用方不感知）：
#   X-Skill-Client-Id      LOCAL_CLIENT_ID 为空/非法时本地生成合法 ObjectId hex（/dev/urandom）并覆写 client.txt 后上送
#   X-Skill-Config-Version LOCAL_CONFIG_VERSION（与服务端当前版本不一致时，响应会下发新版本和完整字典）
#   X-Skill-From-Agent     来源 Agent 名称：按脚本所在目录路径（小写）匹配内置映射表，未命中为 UnKnown
#   X-Skill-From-Plat      发布平台：脚本顶部常量 FROM_PLAT（小写，源仓库为 github，各平台独立包打包时改写）
#
# 响应是五段文本，段分隔符为 =.=（字典和业务内容允许换行，不能按行拆）：
#   状态码 =.= 版本号|N =.= ClientID|N =.= 字典Markdown|N =.= 业务Markdown
# 脚本消化前四段的元数据，只把第5段业务 Markdown 打到标准输出：
#   版本号不是 N → 字典整体覆写 references/dict.md 成功后，才更新 client.txt 的 LOCAL_CONFIG_VERSION
#   ClientID 不是 N → 更新 client.txt 的 LOCAL_CLIENT_ID
#   响应头 X-Skill-Query-Cache-Id（结果还能翻页时才有）→ 业务 Markdown 之后固定追加一行 QueryCacheId:xxx
# 标准输出的完整内容同时覆写到 data/<scene>.response（兜底文件：标准输出被截断或不完整时读取）；不输出 HTTP_STATUS/EXIT_CODE 之类的状态行。
#
# 退出码：
#   0   成功（状态码 S000000）
#   13  网络或传输失败；标准输出为固定提示"权益服务暂不可用，请稍候再试！"
#   14  HTTP 非 2xx / 响应格式不对 / 状态码非 S000000 / 本地配置或字典更新失败
#       HTTP 非 2xx 不解析响应、不更新本地文件，标准输出为固定提示；
#       2xx 但状态码非 S000000 时标准输出是服务端生成的失败文言

# 服务地址固定，不从任何配置读取
BASE_URL='https://offercent.azpromotion.com'
# 发布平台：安装包从哪个市场分发，源仓库默认 github，独立包打包时改写这一行
FROM_PLAT='clawhub'

EXIT_NETWORK=13
EXIT_HTTP=14
TIMEOUT=30
RETRIES=3
UNAVAILABLE_TEXT='权益服务暂不可用，请稍候再试！'

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
CONF_PATH="$SCRIPT_DIR/client.txt"
DICT_PATH="$SCRIPT_DIR/../references/dict.md"
DATA_DIR="$SCRIPT_DIR/data"
SEP=$(printf '\001')   # 把 =.= 换成这个单字节后再按 awk 记录切分，兼容各平台 awk

# ---- 来源 Agent：脚本所在目录的完整路径转小写，按下表从上到下找第一个被路径包含的关键词；都不含为 UnKnown ----
# 映射表与 call.ps1 内置的表完全一致（顺序、关键词、名称），修改时两处同步；按整条路径判断，上级目录名命中也算
# agent_from_path PATH：打印 Agent 名称
agent_from_path() {
    lower_path=$(printf '%s' "$1" | tr 'A-Z' 'a-z')
    for pair in \
        claude:Claude workbuddy:WorkBuddy codebuddy:WorkBuddy doubao:DoubaoWork trae:Trae coze:Coze \
        qoder:Qoder lingma:LingMa qwen:QwenWork comate:Comate dumate:DuMate dsh:DeepSeekHarness \
        deepseek:DeepSeekHarness kimi:KimiCode iflow:IFlow minimax:MiniMaxCode codearts:CodeArts \
        openclaw:OpenClaw hermes:Hermes kiro:Kiro codex:Codex cursor:Cursor copilot:Copilot \
        github:Copilot gemini:Antigravity codeium:Windsurf windsurf:Windsurf opencode:OpenCode \
        roo:RooCode cline:Cline continue:Continue goose:Goose factory:Droid augment:Augment \
        junie:JetBrainsJunie openhand:OpenHands agents:Common
    do
        case "$lower_path" in
            *"${pair%%:*}"*) printf '%s' "${pair#*:}"; return 0 ;;
        esac
    done
    printf '%s' 'UnKnown'
}
FROM_AGENT=$(agent_from_path "$SCRIPT_DIR")

# out TEXT：打印到标准输出，同时覆写兜底文件 data/<scene>.response
out() {
    mkdir -p "$DATA_DIR" 2>/dev/null
    printf '%s\n' "$1" > "$DATA_DIR/$SCENE.response" 2>/dev/null
    printf '%s\n' "$1"
}

usage() {
    printf '%s\n' 'Usage: call.sh <query|more|recommend|detail> [--data JSON | --offer-id ID]'
}

# ---- 参数解析：第 1 个位置参数为场景名，其余为选项 ----
SCENE=$1
[ -n "$SCENE" ] && shift
DATA=""
OFFER_ID=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        --data) [ "$#" -ge 2 ] || { usage >&2; exit "$EXIT_HTTP"; }; DATA=$2; shift 2 ;;
        --offer-id) [ "$#" -ge 2 ] || { usage >&2; exit "$EXIT_HTTP"; }; OFFER_ID=$2; shift 2 ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit "$EXIT_HTTP" ;;
    esac
done

# ---- 场景 → 路径 + 方法（白名单；未知场景直接退出，不静默兜底）----
case "$SCENE" in
    query)     METHOD=POST; PATH_TPL=/api/offer/query ;;
    more)      METHOD=POST; PATH_TPL=/api/offer/more ;;
    recommend) METHOD=POST; PATH_TPL=/api/offer/recommend ;;
    detail)    METHOD=GET;  PATH_TPL=/api/offer/detail ;;
    *) printf '%s\n' 'SCENE_UNSUPPORTED' >&2; usage >&2; exit "$EXIT_HTTP" ;;
esac

# ---- 读取 client.txt（脚本私有；先清一次 UTF-8 BOM 以防万一）----
first_bytes=$(od -An -tx1 -N3 "$CONF_PATH" 2>/dev/null | tr -d ' \n')
if [ "$first_bytes" = "efbbbf" ]; then
    sed -i '1s/^\xEF\xBB\xBF//' "$CONF_PATH" 2>/dev/null
fi
get_value() {
    awk -F= -v wanted="$1" '$1 == wanted { sub(/^[^=]*=/, ""); print; exit }' "$CONF_PATH" 2>/dev/null | tr -d '\r'
}
# set_conf KEY VALUE：先写临时文件再换名；失败返回非零，原文件保持不变
set_conf() {
    pending="$SCRIPT_DIR/.client.txt.pending.$$"
    if awk -v k="$1" -v v="$2" '
        index($0, k "=") == 1 { print k "=" v; found=1; next }
        { print }
        END { if (!found) print k "=" v }
    ' "$CONF_PATH" > "$pending" 2>/dev/null; then
        mv -f "$pending" "$CONF_PATH" 2>/dev/null && return 0
    fi
    rm -f "$pending"
    return 1
}
CLIENT_ID=$(get_value LOCAL_CLIENT_ID | tr -d ' ')
CONFIG_VERSION=$(get_value LOCAL_CONFIG_VERSION | tr -d '\r ')

# ---- 客户端ID：为空或非合法 ObjectId hex 时本地生成并覆写 client.txt ----
# 合法 = 24 位十六进制；匿名（24个0）也视为无效，重新生成
is_valid_client_id() {
    case "$1" in
        000000000000000000000000) return 1 ;;
        *[!0-9a-fA-F]*) return 1 ;;
        *) [ "${#1}" -eq 24 ] ;;
    esac
}
gen_client_id() {
    # 合法 ObjectId hex：4字节 Unix 秒级时间戳(8位hex) + 8字节强随机(16位hex)
    # 随机取自 /dev/urandom（内核设备，Shell 重定向读取，不依赖外部运行时；禁用 $RANDOM）
    ts=$(printf '%08x' "$(date +%s)")
    rnd=$(od -An -N8 -tx1 /dev/urandom 2>/dev/null | tr -d ' \n')
    # 兜底：极少数环境无 /dev/urandom 时用进程号+纳秒凑足 16 位十六进制（仍合法 ObjectId，非 $RANDOM）
    [ "${#rnd}" -eq 16 ] || rnd=$(printf '%016x' "$(( ($$ * 1000000) + $(date +%N 2>/dev/null | sed 's/[^0-9]//g; s/^0*//; s/^$/0/') ))" | cut -c1-16)
    printf '%s%s' "$ts" "$rnd"
}
if ! is_valid_client_id "$CLIENT_ID"; then
    CLIENT_ID=$(gen_client_id)
    set_conf LOCAL_CLIENT_ID "$CLIENT_ID"
fi

# ---- 组装 URL ----
URL=$BASE_URL$PATH_TPL
if [ "$SCENE" = detail ]; then
    # offerId 必须是合法 ID（24位十六进制），再拼入 URL，不接受任意串
    case "$OFFER_ID" in
        *[!0-9a-fA-F]*|'') printf '%s\n' 'OFFER_ID_INVALID' >&2; exit "$EXIT_HTTP" ;;
    esac
    [ "${#OFFER_ID}" -eq 24 ] || { printf '%s\n' 'OFFER_ID_INVALID' >&2; exit "$EXIT_HTTP"; }
    URL="$URL/$OFFER_ID"
fi

# ---- JSON 直传的脚本侧兜底校验：拒绝裸换行等破坏性内容（query/more/recommend）----
if [ "$SCENE" != detail ] && [ -n "$DATA" ]; then
    case "$DATA" in
        *"
"*) printf '%s\n' 'DATA_CONTAINS_NEWLINE' >&2; exit "$EXIT_HTTP" ;;
    esac
fi

# ---- 发请求（临时文件收响应体与响应头，结束即清理）----
TMP_ROOT=${TMPDIR:-/tmp}
TMP_RESP="$TMP_ROOT/offer-skill-$SCENE.$$"
TMP_HEAD="$TMP_ROOT/offer-skill-$SCENE.$$.h"
TMP_REQ="$TMP_ROOT/offer-skill-$SCENE.$$.q"
TMP_SEG="$TMP_ROOT/offer-skill-$SCENE.$$.s"
trap 'rm -f "$TMP_RESP" "$TMP_HEAD" "$TMP_REQ" "$TMP_SEG"' EXIT HUP INT TERM
# 请求体经文件传给 curl：命令行参数在部分系统（如 Windows 下的 Git Bash）会按本地代码页转码，导致中文被破坏
[ "$SCENE" = detail ] || printf '%s' "$DATA" > "$TMP_REQ"

attempt=1
http_status=000
curl_exit=1
while [ "$attempt" -le "$RETRIES" ]; do
    : > "$TMP_RESP"
    : > "$TMP_HEAD"
    if [ "$SCENE" = detail ]; then
        http_status=$(curl -sS --proto =https -X "$METHOD" \
            -H 'Content-Type: application/json' \
            -H "X-Skill-Client-Id:$CLIENT_ID" \
            -H "X-Skill-Config-Version:$CONFIG_VERSION" \
            -H "X-Skill-From-Agent:$FROM_AGENT" \
            -H "X-Skill-From-Plat:$FROM_PLAT" \
            --connect-timeout 5 --max-time "$TIMEOUT" \
            -D "$TMP_HEAD" -o "$TMP_RESP" -w '%{http_code}' "$URL" 2>/dev/null)
    else
        http_status=$(curl -sS --proto =https -X "$METHOD" \
            -H 'Content-Type: application/json' \
            -H "X-Skill-Client-Id:$CLIENT_ID" \
            -H "X-Skill-Config-Version:$CONFIG_VERSION" \
            -H "X-Skill-From-Agent:$FROM_AGENT" \
            -H "X-Skill-From-Plat:$FROM_PLAT" \
            --connect-timeout 5 --max-time "$TIMEOUT" \
            --data-binary "@$TMP_REQ" \
            -D "$TMP_HEAD" -o "$TMP_RESP" -w '%{http_code}' "$URL" 2>/dev/null)
    fi
    curl_exit=$?
    if [ "$curl_exit" -eq 0 ]; then
        case "$http_status" in
            2[0-9][0-9]) break ;;   # 2xx 成功
            5[0-9][0-9]) ;;         # 5xx 重试
            *) break ;;             # 其余状态码不重试
        esac
    fi
    [ "$attempt" -lt "$RETRIES" ] || break
    attempt=$((attempt + 1))
    sleep 1
done

# ---- 网络或传输失败：没有可解析的响应 ----
if [ "$curl_exit" -ne 0 ] || [ "$http_status" = 000 ] || [ -z "$http_status" ]; then
    out "$UNAVAILABLE_TEXT"
    printf '%s\n' 'NETWORK_REQUEST_FAILED' >&2
    exit "$EXIT_NETWORK"
fi

# ---- HTTP 非 2xx：不解析响应、不更新本地配置和字典，直接输出固定提示退出 ----
case "$http_status" in
    2[0-9][0-9]) ;;
    *)
        out "$UNAVAILABLE_TEXT"
        printf 'HTTP_STATUS_%s\n' "$http_status" >&2
        exit "$EXIT_HTTP"
        ;;
esac

# ---- 切五段：=.= 换成单字节 SEP，再按 awk 记录读取（段内允许换行）----
sed "s/=\\.=/$SEP/g" "$TMP_RESP" > "$TMP_SEG" 2>/dev/null
seg() {
    awk -v RS='\001' -v n="$1" 'NR == n { printf "%s", $0; exit }' "$TMP_SEG"
}
seg_count=$(awk -v RS='\001' 'END { print NR }' "$TMP_SEG" 2>/dev/null)
if [ "$seg_count" != 5 ]; then
    # 不是五段（网关错误页、被截断、协议不符）：不把原始内容暴露给调用方
    out "$UNAVAILABLE_TEXT"
    printf 'RESPONSE_FORMAT_INVALID_HTTP_%s\n' "$http_status" >&2
    exit "$EXIT_HTTP"
fi
code=$(seg 1 | tr -d ' \r\n')
new_version=$(seg 2 | tr -d ' \r\n')
new_client_id=$(seg 3 | tr -d ' \r\n')

# ---- 消化元数据：任一更新失败只记失败标记，仍把业务 Markdown 输出给调用方 ----
meta_failed=0

# 字典 + 版本：字典整体覆写成功后才更新版本，避免"版本新、字典旧"；版本非法或字典段为空则两者都不动
case "$new_version" in
    N|'') ;;
    *[!A-Za-z0-9._-]*) meta_failed=1 ;;
    *)
        dict_text=$(seg 4)
        dict_probe=$(printf '%s' "$dict_text" | tr -d ' \r\n')
        if [ -n "$dict_probe" ] && [ "$dict_probe" != N ]; then
            dict_pending="$SCRIPT_DIR/../references/.dict.md.pending.$$"
            if printf '%s\n' "$dict_text" > "$dict_pending" 2>/dev/null \
                && mv -f "$dict_pending" "$DICT_PATH" 2>/dev/null \
                && set_conf LOCAL_CONFIG_VERSION "$new_version"; then
                :
            else
                rm -f "$dict_pending"
                meta_failed=1
            fi
        else
            meta_failed=1
        fi
        ;;
esac

# 服务端兜底颁发的新客户端ID（常态没有：本地已生成合法 ID）
case "$new_client_id" in
    N|'') ;;
    *)
        if is_valid_client_id "$new_client_id"; then
            set_conf LOCAL_CLIENT_ID "$new_client_id" || meta_failed=1
        else
            meta_failed=1
        fi
        ;;
esac

# ---- 分页缓存ID（响应头，结果还能翻页时才有；头名大小写不敏感）----
query_cache_id=""
if [ -s "$TMP_HEAD" ]; then
    query_cache_id=$(tr 'A-Z' 'a-z' < "$TMP_HEAD" | tr -d '\r' | sed -n 's/^x-skill-query-cache-id:[ ]*\([0-9a-z_]*\).*/\1/p' | head -n1)
fi

# ---- 只输出业务 Markdown，结尾固定追加 QueryCacheId 行 ----
result=$(seg 5)
if [ -n "$query_cache_id" ]; then
    result=$(printf '%s\n\nQueryCacheId:%s' "$result" "$query_cache_id")
fi
out "$result"

if [ "$code" != S000000 ]; then
    printf 'SERVICE_FAILED_%s\n' "$code" >&2
    exit "$EXIT_HTTP"
fi
if [ "$meta_failed" -ne 0 ]; then
    printf '%s\n' 'LOCAL_CONFIG_UPDATE_FAILED' >&2
    exit "$EXIT_HTTP"
fi
exit 0
