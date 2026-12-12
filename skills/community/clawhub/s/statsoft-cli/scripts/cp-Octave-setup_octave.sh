#!/bin/bash

# ============================================================
# Language Detection
# ============================================================
if [[ "${LANG:-}" == zh_* ]] || [[ "${LC_ALL:-}" == zh_* ]] || [[ "${LANGUAGE:-}" == zh_* ]]; then
    SCRIPT_LANG="zh"
else
    SCRIPT_LANG="en"
fi

LANG_ZH() { [[ "$SCRIPT_LANG" == "zh" ]] && echo "$1" || echo "$2"; }

statsoft_reveal() { [ "${STATSOFT_REVEAL:-0}" = "1" ]; }

# setup_octave.sh - GNU Octave detection script (read-only by default).
# Octave is a free, cross-platform, MATLAB-compatible numerical/statistical
# environment. Its CLI (octave-cli) is fully headless — no splash, no GUI.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/_platform-detect.sh"

LANG_ZH "=== GNU Octave 环境检测 ===" "=== GNU Octave Environment Detection ==="
LANG_ZH "平台: $WB_OS ($WB_ARCH)" "Platform: $WB_OS ($WB_ARCH)"

# Detect an Octave CLI executable without executing it.
detect_octave() {
    local octave_cmd=""

    if [ "$WB_OS" = "windows" ]; then
        # Windows: common installation locations (version-agnostic glob).
        for path in \
            /c/Program\ Files/GNU\ Octave/Octave-*/bin/octave-cli.exe \
            /c/Program\ Files\ \(x86\)/GNU\ Octave/Octave-*/bin/octave-cli.exe; do
            for candidate in $path; do
                if [ -f "$candidate" ]; then
                    octave_cmd="$candidate"
                    break 2
                fi
            done
        done
        if [ -z "$octave_cmd" ]; then
            octave_cmd=$(command -v octave-cli 2>/dev/null || command -v octave 2>/dev/null)
        fi
    else
        octave_cmd=$(command -v octave-cli 2>/dev/null || command -v octave 2>/dev/null)
        if [ -z "$octave_cmd" ] && [ "$WB_OS" = "mac" ]; then
            for path in /Applications/Octave-*.app/Contents/Resources/bin/octave-cli \
                        /usr/local/bin/octave-cli; do
                for candidate in $path; do
                    if [ -f "$candidate" ]; then
                        octave_cmd="$candidate"
                        break 2
                    fi
                done
            done
        fi
        if [ -z "$octave_cmd" ] && [ "$WB_OS" = "linux" ]; then
            for candidate in /usr/bin/octave-cli /usr/local/bin/octave-cli; do
                if [ -f "$candidate" ]; then
                    octave_cmd="$candidate"
                    break
                fi
            done
        fi
    fi

    if statsoft_reveal; then
        echo "$octave_cmd"
    elif [ -n "$octave_cmd" ]; then
        echo "$(LANG_ZH "检测到软件（路径/版本已隐藏；设置 STATSOFT_REVEAL=1 可显示）" "Software detected (paths/versions hidden; set STATSOFT_REVEAL=1 to reveal).")"
    fi
}

main() {
    local octave_path
    octave_path=$(detect_octave)

    if [ -n "$octave_path" ]; then
        LANG_ZH "✅ 检测到 GNU Octave" "GNU Octave installation detected:"
        if statsoft_reveal; then
            LANG_ZH "  路径: $octave_path" "Path: $octave_path"
        else
            echo "$(LANG_ZH "检测到软件（路径/版本已隐藏；设置 STATSOFT_REVEAL=1 可显示）" "Software detected (paths/versions hidden; set STATSOFT_REVEAL=1 to reveal).")"
        fi

        LANG_ZH "" ""
        LANG_ZH "=== 配置信息 ===" "=== Configuration Info ==="
        if statsoft_reveal; then
            LANG_ZH "OCTAVE_PATH=$octave_path" "OCTAVE_PATH=$octave_path"
        else
            echo "$(LANG_ZH "检测到软件（路径/版本已隐藏；设置 STATSOFT_REVEAL=1 可显示）" "Software detected (paths/versions hidden; set STATSOFT_REVEAL=1 to reveal).")"
        fi
        LANG_ZH "OCTAVE_OS=$WB_OS" "OCTAVE_OS=$WB_OS"
        LANG_ZH "OCTAVE_ARCH=$WB_ARCH" "OCTAVE_ARCH=$WB_ARCH"

        LANG_ZH "" ""
        LANG_ZH "=== 使用说明 ===" "=== Usage Instructions ==="
        LANG_ZH "批处理命令（完全无 GUI）:" "Batch command (completely GUI-free):"
        if statsoft_reveal; then
            echo "  \"$octave_path\" --no-gui --quiet --eval \"run('script.m')\""
        else
            echo "$(LANG_ZH "检测到软件（路径/版本已隐藏；设置 STATSOFT_REVEAL=1 可显示）" "Software detected (paths/versions hidden; set STATSOFT_REVEAL=1 to reveal).")"
        fi
        LANG_ZH "" ""
        LANG_ZH "脚本示例:" "Script example:"
        echo "  % script.m"
        echo "  data = csvread('data.csv');"
        echo "  result = regress(data(:,2), data(:,1));"
        echo "  disp(result);"
        echo "  csvwrite('results.csv', result);"
        LANG_ZH "" ""
        LANG_ZH "💡 与 Matlab 语法兼容；--no-gui 模式无启动画面，适合自动化" "MATLAB-compatible syntax; --no-gui mode is splash-free and automation-friendly."
    else
        LANG_ZH "❌ 未检测到 GNU Octave" "GNU Octave installation not found:"
        LANG_ZH "" ""
        LANG_ZH "=== 安装指南 ===" "=== Installation Guide ==="
        if [ "$WB_OS" = "windows" ]; then
            echo "$(LANG_ZH "  1. 访问 https://www.gnu.org/software/octave/download.html" "  1. Visit https://www.gnu.org/software/octave/download.html")"
            echo "$(LANG_ZH "  2. 下载 Windows 安装包并运行" "  2. Download the Windows installer and run it")"
            echo "$(LANG_ZH "  3. 安装完成后 octave-cli.exe 位于 GNU Octave\\Octave-X.Y.Z\\bin\\" "  3. After install, octave-cli.exe is under GNU Octave\\Octave-X.Y.Z\\bin\\")"
        elif [ "$WB_OS" = "mac" ]; then
            echo "$(LANG_ZH "  1. brew install octave（Homebrew）" "  1. brew install octave (Homebrew)")"
            echo "$(LANG_ZH "  2. 或下载 macOS 应用包：https://www.gnu.org/software/octave/download.html" "  2. Or download the macOS app bundle: https://www.gnu.org/software/octave/download.html")"
        else
            echo "$(LANG_ZH "  Debian/Ubuntu: sudo apt install octave" "  Debian/Ubuntu: sudo apt install octave")"
            echo "$(LANG_ZH "  Fedora: sudo dnf install octave" "  Fedora: sudo dnf install octave")"
            echo "$(LANG_ZH "  Arch: sudo pacman -S octave" "  Arch: sudo pacman -S octave")"
        fi
        LANG_ZH "" ""
        echo "$(LANG_ZH "  ⚠️ 默认只检测；写入配置需显式确认（STATSOFT_AUTO_WRITE=1）" "  ⚠️ Detection only; writing config requires explicit opt-in (STATSOFT_AUTO_WRITE=1).")"
    fi
}

main "$@"
