#!/usr/bin/env bash
# env_setup.sh — web-use 浏览器能力的环境自检（默认只读；--install 才按需安装）
#
# 探测可用解释器、依赖及浏览器。默认只检查，安装需要显式 --install。
# 安装源为下方 PIP_MIRROR 与 PW_HOST，请先根据部署环境核对访问权限。
# 用法：
#   bash env_setup.sh                  # 只自检（默认，不装任何东西）
#   bash env_setup.sh --check          # 同上（兼容旧用法）
#   bash env_setup.sh --install        # 显式安装缺失依赖/浏览器（幂等，可反复跑）
#   bash env_setup.sh --json           # 只读自检 + 输出 JSON（给脚本消费）
#   bash env_setup.sh --install --force-chromium   # 即使有系统 Chrome 也下载镜像 Chromium
#
# 退出码：0 = 可用；1 = 需人工处理
set -uo pipefail

PIP_MIRROR="https://pypi.tuna.tsinghua.edu.cn/simple"
PW_HOST="https://cdn.npmmirror.com/binaries/playwright"
MANAGED_PY_GLOB="$HOME/.workbuddy/binaries/python/envs/*/bin/python"
PW_CACHE="$HOME/.cache/ms-playwright"
MIN_MEM_MB=700

CHECK_ONLY=0
INSTALL=0
JSON_OUT=0
FORCE_CHROMIUM=0
for a in "$@"; do
  case "$a" in
    --check) CHECK_ONLY=1 ;;
    --install) INSTALL=1 ;;
    --json) JSON_OUT=1 ;;
    --force-chromium) FORCE_CHROMIUM=1 ;;
    -h|--help) sed -n '2,26p' "$0"; exit 0 ;;
  esac
done

# ---------------------------------------------------------------------------
# 输出辅助
# ---------------------------------------------------------------------------
if [ "$JSON_OUT" = "0" ]; then
  hr() { printf '%s\n' "----------------------------------------------------------------"; }
  say() { printf '  %s\n' "$*"; }
  ok()  { printf '  [ OK ] %s\n' "$*"; }
  bad() { printf '  [FAIL] %s\n' "$*"; }
  warn(){ printf '  [WARN] %s\n' "$*"; }
else
  hr() { :; }; say() { :; }; ok() { :; }; bad() { :; }; warn() { :; }
fi

# ---------------------------------------------------------------------------
# 1. 选解释器：逐个探测，找"依赖最全"的那个
# ---------------------------------------------------------------------------
PROBE_DEPS='import sys
mods = {}
for m in ("requests", "lxml", "lxml.html", "cssselect", "bs4", "playwright"):
    try:
        __import__(m)
        mods[m] = True
        if m == "playwright":
            from playwright.sync_api import BrowserContext
            mods[m] = hasattr(BrowserContext, "route_web_socket")
    except ImportError:
        mods[m] = False
need = ["requests", "lxml.html", "cssselect", "bs4", "playwright"]
have = sum(1 for k in need if mods.get(k))
print("%d|%s" % (have, ",".join("%s=%s" % (k, int(bool(mods.get(k)))) for k in need)))'

CANDIDATE_PY=()
# 托管 venv：glob 展开，可能命中 0 个、1 个或多个（多环境并存）。
# 未命中时 glob 原样展开成含 '*' 的字面串，被下面的 [ -x ] 挡掉，无需 nullglob。
for _mp in $MANAGED_PY_GLOB; do
  [ -x "$_mp" ] && CANDIDATE_PY+=("$_mp")
done
command -v python3 >/dev/null 2>&1 && CANDIDATE_PY+=("$(command -v python3)")
[ -x /usr/bin/python3 ] && CANDIDATE_PY+=("/usr/bin/python3")

BEST_PY=""
BEST_SCORE=-1
BEST_DETAIL=""
PY_REPORT=""
seen=""
for py in "${CANDIDATE_PY[@]}"; do
  case " $seen " in *" $py "*) continue ;; esac
  seen="$seen $py"
  [ -x "$py" ] || continue
  out=$("$py" -c "$PROBE_DEPS" 2>/dev/null) || continue
  score="${out%%|*}"
  detail="${out#*|}"
  ver=$("$py" -c 'import sys;print("%d.%d.%d"%sys.version_info[:3])' 2>/dev/null)
  PY_REPORT="$PY_REPORT$py (Python $ver) 依赖 $score/5 [$detail];"
  if [ "$score" -gt "$BEST_SCORE" ]; then
    BEST_SCORE="$score"; BEST_PY="$py"; BEST_DETAIL="$detail"
  fi
done

hr
say "web-use 环境自检  (v1.0)"
hr
say "解释器探测："
if [ -n "$PY_REPORT" ]; then
  IFS=';' read -ra _arr <<< "$PY_REPORT"
  for line in "${_arr[@]}"; do [ -n "$line" ] && say "  - $line"; done
fi
if [ -z "$BEST_PY" ]; then
  bad "找不到可用的 python3"
  exit 1
fi
if [ "$BEST_SCORE" -eq 5 ]; then
  ok "推荐解释器：$BEST_PY（5/5 依赖齐全）"
