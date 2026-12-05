# 首次体验：开窗即成品，体检看得懂

Lite 没有要改的配置，也无需 Agent。`./bin/hkw install` 已经做完了，这一页只讲怎么读它的结果。

## 第一个窗口就是成品

`./bin/hkw install` 会部署主题与生态色、写入 `~/.zshrc`，最后自己跑一遍 doctor。装完开一个新的 iTerm2 窗口：提示符、配色、图标、`ls` 颜色全都在。

坑：装之前就开着的窗口还是旧 shell，必须开新窗口；已有 `~/.zshrc` 时不要重跑 install。

## 把 `--status` 当键值仪表盘读

纯只读，觉得哪里不对就跑：`./bin/hkw doctor --status`

```
theme      ember（已钉住）
auto       开（跟随系统深浅色）
node       fnm
optical    operator @ compact（pinned）   # 免费版显示 —（付费档）
scene      daily（pinned）                # 免费版显示 —（付费档）
semantic   14 条规则 · 产品 3 · SH=best editor
visual     100/100 · 色板全部达标         # 仅当 config/themes/_audit.py 存在
reload     装了 Ghostty，当前没在跑
```

是 7 到 8 行，不是 6 行：`visual` 只在 `config/themes/_audit.py` 存在时才出现。值全部读自磁盘，出现 `—（尚未部署）` 的那一行才需要动手。

坑：`--status` 打完仪表盘就退出，`--status --profile` 会静默跳过语法检查。

## `--profile` 只做语法检查，不执行配置

跑 `./bin/hkw doctor --profile` 会对 `~/.zshrc` 做静态 `zsh -n` 语法检查。它不 source 文件、不运行插件、不测运行时，也不执行有副作用的行。

## 三条验收命令

- `./bin/hkw doctor --status` —— 不再有 `—（尚未部署）` 的行。
- `./bin/hkw doctor --profile` —— 语法检查通过，且没有执行配置。
- `./bin/hkw theme preview ember` —— 能渲染出整块假终端。坑：主题名必须是 `theme list` 里的 slug，预览不会真正切换主题。
