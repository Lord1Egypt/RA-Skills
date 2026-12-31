#!/bin/bash
# perstate-view.sh — 在浏览器渲染只读 Sigma 记忆图谱
# 用法: perstate-view.sh [--session-id <id>] [--worktree <path>] [--output <path>] [--no-open] [--clusters | --no-clusters]
# 依赖: bash、awk、find、sort、xargs、base64；浏览器运行时从 esm.sh 加载固定版本 ESM

set -euo pipefail
umask 077

WORKTREE=""
SESSION_ID=""
OUTPUT=""
OPEN_BROWSER=true
CLUSTERS=true

usage() {
  cat <<'EOF'
用法: perstate-view.sh [--session-id <id>] [--worktree <path>] [--output <path>] [--no-open] [--clusters | --no-clusters]

  --session-id <id>  使用已绑定的会话
  --worktree <path>  指定 worktree（必须同时提供 --session-id）
  --output <path>    输出 HTML 路径；默认使用 mktemp 随机路径
  --no-open          只生成 HTML，不打开浏览器
  --clusters         深色星团视图，按连接关系划分社群（默认）
  --no-clusters      跳过社群划分，使用浅色标准布局

默认最多渲染 50000 个节点和 250000 条关系；扫描计数仍覆盖全部文件。
可用 PERSTATE_VIEW_MAX_NODES / PERSTATE_VIEW_MAX_EDGES 覆盖上限。
EOF
}

die() {
  echo "错误: $*" >&2
  exit 1
}

require_value() {
  [ "$#" -ge 2 ] && [ -n "$2" ] && [ "${2#--}" = "$2" ] || die "$1 需要一个值"
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --worktree)
      require_value "$@"
      WORKTREE="$2"
      shift 2
      ;;
    --session-id)
      require_value "$@"
      SESSION_ID="$2"
      shift 2
      ;;
    --output)
      require_value "$@"
      OUTPUT="$2"
      shift 2
      ;;
    --clusters)
      CLUSTERS=true
      shift
      ;;
    --no-clusters)
      CLUSTERS=false
      shift
      ;;
    --no-open)
      OPEN_BROWSER=false
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      die "未知参数: $1"
      ;;
  esac
done

SCRIPT_DIR=$(CDPATH='' cd -- "$(dirname "$0")" && pwd -P)
# shellcheck source=perstate-common.bash
source "$SCRIPT_DIR/perstate-common.bash"
ps_local_only
WORKTREE=$(ps_read_tree "$SESSION_ID" "$WORKTREE")

positive_limit() {
  local name="$1" value="$2"
  # BSD awk 和 mawk 的 %d 均可精确输出此范围；先去掉十进制前导零。
  value="${value#"${value%%[!0]*}"}"
  case "$value" in
    ''|*[!0-9]*) die "$name 必须是正整数" ;;
  esac
  if [ "${#value}" -gt 10 ] || [ "$value" -gt 2147483647 ]; then
    die "$name 不能超过 2147483647"
  fi
  printf '%s' "$value"
}
MAX_NODES=$(positive_limit PERSTATE_VIEW_MAX_NODES "${PERSTATE_VIEW_MAX_NODES-50000}")
MAX_EDGES=$(positive_limit PERSTATE_VIEW_MAX_EDGES "${PERSTATE_VIEW_MAX_EDGES-250000}")

TMP_BASE="${TMPDIR:-/tmp}"
TMP_BASE="${TMP_BASE%/}"
case "$TMP_BASE" in /*) ;; *) TMP_BASE="$PWD/$TMP_BASE" ;; esac
TMP_ROOT=""
HTML_STAGE=""
OUTPUT_SEED=""
DEFAULT_OUTPUT=false
FINALIZED=false

cleanup() {
  if [ -n "$OUTPUT_SEED" ] && [ -e "$OUTPUT_SEED" ]; then
    rm -f -- "$OUTPUT_SEED"
  fi
  if [ -n "$HTML_STAGE" ] && [ -e "$HTML_STAGE" ]; then
    rm -f -- "$HTML_STAGE"
  fi
  if [ -n "$TMP_ROOT" ] && [ -d "$TMP_ROOT" ]; then
    rm -rf -- "$TMP_ROOT"
  fi
  if [ "$DEFAULT_OUTPUT" = true ] && [ "$FINALIZED" = false ] && [ -n "$OUTPUT" ] && [ -e "$OUTPUT" ]; then
    rm -f -- "$OUTPUT"
  fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

TMP_ROOT=$(mktemp -d "$TMP_BASE/perstate-view.XXXXXXXX")

if [ -z "$OUTPUT" ]; then
  OUTPUT_SEED=$(mktemp "$TMP_BASE/perstate-graph.XXXXXXXX")
  OUTPUT="${OUTPUT_SEED}.html"
  if ! ln -- "$OUTPUT_SEED" "$OUTPUT"; then
    die "无法创建随机输出文件"
  fi
  DEFAULT_OUTPUT=true
  rm -f -- "$OUTPUT_SEED"
  OUTPUT_SEED=""
elif [[ "$OUTPUT" != /* ]]; then
  OUTPUT="$PWD/$OUTPUT"
fi
[ ! -d "$OUTPUT" ] || die "输出路径不能是目录: $OUTPUT"
OUTPUT_DIR=$(dirname "$OUTPUT")
[ -d "$OUTPUT_DIR" ] || die "输出目录不存在: $OUTPUT_DIR"
[[ "$OUTPUT" = *.html || "$OUTPUT" = *.htm ]] || die '输出文件必须是 HTML。'
[[ ! -L "$OUTPUT" && ( ! -e "$OUTPUT" || -f "$OUTPUT" ) ]] || die '输出必须是常规文件。'
output_parent=$(cd -P "$OUTPUT_DIR" && pwd -P)
tree_root=$(cd -P "$WORKTREE" && pwd -P)
[[ "$output_parent/" != "$tree_root/"* && "$output_parent/" != "$(cd -P "$HOME" && pwd -P)/.perstate/"* ]] || die '请将私有图谱导出到仓库和状态目录之外。'
HTML_STAGE=$(mktemp "$OUTPUT_DIR/.perstate-view.XXXXXXXX")

cd "$WORKTREE"

# BSD awk 不支持以 NUL 分隔的输入。按批传递路径，仅在清单中转义 % 和换行，
# 不改变排序或实际文件名。后续用同一 awk 进程处理所有批次，节点表只建立一次。
list_files() {
  [ -d entities ] || return 0
  find entities "$@" -type f -print0 | LC_ALL=C sort -z | LC_ALL=C xargs -0 -n 512 awk '
    BEGIN {
      for (i = 1; i < ARGC; i++) {
        path = ARGV[i]
        gsub(/%/, "%25", path)
        gsub(/\n/, "%0A", path)
        print path
      }
      exit
    }'
}
list_files -mindepth 2 -maxdepth 2 -name entity.md > "$TMP_ROOT/nodes.list"
list_files -mindepth 3 -maxdepth 3 -name '*.md' ! -name entity.md > "$TMP_ROOT/edges.list"

if ! BRANCH=$(git branch --show-current 2>/dev/null); then
  BRANCH="unknown"
fi
[ -n "$BRANCH" ] || BRANCH="unknown"
if ! REMOTE_URL=$(git remote get-url origin 2>/dev/null); then
  REMOTE_URL="local"
fi
BADGE="${REMOTE_URL%/}"
BADGE="${BADGE##*/}"
case "$BADGE" in
  *:*) BADGE="${BADGE##*:}" ;;