else
  warn "推荐解释器：$BEST_PY（仅 $BEST_SCORE/5 依赖，需补齐）"
fi
RECOMMENDED_PY="$BEST_PY"
PIP_BIN="$(dirname "$BEST_PY")/pip"
[ -x "$PIP_BIN" ] || PIP_BIN="$BEST_PY -m pip"

# ---------------------------------------------------------------------------
# 2. 依赖检查
# ---------------------------------------------------------------------------
hr
say "Python 依赖："
need_pkgs() {
  case "$1" in
    requests) echo "requests" ;;
    lxml.html) echo "lxml" ;;
    cssselect) echo "cssselect" ;;
    bs4) echo "beautifulsoup4" ;;
    playwright) echo "playwright" ;;
    *) echo "" ;;
  esac
}
MISSING=""
IFS=',' read -ra deps <<< "$BEST_DETAIL"
for d in "${deps[@]}"; do
  mod="${d%%=*}"; has="${d##*=}"
  if [ "$has" = "1" ]; then
    ok "$mod"
  else
    bad "$mod 未安装"
    pkg=$(need_pkgs "$mod")
    [ -n "$pkg" ] && MISSING="$MISSING $pkg"
  fi
done

REQ_FILE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/requirements.txt"
if [ -n "$MISSING" ] && [ "$INSTALL" = "1" ] && [ "$CHECK_ONLY" = "0" ]; then
  hr
  say "安装缺失依赖（显式 --install；走清华源，官方源在本环境实测超时）："
  if [ -f "$REQ_FILE" ]; then
    say "  $PIP_BIN install -i $PIP_MIRROR -r $REQ_FILE"
    if $PIP_BIN install -q -i "$PIP_MIRROR" -r "$REQ_FILE"; then
      ok "依赖安装完成"
      out=$("$BEST_PY" -c "$PROBE_DEPS" 2>/dev/null)
      BEST_SCORE="${out%%|*}"; BEST_DETAIL="${out#*|}"
    else
      bad "依赖安装失败，请检查网络或手动安装（requirements.txt 在技能根目录）"
    fi
  else
    say "  $PIP_BIN install -i $PIP_MIRROR$MISSING"
    if $PIP_BIN install -q -i "$PIP_MIRROR" $MISSING; then
      ok "依赖安装完成"
      out=$("$BEST_PY" -c "$PROBE_DEPS" 2>/dev/null)
      BEST_SCORE="${out%%|*}"; BEST_DETAIL="${out#*|}"
    else
      bad "依赖安装失败，请检查网络或手动安装"
    fi
  fi
elif [ -n "$MISSING" ]; then
  warn "未加 --install，不安装依赖。确认后手动执行："
  say "  $PIP_BIN install -i $PIP_MIRROR$MISSING"
fi

# ---------------------------------------------------------------------------
# 3. 浏览器通道
# ---------------------------------------------------------------------------
hr
say "浏览器通道："
CHROME_BIN=""
CHROME_VER=""
for c in /usr/bin/google-chrome /usr/bin/google-chrome-stable /usr/bin/chromium \
         /usr/bin/chromium-browser /usr/bin/qaxbrowser-safe /opt/google/chrome/chrome; do
  if [ -x "$c" ]; then
    CHROME_BIN="$c"
    CHROME_VER=$("$c" --version 2>/dev/null | grep -oE '[0-9]+(\.[0-9]+){1,3}' | head -1)
    break
  fi
done
if [ -n "$CHROME_BIN" ]; then
  ok "通道1 系统 Chrome：$CHROME_BIN (${CHROME_VER:-版本未知})  ← 首选，零下载"
else
  warn "通道1 系统 Chrome：未找到"
fi

BUNDLED=""
if [ -d "$PW_CACHE" ]; then
  for d in "$PW_CACHE"/chromium*; do
    [ -d "$d" ] && BUNDLED="$BUNDLED $(basename "$d")"
  done
fi
if [ -n "$BUNDLED" ]; then
  ok "通道2 镜像 Chromium：$BUNDLED"
else
  warn "通道2 镜像 Chromium：未下载"
  if [ "$INSTALL" = "1" ] && [ "$CHECK_ONLY" = "0" ] && { [ -z "$CHROME_BIN" ] || [ "$FORCE_CHROMIUM" = "1" ]; }; then
    say "  下载中（走 npmmirror 镜像；cdn.playwright.dev 在本环境实测 0 B/s）..."
    if PLAYWRIGHT_DOWNLOAD_HOST="$PW_HOST" "$BEST_PY" -m playwright install chromium-headless-shell 2>&1 | tail -3; then
      ok "镜像 Chromium 下载完成"
      BUNDLED="chromium-headless-shell"
    else
      bad "下载失败。若有系统 Chrome 可忽略此项"
    fi
  elif [ -z "$CHROME_BIN" ]; then
    bad "无任何可用浏览器！未加 --install，不下载。确认后手动执行："
    say "  PLAYWRIGHT_DOWNLOAD_HOST=$PW_HOST $BEST_PY -m playwright install chromium-headless-shell"
  fi
fi

# playwright 驱动实测（只有 playwright 装好才测）
if "$BEST_PY" -c "import playwright" 2>/dev/null && [ -n "${CHROME_BIN}${BUNDLED}" ]; then
  SMOKE=$("$BEST_PY" - "$CHROME_BIN" <<'PYEOF' 2>&1
import sys
chrome = sys.argv[1] if len(sys.argv) > 1 else ""
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("NO_PLAYWRIGHT"); sys.exit(0)
args = ["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
with sync_playwright() as p:
    kw = {"headless": True, "args": args}
    if chrome:
        kw["executable_path"] = chrome
    try:
        b = p.chromium.launch(**kw)
        pg = b.new_page()
        pg.goto("data:text/html,<b id=x>env-ok</b>")
        r = pg.inner_text("#x")
        b.close()
        print("DRIVE_OK:" + r)
    except Exception as e:
        print("DRIVE_FAIL:" + type(e).__name__ + ":" + str(e)[:120])
PYEOF
)
  case "$SMOKE" in
    *DRIVE_OK:env-ok*) ok "playwright 驱动实测：成功（data: URL，未联网）" ;;
    *NO_PLAYWRIGHT*)   warn "playwright 未装，跳过驱动实测" ;;
    *)                 bad "playwright 驱动实测失败：$(echo "$SMOKE" | tail -1)" ;;
  esac
fi

# ---------------------------------------------------------------------------
# 4. 资源
# ---------------------------------------------------------------------------
hr
say "资源："
MEM_AVAIL=$(awk '/MemAvailable/{printf "%d", $2/1024}' /proc/meminfo 2>/dev/null || echo "-1")
if [ "$MEM_AVAIL" -ge 0 ] 2>/dev/null; then
  if [ "$MEM_AVAIL" -lt "$MIN_MEM_MB" ]; then
    bad "可用内存 ${MEM_AVAIL}MB < ${MIN_MEM_MB}MB —— 启动 Chrome 可能 OOM 或卡死桌面"
    say "  处理：关闭部分程序；或改用 C1/C2 通道（不需要浏览器）"
  else
    ok "可用内存 ${MEM_AVAIL}MB（单 Chrome 实例约占 200-400MB）"
  fi
fi
DISK_AVAIL=$(df -Pm "$HOME" 2>/dev/null | awk 'NR==2{print $4}')
[ -n "$DISK_AVAIL" ] && ok "磁盘可用 ${DISK_AVAIL}MB（镜像 Chromium 需约 300MB）"

# ---------------------------------------------------------------------------
# 5. skill 自身完整性
# ---------------------------------------------------------------------------
hr
say "skill 脚本完整性："
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for f in web_client.py xlsx_lite.py export_state.py html_extract.py har_guard.py \
         browser_engine.py browser_inventory.py browser_ctl.py browser_fetch.py \
         probe_site.py scaffold_export.py dom_snapshot.js; do
  if [ -f "$SKILL_DIR/$f" ]; then
    ok "$f"
  else
    if [ "$f" = "probe_site.py" ]; then
      warn "$f 不存在（P1 阶段产出，尚未实施）"
    else
      bad "$f 缺失（skill 安装不完整）"
    fi
  fi
done

# ---------------------------------------------------------------------------
# 6. 结论
# ---------------------------------------------------------------------------
hr
USABLE=1
[ "$BEST_SCORE" -lt 5 ] && USABLE=0
[ -z "${CHROME_BIN}${BUNDLED}" ] && USABLE=0
if [ "$USABLE" = "1" ]; then
  ok "结论：环境就绪，可以开始浏览器自动化"
else
  bad "结论：环境未就绪，请先修复上述 FAIL 项"
fi
hr
say "推荐解释器绝对路径（定时任务必须用它，禁止裸 python3）："
say "  RECOMMENDED_PYTHON=$RECOMMENDED_PY"
say "另有系统 python3（存量脚本可能在用，改依赖前先确认）："
say "  /usr/bin/python3"
hr

if [ "$JSON_OUT" = "1" ]; then
  cat <<JSONEOF
{
  "recommended_python": "$RECOMMENDED_PY",
  "python_version": "$("$RECOMMENDED_PY" -c 'import sys;print("%d.%d.%d"%sys.version_info[:3])' 2>/dev/null)",
  "deps_score": $BEST_SCORE,
  "deps": "$BEST_DETAIL",
  "missing_packages": "$(echo $MISSING | tr ' ' ',')",
  "pip_mirror": "$PIP_MIRROR",
  "playwright_download_host": "$PW_HOST",
  "system_chrome": {"path": "$CHROME_BIN", "version": "$CHROME_VER"},
  "bundled_chromium": "$(echo $BUNDLED | xargs)",
  "mem_available_mb": $MEM_AVAIL,
  "disk_available_mb": ${DISK_AVAIL:--1},
  "usable": $([ "$USABLE" = "1" ] && echo true || echo false)
}
JSONEOF
fi

exit $([ "$USABLE" = "1" ] && echo 0 || echo 1)