esac
BADGE="${BADGE%.git}"
[ -n "$BADGE" ] || BADGE="local"

# 空图也需要四个有效的（空）数据流。
for stream in nodes edges node-content edge-content; do
  : > "$TMP_ROOT/$stream.jsonl"
done

cat > "$HTML_STAGE" <<'HTML_HEAD'
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>perstate graph</title>
  <style>
    :root {
      color-scheme: light;
      --paper: #faf9f5; --sheet: #fffefa; --ink: #192736; --muted: #586672;
      --rule: #dcdedb; --soft: #efefea; --accent: #ce4d27; --point: #285984;
      --thread: #47759c; --leader: #8d9daa; --focus: #bd441c; --inverse: #ffffff;
      --mono: ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace;
      --display: 'Iowan Old Style', 'Palatino Linotype', 'Songti SC', Georgia, serif;
      --inset: clamp(22px, 3.2vw, 52px);
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }
    :root.night {
      color-scheme: dark;
      --paper: #0b1120; --sheet: #111c30; --ink: #f1f4fc; --muted: #a3b1c7;
      --rule: #2c3952; --soft: #1c2a42; --accent: #ffab6a; --point: #9dcffe;
      --thread: #5497d7; --leader: #5e7e9e; --focus: #ffb876; --inverse: #11182a;
    }
    * { box-sizing: border-box; }
    body { margin: 0; overflow: hidden; background: var(--paper); color: var(--ink); }
    #graph { position: relative; width: 100vw; height: 100vh; }
    #header, #tools, #legend, #layout-status { position: fixed; z-index: 2; }
    .night #graph { background: radial-gradient(ellipse at 51% 48%, #11213b 0%, var(--paper) 75%); }
    .night #graph .sigma-nodes { filter: drop-shadow(0 0 3px #57afffbd); }
    #header, #legend, #layout-status { background: var(--paper); box-shadow: 0 0 22px 12px var(--paper); }
    #header { top: var(--inset); left: var(--inset); max-width: min(30vw, 390px); pointer-events: none; }
    #signature { display: flex; gap: 10px; align-items: center; font-size: 17px; font-weight: 650; letter-spacing: -.6px; }
    #signature svg { color: var(--accent); flex: none; }
    #badge { font: 11px var(--mono); color: var(--muted); }
    #badge::before { content: '/'; margin-right: 10px; opacity: .6; }
    #branch, #badge { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    #branch { margin: 26px 0 8px; font: 500 clamp(28px, 2.8vw, 42px)/1.1 var(--display); letter-spacing: -.04em; }
    #counts { color: var(--muted); font-size: 13px; line-height: 1.7; font-variant-numeric: tabular-nums; pointer-events: auto; }
    #counts strong { color: var(--ink); font-weight: 550; }
    #counts strong + strong::before { content: '·'; margin: 0 9px; color: var(--muted); }
    #legend { left: var(--inset); bottom: 76px; display: grid; gap: 12px; color: var(--muted); font-size: 12px; pointer-events: none; }
    #legend span { display: flex; gap: 10px; align-items: center; text-transform: capitalize; }
    #legend span::before { width: 8px; height: 8px; border-radius: 50%; background: var(--color); content: ''; }
    #legend.modules { grid-template-columns: 1fr 1fr; gap: 4px 10px; pointer-events: auto; }
    #legend.modules :is(button,span) { display: flex; gap: 8px; align-items: center; font: 12px var(--mono); color: var(--ink); border: 0; border-radius: 5px; padding: 5px 6px; background: none; }
    #legend.modules button::before { content: ''; width: 8px; height: 8px; background: var(--color); border-radius: 50%; box-shadow: 0 0 9px var(--color); }
    #legend.modules button:hover, #legend.modules button:focus-visible { background: var(--soft); }
    #legend.modules small { min-width: 24px; text-align: right; color: var(--muted); font-size: 11px; margin-left: auto; }
    #legend.modules::before { padding: 0 0 6px 6px; content: "Modules"; text-transform: uppercase; letter-spacing: .12em; font: 10px var(--mono); color: var(--muted); grid-column: 1 / -1; }
    #legend:empty, #legend[hidden] { display: none; }
    #layout-status { bottom: 32px; left: var(--inset); padding-top: 10px; border-top: 1px solid var(--rule); font: 10px var(--mono); letter-spacing: .065em; text-transform: uppercase; color: var(--muted); }
    #tools { top: var(--inset); right: var(--inset); display: flex; gap: 4px; }
    button { color: inherit; font: inherit; cursor: pointer; }
    #tools button, #preview-close { display: grid; place-items: center; width: 36px; height: 36px; border: 1px solid var(--rule); background: var(--sheet); border-radius: 50%; }
    #tools button:hover, #preview-close:hover { background: var(--soft); border-color: var(--muted); }
    #tools button:focus-visible, #preview-close:focus-visible { outline: 2px solid var(--point); outline-offset: 3px; }
    #theme { margin-left: 10px; }
    .night #moon, :root:not(.night) #sun { display: none; }
    #status { position: fixed; inset: 0; z-index: 50; display: grid; place-items: center; padding: 32px; color: var(--muted); background: var(--paper); font-size: 14px; text-align: center; }
    #status[hidden] { display: none; }
    #status.error { color: var(--accent); }
    #preview { position: fixed; top: calc(var(--inset) + 62px); right: var(--inset); z-index: 3; display: none; width: min(352px, 38vw); max-height: calc(100vh - var(--inset) * 2 - 62px); padding: 24px; overflow: auto; background: var(--sheet); border: 1px solid var(--rule); border-radius: 12px; }
    #preview.visible { display: block; box-shadow: 0 8px 36px rgb(0 0 0 / 7%); }
    #preview.left { left: var(--inset); right: auto; }
    #preview-close { position: absolute; top: 16px; right: 16px; width: 28px; height: 28px; color: var(--muted); border: none; background: var(--soft); font-size: 18px; }
    #preview-kind { margin: 0 30px 0 0; color: var(--muted); font: 11px var(--mono); letter-spacing: .08em; text-transform: uppercase; overflow-wrap: anywhere; }
    #preview-kind::before { display: inline-block; width: 8px; height: 8px; margin-right: 8px; border-radius: 50%; background: var(--color); content: ''; }
    #preview-title { margin: 14px 0 22px; font: 500 27px/1.15 var(--display); letter-spacing: -.03em; overflow-wrap: anywhere; }
    #preview-content { font-size: 13px; line-height: 1.65; overflow-wrap: anywhere; }
    #preview-content :is(h1,h2,h3,h4,h5,h6) { margin: 22px 0 8px; font-size: 14px; font-weight: 650; line-height: 1.3; }
    #preview-content p { margin: 8px 0; white-space: pre-wrap; }
    #preview-content ul, #preview-content ol { margin: 8px 0; padding-left: 20px; }
    #preview-content pre { padding: 10px 12px; overflow-x: auto; background: var(--soft); border-radius: 6px; white-space: pre-wrap; }
    #preview-content code, .relationship-id { font: 11px var(--mono); }
    .meta-table { width: 100%; border-collapse: collapse; table-layout: fixed; font-size: 12px; }
    .meta-table td { padding: 5px 0; border-bottom: 1px solid var(--rule); vertical-align: top; }
    .meta-key { width: 88px; color: var(--muted); overflow-wrap: anywhere; }
    .meta-value { white-space: pre-wrap; }
    .empty, .relationship-id { color: var(--muted); }
    .relationship-list { padding: 10px; background: var(--soft); border-radius: 6px; }
    .relationship-list button { padding: 2px 0; border: 0; background: none; text-decoration: underline; }
    .relationship-list .selected { font-weight: 700; }
    @media (min-width: 1080px) {
      #graph:has(~ #preview.visible.docked) { width: calc(100% - 390px); }
      #graph:has(~ #preview.visible.docked.left) { margin-left: auto; }
    }
    @media (min-width: 761px) {
      #preview.below { top: auto; bottom: var(--inset); }
      body:has(#preview.visible.left) :is(#branch, #counts) { display: none; }
      body:has(#preview.visible) #legend { display: none; }
    }
    @media (max-width: 760px) {
      :root { --inset: 16px; }
      #header { max-width: calc(100% - 178px); }
      #signature { font-size: 14px; gap: 5px; }
      #signature svg { width: 19px; height: 19px; }
      #branch { margin: 9px 0 3px; font-size: 22px; }
      #counts { width: max-content; max-width: calc(100vw - 32px); font-size: 11px; }
      #badge, #layout-status { display: none; }
      #tools button { width: 30px; height: 30px; }
      #theme { margin-left: 2px; }
      #legend { left: 12px; right: 12px; bottom: 14px; display: flex; flex-wrap: wrap; justify-content: center; gap: 6px 14px; font-size: 11px; }
      #legend span { gap: 5px; }
      #legend.modules { gap: 3px 5px; }
      #legend.modules :is(button,span) { gap: 4px; padding: 8px 4px; font-size: 11px; }
      #legend.modules small, #legend.modules::before { display: none; }
      #graph { margin-top: 116px; height: calc(100vh - 178px); min-height: 100px; }
      #preview, #preview.left { top: auto; bottom: 12px; left: 12px; right: 12px; width: auto; max-height: calc(43vh - 12px); padding: 18px; }
      #preview.above { top: 110px; bottom: auto; max-height: calc((100vh - 178px) * .44); }
    }
  </style>
</head>
<body>
  <header id="header">
    <div id="signature">
      <svg width="26" height="26" viewBox="-15 -15 30 30" fill="none" stroke="currentColor" stroke-width="1.65" aria-hidden="true">
        <ellipse rx="6" ry="13.5"/><ellipse rx="6" ry="13.5" transform="rotate(60)"/><ellipse rx="6" ry="13.5" transform="rotate(120)"/>
        <circle r="2" fill="currentColor" stroke="none"/>
      </svg>perstate<span id="badge"></span>
    </div>
    <h1 id="branch"></h1>
    <div id="counts"></div>
  </header>
  <nav id="tools" aria-label="View controls">
    <button id="zoom-out" type="button" title="Zoom out" aria-label="Zoom out"><svg width="16" height="16" viewBox="0 0 16 16" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M2 8h12"/></svg></button>
    <button id="zoom-in" type="button" title="Zoom in" aria-label="Zoom in"><svg width="16" height="16" viewBox="0 0 16 16" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M2 8h12M8 2v12"/></svg></button>
    <button id="fit" type="button" title="Reset view" aria-label="Reset view"><svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M2 6V2h4m4 0h4v4m0 4v4h-4m-4 0H2v-4"/></svg></button>
    <button id="theme" type="button" title="Night view" aria-label="Night view" aria-pressed="false">
      <svg width="17" height="17" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" aria-hidden="true">
        <path id="moon" d="M17.3 12.1A7.8 7.8 0 0 1 7.9 2.7a7.6 7.6 0 1 0 9.4 9.4Z"/>
        <g id="sun"><circle cx="10" cy="10" r="4"/><path d="M10 0v3m0 14v3M0 10h3m14 0h3M3 3l2 2m10 10 2 2M3 17l2-2M15 5l2-2"/></g>
      </svg>
    </button>
  </nav>
  <main id="graph" aria-label="Knowledge graph"></main>
  <div id="layout-status"></div>
  <div id="legend" aria-label="Entity types"></div>
  <div id="status" role="status" aria-live="polite">Decoding graph data…</div>
  <aside id="preview" aria-label="Graph item preview">
    <button id="preview-close" type="button" aria-label="Close preview">×</button>
    <div id="preview-kind"></div>
    <h2 id="preview-title"></h2>
    <div id="preview-content"></div>
  </aside>
  <script type="text/plain" id="graph-data">
HTML_HEAD
LC_ALL=C VIEW_TMP="$TMP_ROOT" VIEW_BRANCH="$BRANCH" VIEW_BADGE="$BADGE" \
  awk -v maxnodes="$MAX_NODES" -v maxedges="$MAX_EDGES" -f "$SCRIPT_DIR/perstate-view.awk" \
    "$TMP_ROOT/nodes.list" "$TMP_ROOT/edges.list" | base64 >> "$HTML_STAGE"
cat >> "$HTML_STAGE" <<'HTML_BODY'
  </script>
  <script type="module">
HTML_BODY
if [ "$CLUSTERS" = true ]; then
  cat "$SCRIPT_DIR/perstate-view-clusters.js" >> "$HTML_STAGE"
fi
cat "$SCRIPT_DIR/perstate-view-labels.js" >> "$HTML_STAGE"
cat >> "$HTML_STAGE" <<'HTML_BODY'
    const graphContainer = document.getElementById("graph");
    const statusElement = document.getElementById("status");
    const branchElement = document.getElementById("branch");
    const countsElement = document.getElementById("counts");
    const layoutStatusElement = document.getElementById("layout-status");
    const badgeElement = document.getElementById("badge");
    const previewElement = document.getElementById("preview");
    const previewTitleElement = document.getElementById("preview-title");
    const previewContentElement = document.getElementById("preview-content");
    const closePreviewButton = document.getElementById("preview-close");

    class ViewError extends Error {
      constructor(stage, message, cause) {
        super(message, cause ? { cause } : undefined);
        this.name = "PerstateViewError";
        this.stage = stage;
      }
    }

    const runtime = {
      engine: "sigma",
      graph: null,
      renderer: null,
      stats: {
        nodes: 0,
        edges: 0,
        skippedEdges: 0,
        partial: false,
        layoutMs: 0,
        overlapPairs: 0,
        visibleLabels: 0,
        error: null,
      },
    };
    let resolveReady;
    let rejectReady;
    const ready = new Promise((resolve, reject) => {
      resolveReady = resolve;
      rejectReady = reject;
    });
    ready.catch(() => {});
    const api = {};
    Object.defineProperties(api, {
      ready: { enumerable: true, value: ready },
      engine: { enumerable: true, get: () => runtime.engine },
      graph: { enumerable: true, get: () => runtime.graph },
      renderer: { enumerable: true, get: () => runtime.renderer },
      stats: { enumerable: true, get: () => Object.freeze({ ...runtime.stats }) },
    });
    Object.freeze(api);
    Object.defineProperty(window, "__PERSTATE_VIEW__", { enumerable: true, configurable: false, writable: false, value: api });

    function setLoading(message) {
      statusElement.classList.remove("error");
      statusElement.hidden = false;
      statusElement.textContent = message;
      layoutStatusElement.textContent = message;
    }

    function showError(error) {
      const stage = error && error.stage ? error.stage : "render";
      const message = error instanceof Error ? error.message : String(error);
      runtime.stats.error = `${stage}: ${message}`;
      statusElement.classList.add("error");
      statusElement.hidden = false;
      statusElement.dataset.stage = stage;
      statusElement.textContent = `${stage} error: ${message}`;
      layoutStatusElement.textContent = `${stage} error`;
    }

    function decodePayload() {
      try {
        const encoded = document.getElementById("graph-data").textContent.replace(/\s+/g, "");
        const binary = atob(encoded);
        const bytes = new Uint8Array(binary.length);
        for (let index = 0; index < binary.length; index++) bytes[index] = binary.charCodeAt(index);
        return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
      } catch (error) {
        throw new ViewError("data", "graph payload is not valid Base64 UTF-8 JSON", error);
      }
    }

    function validatePayload(payload) {
      if (payload?.version !== 1 || !Array.isArray(payload.nodes) || !Array.isArray(payload.edges)) {
        throw new ViewError("data", "expected version 1 graph data with nodes and edges arrays");
      }
      if (payload.meta?.nodes?.rendered !== payload.nodes.length || payload.meta?.edges?.rendered !== payload.edges.length ||
          !payload.contents?.nodes || !payload.contents?.edges) {
        throw new ViewError("data", "graph counts or document maps are incomplete");
      }
      const nodeIds = new Set();
      for (const node of payload.nodes) {
        if (!node || typeof node.id !== "string" || node.id.trim() === "") {
          throw new ViewError("data", "node id must be a non-empty string");
        }
        if (nodeIds.has(node.id)) throw new ViewError("data", `duplicate node id: ${JSON.stringify(node.id)}`);
        if (typeof ownContent(payload.contents.nodes, node.id) !== "string") {
          throw new ViewError("data", `missing node content: ${JSON.stringify(node.id)}`);
        }
        nodeIds.add(node.id);
      }
      const edgeIds = new Set();
      for (const edge of payload.edges) {
        if (!edge || typeof edge.id !== "string" || edge.id === "") throw new ViewError("data", "edge id must be a non-empty string");
        if (edgeIds.has(edge.id)) throw new ViewError("data", `duplicate edge id: ${JSON.stringify(edge.id)}`);
        if (!nodeIds.has(edge.from) || !nodeIds.has(edge.to)) throw new ViewError("data", `dangling rendered edge: ${JSON.stringify(edge.id)}`);
        if (typeof ownContent(payload.contents.edges, edge.id) !== "string") {
          throw new ViewError("data", `missing edge content: ${JSON.stringify(edge.id)}`);
        }
        edgeIds.add(edge.id);
      }
      return payload;
    }

    function supportsWebGL() {
      try {
        const canvas = document.createElement("canvas");
        return Boolean(canvas.getContext("webgl2") || canvas.getContext("webgl") || canvas.getContext("experimental-webgl"));
      } catch (_error) {
        return false;
      }
    }

    function withTimeout(promise, milliseconds, stage, message) {
      return Promise.race([
        promise,
        new Promise((_, reject) => setTimeout(() => reject(new ViewError(stage, message)), milliseconds)),
      ]);
    }

    function nextFrame() {
      return new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    }

    function compareIds(left, right) {
      return left < right ? -1 : left > right ? 1 : 0;
    }

    function hash32(value, seed = 2166136261) {
      let hash = seed >>> 0;
      for (let index = 0; index < value.length; index++) {
        hash ^= value.charCodeAt(index);
        hash = Math.imul(hash, 16777619);
      }
      hash ^= hash >>> 16;
      return hash >>> 0;
    }

    function stablePosition(id, count) {
      const first = hash32(id);
      const second = hash32(id, 2246822519);
      const angle = (first / 4294967296) * Math.PI * 2;
      const radius = Math.sqrt((second + 1) / 4294967297) * Math.max(10, Math.sqrt(Math.max(count, 1)) * 2.8);
      return { x: Math.cos(angle) * radius, y: Math.sin(angle) * radius };
    }

    function sunflowerLayout(graph, ids) {
      const goldenAngle = Math.PI * (3 - Math.sqrt(5));
      const spacing = ids.length > 50000 ? 3.2 : ids.length > 20000 ? 3.8 : 4.5;
      ids.forEach((id, index) => {
        const phase = (hash32(id) / 4294967296 - 0.5) * 0.18;
        const angle = index * goldenAngle + phase;
        const radius = spacing * Math.sqrt(index + 0.5);
        graph.mergeNodeAttributes(id, { x: Math.cos(angle) * radius, y: Math.sin(angle) * radius });
      });
    }

    function layoutTier(nodeCount, edgeCount) {
      if (nodeCount > 10000) return { mode: "sunflower", iterations: 0 };
      if (nodeCount < 2 || !edgeCount) return { mode: "stable", iterations: 0 };
      if (nodeCount <= 250) return { mode: "forceatlas2", iterations: 350 };
      if (nodeCount <= 1000) return { mode: "forceatlas2", iterations: 250 };
      if (nodeCount <= 3000) return { mode: "forceatlas2", iterations: 160 };
      return { mode: "forceatlas2", iterations: 80 };
    }

    function forceAtlasSettings(nodeCount) {
      // Keep CSS dot radii out of the physics. Resolve collisions in a separate
      // pass so local attraction, not synthetic repulsion, determines structure.
      return {
        gravity: 0.04, scalingRatio: 15, strongGravityMode: true,
        slowDown: nodeCount <= 500 ? 1 : nodeCount <= 2500 ? 2 : 3,
        barnesHutOptimize: nodeCount > 200, barnesHutTheta: nodeCount > 2500 ? 0.8 : 0.6,
      };
    }

    function collisionGeometry(graph, ids) {
      let minX = Infinity;
      let maxX = -Infinity;
      let minY = Infinity;
      let maxY = -Infinity;
      let maxSize = 1;
      const positions = ids.map((id) => {
        const attributes = graph.getNodeAttributes(id);
        const x = Number.isFinite(attributes.x) ? attributes.x : 0;
        const y = Number.isFinite(attributes.y) ? attributes.y : 0;
        const size = Number.isFinite(attributes.size) ? attributes.size : 1;
        minX = Math.min(minX, x); maxX = Math.max(maxX, x);
        minY = Math.min(minY, y); maxY = Math.max(maxY, y);
        maxSize = Math.max(maxSize, size);
        return { id, x, y, size, radius: 0 };
      });
      const extent = Math.max(maxX - minX, maxY - minY, Math.sqrt(Math.max(ids.length, 1)));
      // Work in graph units, independent of the viewport. Budget a 600px stage
      // for ordinary graphs and cap the area occupied by dots on large graphs.
      const unitsPerPixel = extent / Math.max(600, 4 * maxSize * Math.sqrt(ids.length));
      for (const point of positions) point.radius = point.size * unitsPerPixel;
      return { positions, cellSize: 2 * maxSize * unitsPerPixel, unitsPerPixel };
    }

    // A cell is as wide as the largest dot. Compare only with earlier points
    // in this cell or its eight neighbors, both during layout and on screen.
    function overlapPairs(points, cellSize, onOverlap) {
      const buckets = new Map();
      let pairs = 0;
      for (const point of points) {
        const x = Math.floor(point.x / cellSize);
        const y = Math.floor(point.y / cellSize);
        for (let i = x - 1; i <= x + 1; i++) {
          for (let j = y - 1; j <= y + 1; j++) {
            const candidates = buckets.get(`${i},${j}`);
            if (!candidates) continue;
            for (const other of candidates) {
              const distance = Math.hypot(point.x - other.x, point.y - other.y);
              const minimum = point.radius + other.radius;
              if (distance >= minimum) continue;
              pairs++;
              if (onOverlap) onOverlap(point, other, distance, minimum);
            }
          }
        }
        const key = `${x},${y}`;
        if (!buckets.has(key)) buckets.set(key, []);
        buckets.get(key).push(point);
      }
      return pairs;
    }

    function separateCollisions(graph, ids) {
      if (ids.length < 2) return 1;
      const { positions, cellSize, unitsPerPixel } = collisionGeometry(graph, ids);
      const maxRounds = ids.length > 20000 ? 16 : ids.length > 10000 ? 24 : ids.length > 5000 ? 40 : 72;
      for (let round = 0; round < maxRounds; round++) {
        for (const point of positions) point.dx = point.dy = 0;
        const pairs = overlapPairs(positions, cellSize, (a, b, distance, minimum) => {
          // Leave a little clearance instead of converging to tangency from below.
          const push = (minimum * 1.04 - distance) / 2;
          const angle = distance ? Math.atan2(a.y - b.y, a.x - b.x)
            : hash32(`${a.id}\u0000${b.id}`) / 4294967296 * Math.PI * 2;
          const dx = Math.cos(angle) * push;
          const dy = Math.sin(angle) * push;
          a.dx += dx; a.dy += dy;
          b.dx -= dx; b.dy -= dy;
        });
        if (!pairs) break;
        for (const point of positions) {
          point.x += point.dx;
          point.y += point.dy;
        }
      }

      // Remember the stage length needed to preserve separation. Keep the
      // base radii intact so resizing back to desktop restores them exactly.
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      for (const { id, x, y } of positions) {
        graph.mergeNodeAttributes(id, { x, y });
        minX = Math.min(minX, x); maxX = Math.max(maxX, x);
        minY = Math.min(minY, y); maxY = Math.max(maxY, y);
      }
      return Math.max(maxX - minX, maxY - minY, 1) / unitsPerPixel;
    }

    function screenOverlaps(graph, renderer) {
      let maxRadius = 0;
      const points = graph.mapNodes((id, attributes) => {
        const radius = renderer.scaleSize(renderer.getNodeDisplayData(id).size);
        maxRadius = Math.max(maxRadius, radius);
        return { ...renderer.graphToViewport(attributes), radius };
      });
      return overlapPairs(points, 2 * maxRadius);
    }

    const groupColors = new Map([
      ["domain", ["#d25631", "#ef6b38"]], ["concept", ["#2b61be", "#549aff"]],
      ["technology", ["#168653", "#35b87c"]], ["person", ["#a050af", "#a679ed"]],
      ["framework", ["#af6417", "#d28e05"]], ["insight", ["#008e7e", "#00a888"]],
    ]);
    const themeButton = document.getElementById("theme");
    const palette = {};
    function setTheme(night) {
      document.documentElement.classList.toggle("night", night);
      themeButton.setAttribute("aria-pressed", String(night));
      const style = getComputedStyle(document.documentElement);
      palette.night = night;
      for (const key of ["paper", "ink", "muted", "accent", "point", "thread", "leader", "focus", "inverse"]) {
        palette[key] = style.getPropertyValue(`--${key}`).trim();
      }
    }
    const clusterMode = typeof layoutClusters === "function";
    setTheme(location.hash === "#night" || (clusterMode && location.hash !== "#day"));

    function nodeColor(group) {
      return groupColors.get(group)?.[Number(palette.night)] || palette.muted;
    }

    function hexToRgb(hex) {
      const match = /^#([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
      return match ? { r: parseInt(match[1], 16), g: parseInt(match[2], 16), b: parseInt(match[3], 16) } : { r: 107, g: 114, b: 128 };
    }

    function rgbToHex(red, green, blue) {
      return `#${[red, green, blue].map((value) => Math.max(0, Math.min(255, Math.round(value))).toString(16).padStart(2, "0")).join("")}`;
    }

    function dimColor(hex, amount) {
      const color = hexToRgb(hex);
      const bg = hexToRgb(palette.paper);
      return rgbToHex(bg.r + (color.r - bg.r) * amount, bg.g + (color.g - bg.g) * amount, bg.b + (color.b - bg.b) * amount);
    }

    function roundedRectanglePath(context, x, y, width, height, radius) {
      if (typeof context.roundRect === "function") {
        context.roundRect(x, y, width, height, radius);
        return;
      }
      const safeRadius = Math.min(radius, width / 2, height / 2);
      context.moveTo(x + safeRadius, y);
      context.lineTo(x + width - safeRadius, y);
      context.quadraticCurveTo(x + width, y, x + width, y + safeRadius);
      context.lineTo(x + width, y + height - safeRadius);
      context.quadraticCurveTo(x + width, y + height, x + width - safeRadius, y + height);
      context.lineTo(x + safeRadius, y + height);
      context.quadraticCurveTo(x, y + height, x, y + height - safeRadius);
      context.lineTo(x, y + safeRadius);
      context.quadraticCurveTo(x, y, x + safeRadius, y);
    }

    function parseFrontmatter(rawContent) {
      const lines = String(rawContent || "").replace(/\r\n?/g, "\n").split("\n");
      if (lines[0] !== "---") return { metadata: [], body: lines };
      let closing = -1;
      for (let index = 1; index < lines.length; index++) {
        if (lines[index] === "---") { closing = index; break; }
      }
      if (closing < 0) return { metadata: [], body: lines };
      const metadata = [];
      let current = null;
      for (const line of lines.slice(1, closing)) {
        const item = /^\s+-\s+(.*)$/.exec(line);
        if (item && current) {
          current.values.push(item[1].trim());
          continue;
        }
        const field = /^([A-Za-z0-9_.-]+):\s*(.*)$/.exec(line);
        if (!field) continue;
        current = { key: field[1], values: [] };
        if (field[2].trim() && field[2].trim() !== "null" && field[2].trim() !== "[]") current.values.push(field[2].trim());
        metadata.push(current);
      }
      return { metadata: metadata.filter((item) => item.values.length > 0), body: lines.slice(closing + 1) };
    }

    function renderMarkdownSubset(lines, target) {
      const fragment = document.createDocumentFragment();
      let paragraph = [];
      let list = null;
      let code = null;

      const flushParagraph = () => {
        if (!paragraph.length) return;
        const element = document.createElement("p");
        element.textContent = paragraph.join(" ");
        fragment.appendChild(element);
        paragraph = [];
      };
      const closeList = () => { list = null; };
      const flushCode = () => {
        if (code === null) return;
        const pre = document.createElement("pre");
        const element = document.createElement("code");
        element.textContent = code.join("\n");
        pre.appendChild(element);
        fragment.appendChild(pre);
        code = null;
      };

      for (const line of lines) {
        if (code !== null) {
          if (/^\s*```/.test(line)) flushCode();
          else code.push(line);
          continue;
        }
        if (/^\s*```/.test(line)) {
          flushParagraph(); closeList(); code = [];
          continue;
        }
        const heading = /^(#{1,6})\s+(.*)$/.exec(line);
        if (heading) {
          flushParagraph(); closeList();
          const element = document.createElement(`h${heading[1].length}`);
          element.textContent = heading[2];
          fragment.appendChild(element);
          continue;
        }
        const unordered = /^\s*[-*+]\s+(.*)$/.exec(line);
        const ordered = /^\s*\d+[.)]\s+(.*)$/.exec(line);
        if (unordered || ordered) {
          flushParagraph();
          const tagName = ordered ? "ol" : "ul";
          if (!list || list.tagName.toLowerCase() !== tagName) {
            list = document.createElement(tagName);
            fragment.appendChild(list);
          }
          const item = document.createElement("li");
          item.textContent = (ordered || unordered)[1];
          list.appendChild(item);
          continue;
        }
        if (line.trim() === "") {
          flushParagraph(); closeList();
          continue;
        }
        closeList();
        paragraph.push(line.trim());
      }
      flushParagraph();
      flushCode();
      if (!fragment.childNodes.length) {
        const empty = document.createElement("p");
        empty.className = "empty";
        empty.textContent = "(no content available)";
        fragment.appendChild(empty);
      }
      target.appendChild(fragment);
    }

    function renderDocument(rawContent, target) {
      target.replaceChildren();
      const parsed = parseFrontmatter(rawContent);
      if (parsed.metadata.length) {
        const table = document.createElement("table");
        table.className = "meta-table";
        const body = document.createElement("tbody");
        for (const item of parsed.metadata) {
          const row = document.createElement("tr");
          const key = document.createElement("td");
          const value = document.createElement("td");
          key.className = "meta-key";
          value.className = "meta-value";
          key.textContent = item.key;
          value.textContent = item.values.join(", ");
          row.append(key, value);
          body.appendChild(row);
        }
        table.appendChild(body);
        target.appendChild(table);
      }
      const section = document.createElement("div");
      section.className = "body-section";
      renderMarkdownSubset(parsed.body, section);
      target.appendChild(section);
    }

    function ownContent(map, id) {
      return Object.prototype.hasOwnProperty.call(map, id) ? map[id] : undefined;
    }

    // Graphology adjacency and Sigma caches use ordinary objects. Escape only
    // reserved keys and the escape prefix; never change repository IDs in previews.
    function nodeKey(id) {
      return id.startsWith("~") || id in Object.prototype ? `~${id}` : id;
    }

    async function buildView(payload, modules, tier) {
      const Sigma = modules[0].default;
      const { EdgeArrowProgram, NodeCircleProgram } = modules[1];
      const Graph = modules[2].default;
      const forceAtlas2 = modules[3]?.default;
      if (typeof Sigma !== "function" || typeof Graph !== "function" || (tier.iterations && typeof forceAtlas2?.assign !== "function") || !EdgeArrowProgram || !NodeCircleProgram) {
        throw new ViewError("dependency", "esm.sh modules did not expose the expected APIs");
      }

      const nodes = [...payload.nodes].sort((left, right) => compareIds(left.id, right.id));
      const edges = [...payload.edges].sort((left, right) => compareIds(left.id, right.id));
      const graph = new Graph({ multi: true, type: "directed" });
      const degree = new Map(nodes.map((node) => [node.id, 0]));
      for (const edge of edges) {
        degree.set(edge.from, degree.get(edge.from) + 1);
        degree.set(edge.to, degree.get(edge.to) + 1);
      }
      let maximumDegree = 1;
      for (const value of degree.values()) maximumDegree = Math.max(maximumDegree, value);
      const dense = nodes.length > 180;
      palette.overview = dense;
      const baseSize = nodes.length > 20000 ? 1.1 : nodes.length > 5000 ? 1.3 : nodes.length > 1000 ? 1.65 : 2.8;
      for (const node of nodes) {
        const position = stablePosition(node.id, nodes.length);
        const nodeDegree = degree.get(node.id);
        graph.addNode(nodeKey(node.id), {
          id: node.id,
          label: typeof node.label === "string" && node.label ? node.label : node.id,
          group: typeof node.group === "string" ? node.group : "",
          color: nodeColor(node.group),
          size: dense ? baseSize * (1 + 0.28 * Math.sqrt(nodeDegree / maximumDegree))
            : 3.5 + 5 * (nodeDegree / maximumDegree) ** 0.8,
          type: "circle",
          x: position.x,
          y: position.y,
        });
      }
      // Sigma's WebGL blend mode expects premultiplied channels. Let individual
      // threads show through, but reduce their weight as bundles get denser.
      function edgeInk(alpha, color = palette.thread) {
        const rgb = Object.values(hexToRgb(color)).map(channel => Math.round(channel * alpha));
        return `rgba(${rgb.join(",")},${alpha})`;
      }
      const bundled = dense && tier.mode === "forceatlas2" && edges.length < 6 * nodes.length;
      const opacity = Math.min(0.52, Math.max(0.035, (bundled ? 28 : 12) / Math.sqrt(edges.length || 1)));
      let edgeColor = edgeInk(opacity);
      let fadedEdge;
      const edgeSize = edges.length <= 150 ? 1.9 : bundled || edges.length <= 1500 ? 1.35 : 0.95;
      for (const edge of edges) {
        graph.addEdgeWithKey(edge.id, nodeKey(edge.from), nodeKey(edge.to), {
          label: typeof edge.label === "string" ? edge.label : "",
          color: edgeColor,
          size: edgeSize,
          type: "arrow",
        });
      }
      runtime.graph = graph;
      const groups = new Set(nodes.map(({ group }) => groupColors.has(group) ? group : "other"));
      const legend = document.getElementById("legend");
      legend.hidden = dense;
      if (groups.size > 1) {
        for (const group of [...groupColors.keys(), "other"]) {
          if (!groups.has(group)) continue;
          const item = document.createElement("span");
          item.style.setProperty("--color", nodeColor(group));
          item.textContent = group;
          legend.appendChild(item);
        }
      }

      const ids = graph.nodes().sort(compareIds);
      setLoading(tier.iterations ? `Computing ForceAtlas2 layout (${tier.iterations} iterations)…` : `Computing ${tier.mode} layout…`);
      await nextFrame();
      const layoutStarted = performance.now();
      let referenceSpan;
      try {
        if (tier.mode === "sunflower") {
          sunflowerLayout(graph, ids);
        } else if (tier.iterations) {
          forceAtlas2.assign(graph, { iterations: tier.iterations, settings: forceAtlasSettings(ids.length) });
        }
        for (const id of ids) {
          const attributes = graph.getNodeAttributes(id);
          if (!Number.isFinite(attributes.x) || !Number.isFinite(attributes.y)) {
            const fallback = stablePosition(id, ids.length);
            graph.mergeNodeAttributes(id, fallback);
          }
        }
        if (clusterMode && tier.iterations) {
          palette.clusters = layoutClusters(graph, ids, Graph, forceAtlas2);
        }
        referenceSpan = separateCollisions(graph, ids);
        runtime.stats.layoutMs = Math.round((performance.now() - layoutStarted) * 10) / 10;
      } catch (error) {
        throw new ViewError("layout", error instanceof Error ? error.message : String(error), error);
      }

      let selectedNode = null;
      let selectedEdge = null;
      let renderer = null;
      if (palette.clusters) {
        const { modules: communities, bridges, unassigned } = palette.clusters;
        Object.assign(runtime.stats, { communities: communities.length, bridges, unassigned });
        countsElement.append(` · ${communities.length} modules`);
        renderModuleLegend(legend, palette.clusters, members => {
          if (selectedNode || selectedEdge) clearSelection();
          focusModule(renderer, members);
        });
      }

      function updateInks() {
        if (palette.clusters) {
          palette.colors = moduleColors(palette.night);
          palette.threads = palette.colors.map(ink => edgeInk(dense ? 0.24 : 0.64, ink));
          edgeColor = edgeInk(dense ? 0.062 : 0.42, palette.muted);
        } else edgeColor = edgeInk(opacity);
        fadedEdge = edgeInk(opacity * 0.11);
        legend.querySelectorAll("span,button").forEach((item, i) => {
          const color = palette.clusters ? (item.tagName === "BUTTON" ? palette.colors[i] : palette.muted) : nodeColor(item.textContent);
          item.style.setProperty("--color", color);
        });
      }
      updateInks();
      function fitMarks() {
        const side = Math.min(graphContainer.clientWidth, graphContainer.clientHeight);
        const padding = Math.min(54, Math.floor(side * 0.07));
        palette.dotScale = Math.min(1, Math.max(1, side - 2 * padding) / referenceSpan);
        return padding;
      }

      function clearSelection() {
        selectedNode = null;
        selectedEdge = null;
        previewElement.classList.remove("visible");
        renderer.refresh();
      }

      // Straight arrows share the same hit target for parallel edges and no
      // target at all for a self-loop. Make each document reachable by name.
      function appendRelations(from, to) {
        const ids = graph.directedEdges(from, to).sort(compareIds);
        if (!ids.length) return;
        const heading = document.createElement("h3");
        heading.textContent = `${from === to ? "Self-loops" : "Relationships"} (${ids.length})`;
        const list = document.createElement("ul");
        list.className = "relationship-list";
        for (const id of ids) {
          const item = document.createElement("li");
          const label = document.createElement("button");
          label.type = "button";
          label.textContent = graph.getEdgeAttribute(id, "label") || "(untyped)";
          label.addEventListener("click", () => showEdge(id));
          if (id === selectedEdge) {
            item.className = "selected";
            label.setAttribute("aria-current", "true");
          }
          const path = document.createElement("span");
          path.className = "relationship-id";
          path.textContent = ` — ${id}`;
          item.append(label, path);
          list.appendChild(item);
        }
        previewContentElement.append(heading, list);
      }

      function openPreview(anchor, kind, color) {
        const point = renderer.graphToViewport(graph.getNodeAttributes(anchor));
        const { width, height } = renderer.getDimensions();
        const ends = selectedEdge ? graph.extremities(selectedEdge).map(key => renderer.graphToViewport(graph.getNodeAttributes(key))) : [point];
        // A dock shifts the center by 195px. Don't crop either end of an edge.
        const canDock = ends.every(p => Math.min(p.x, width - p.x) >= 220);
        const left = point.x > width / 2;
        previewElement.classList.toggle("docked", canDock);
        previewElement.classList.toggle("left", left);
        previewElement.classList.toggle("above", point.y > height / 2);
        // For a link spanning both margins, avoid covering its opposite end.
        const opposite = ends.find(p => (p.x > width / 2) !== left);
        previewElement.classList.toggle("below", !!opposite && opposite.y < height / 2);
        previewElement.style.setProperty("--color", color);
        document.getElementById("preview-kind").textContent = kind;
        previewElement.classList.add("visible");
        previewElement.scrollTop = 0;
        renderer.refresh();
      }

      function showNode(node) {
        selectedNode = node;
        selectedEdge = null;
        const { id, label, group } = graph.getNodeAttributes(node);
        previewTitleElement.textContent = label || id;
        renderDocument(ownContent(payload.contents.nodes, id), previewContentElement);
        appendRelations(node, node);
        const community = graph.getNodeAttribute(node, "community");
        const kind = group || "Entity";
        openPreview(node, community == null ? kind : `${moduleName(community)} · ${kind}`, palette.colors?.[community] || nodeColor(group));
      }

      function showEdge(edge) {
        selectedNode = null;
        selectedEdge = edge;
        const from = graph.source(edge);
        const to = graph.target(edge);
        previewTitleElement.textContent = `${graph.getNodeAttribute(from, "id")} → ${graph.getNodeAttribute(to, "id")}`;
        previewContentElement.replaceChildren();
        appendRelations(from, to);
        const heading = document.createElement("h3");
        heading.textContent = graph.getEdgeAttribute(edge, "label") || "Selected relationship";
        const content = document.createElement("div");
        renderDocument(ownContent(payload.contents.edges, edge), content);
        previewContentElement.append(heading, content);
        openPreview(from, "Relationship", palette.point);
      }

      closePreviewButton.addEventListener("click", clearSelection);

      setLoading("Starting Sigma renderer…");
      await nextFrame();
      try {
        renderer = new Sigma(graph, graphContainer, {
          stagePadding: fitMarks(),
          // Both label passes are drawn together on the labels canvas.
          renderLabels: false,
          defaultDrawNodeHover() {},
          renderEdgeLabels: false,
          defaultNodeType: "circle",
          nodeProgramClasses: { circle: NodeCircleProgram },
          defaultEdgeType: "arrow",
          edgeProgramClasses: { arrow: EdgeArrowProgram },
          defaultNodeColor: palette.muted,
          defaultEdgeColor: edgeColor,
          minEdgeThickness: 0.95,
          antiAliasingFeather: 0.8,
          minCameraRatio: 0.01,
          maxCameraRatio: 10,
          hideEdgesOnMove: true,
          hideLabelsOnMove: nodes.length > 5000,
          zIndex: true,
          enableEdgeEvents: true,
          nodeReducer(nodeId, data) {
            const color = palette.clusters ? palette.colors[data.community] || palette.muted
              : palette.overview ? palette.point : nodeColor(data.group);
            const result = { ...data, size: data.size * palette.dotScale, color };
            if (!selectedNode && !selectedEdge) return result;
            if (nodeId === selectedNode) return { ...result, color: palette.accent, zIndex: 3 };
            const related = selectedNode ? graph.areNeighbors(selectedNode, nodeId) : graph.hasExtremity(selectedEdge, nodeId);
            if (related) result.zIndex = 2;
            else result.color = dimColor(color, 0.16);
            return result;
          },
          edgeReducer(edgeId, data) {
            const result = { ...data, size: data.size * Math.sqrt(palette.dotScale), color: palette.threads?.[data.community] || edgeColor };
            if (selectedNode || selectedEdge) {
              const connected = selectedNode ? graph.hasExtremity(edgeId, selectedNode) : edgeId === selectedEdge;
              result.color = connected ? palette.point : fadedEdge;
              if (connected) result.size = 2.5;
              result.zIndex = connected ? 2 : 0;
            }
            return result;
          },
        });
        runtime.renderer = renderer;
        installGraphLabels(renderer, graph, () => ({ node: selectedNode, edge: selectedEdge }), runtime.stats, palette);
        renderer.on("resize", () => {
          const previous = palette.dotScale;
          const padding = fitMarks();
          if (padding !== renderer.getSetting("stagePadding")) renderer.setSetting("stagePadding", padding);
          else if (palette.dotScale !== previous) renderer.scheduleRefresh();
        });
        const camera = renderer.getCamera();
        // Reveal type colors only at detail scale; reindex on threshold
        // crossings, not on each animation frame.
        if (dense) camera.on("updated", () => {
          const overview = camera.ratio >= 0.5;
          if (overview === palette.overview) return;
          palette.overview = overview;
          if (!palette.clusters) legend.hidden = overview;
          renderer.scheduleRefresh();
        });
        document.getElementById("zoom-in").onclick = () => camera.animatedZoom();
        document.getElementById("zoom-out").onclick = () => camera.animatedUnzoom();
        document.getElementById("fit").onclick = () => camera.animatedReset();
        themeButton.onclick = () => {
          setTheme(!palette.night);
          updateInks();
          const active = selectedNode && graph.getNodeAttributes(selectedNode);
          previewElement.style.setProperty("--color", active ? palette.colors?.[active.community] || nodeColor(active.group) : palette.point);
          renderer.refresh();
        };
        graphContainer.dataset.engine = "sigma";
        renderer.on("clickNode", ({ node }) => showNode(node));
        renderer.on("clickEdge", ({ edge }) => showEdge(edge));
        renderer.on("clickStage", clearSelection);
        await withTimeout(new Promise((resolve) => {
          const afterRender = () => {
            renderer.off("afterRender", afterRender);
            resolve();
          };
          renderer.on("afterRender", afterRender);
          renderer.refresh();
        }), 15000, "render", "Sigma did not complete its first frame within 15 seconds");
      } catch (error) {
        if (error instanceof ViewError) throw error;
        throw new ViewError("render", error instanceof Error ? error.message : String(error), error);
      }

      runtime.stats.overlapPairs = screenOverlaps(graph, renderer);
    }

    (async () => {
      try {
        const payload = validatePayload(decodePayload());
        runtime.stats.nodes = payload.nodes.length;
        runtime.stats.edges = payload.edges.length;
        runtime.stats.skippedEdges = Number(payload.meta.edges.skipped) || 0;
        runtime.stats.partial = Boolean(payload.meta.partial);
        branchElement.textContent = String(payload.meta.branch || "unknown");
        branchElement.title = branchElement.textContent;
        badgeElement.textContent = String(payload.meta.badge || "local");
        const { nodes, edges, partial } = payload.meta;
        const total = (value) => {
          const number = document.createElement("strong");
          number.textContent = value.toLocaleString("en-US");
          return number;
        };
        countsElement.append(total(nodes.rendered), " nodes", total(edges.rendered), " edges");
        if (nodes.skipped || edges.skipped) countsElement.append(` · ${partial ? "partial · " : ""}${nodes.skipped + edges.skipped} skipped`);
        countsElement.title = `Nodes: ${nodes.scanned} scanned / ${nodes.skipped} skipped. Edges: ${edges.scanned} scanned / ${edges.skipped} skipped (${edges.dangling} dangling, ${edges.limited} limited).`;
        if (!supportsWebGL()) throw new ViewError("webgl", "WebGL is unavailable; Sigma requires WebGL");

        setLoading("Loading pinned Sigma dependencies from esm.sh…");
        const tier = layoutTier(payload.nodes.length, payload.edges.length);
        let modules;
        try {
          modules = await withTimeout(Promise.all([
            import("https://esm.sh/sigma@3.0.3?target=es2020"),
            import("https://esm.sh/sigma@3.0.3/rendering?target=es2020"),
            import("https://esm.sh/graphology@0.25.4?target=es2020"),
            tier.iterations ? import("https://esm.sh/graphology-layout-forceatlas2@0.10.1?target=es2020") : null,
          ]), 30000, "dependency", "esm.sh dependency loading timed out after 30 seconds");
        } catch (error) {
          if (error instanceof ViewError) throw error;
          throw new ViewError("dependency", error instanceof Error ? error.message : String(error), error);
        }

        await buildView(payload, modules, tier);
        statusElement.hidden = true;
        const layoutName = { forceatlas2: "ForceAtlas2", sunflower: "Sunflower", stable: "Stable" }[tier.mode];
        layoutStatusElement.textContent = palette.clusters ? `Louvain  /  ${palette.clusters.bridges.toLocaleString("en-US")} cross-module edges` : `${layoutName}  /  ${runtime.stats.layoutMs} ms`;
        layoutStatusElement.title = `${runtime.stats.overlapPairs} overlapping node pairs at first frame`;
        runtime.renderer.scheduleRender();
        resolveReady(api);
      } catch (error) {
        const normalized = error instanceof ViewError ? error : new ViewError("render", error instanceof Error ? error.message : String(error), error);
        showError(normalized);
        rejectReady(normalized);
      }
    })();
  </script>
</body>
</html>
HTML_BODY

chmod 600 "$HTML_STAGE"
mv -f -- "$HTML_STAGE" "$OUTPUT"
HTML_STAGE=""
FINALIZED=true

echo "图谱已生成: $OUTPUT"
cat "$TMP_ROOT/stats"

if [ "$OPEN_BROWSER" = true ]; then
  if [ "$(uname)" = "Darwin" ]; then
    open "$OUTPUT"
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$OUTPUT"
  else
    echo "请手动打开: $OUTPUT"
  fi
fi
