# 文件检索：ripgrep（rg）

> 触发：B/C/D/E 模式需要定位代码、配置、日志行。
> 先用 `rg` 拿命中位置，再用 `read_file` 读命中行附近——**未定位前不整文件读取**。

## 为什么是 rg

- 默认遵守 `.gitignore`、跳过二进制、跳过隐藏目录 → 输出天然干净，省 token。
- `-l` 只给文件，`-c` 只给计数，`-n` 才给行号与文本：按需选最轻的输出。

## 命令卡（按输出体积从小到大）

| 要什么 | 命令 | 输出 |
|---|---|---|
| 哪些文件命中 | `rg -l 'PATTERN'` | 每行一个路径 |
| 每个文件命中几处 | `rg -c -m 20 'PATTERN'` | `path:count` |
| 命中行（标准姿势） | `rg -n --no-heading 'PATTERN'` | `path:line:text` |
| 带上下文 | `rg -n -C 2 'PATTERN' src/` | 命中行前后各 2 行 |
| 按扩展名 / 排除目录 | `rg -n -g '*.py' -g '!tests/' 'PATTERN'` | 同上 |
| 按语言类型 | `rg -n -t py 'PATTERN'` | 同上 |
| 枚举文件 | `rg --files -g '*.md'` | 路径列表 |
| 字面量（不走正则） | `rg -nF 'a.b(c)'` | 命中行 |
| 多模式任一 | `rg -n -e 'foo' -e 'bar'` | 命中行 |
| 隐藏目录也要 | `rg -n --hidden --no-ignore 'PATTERN'` | 命中行（慎用，输出量大） |

## Token 纪律

1. **定位三步**：`rg -l` 定范围 → 命中文件 ≤3 个再 `rg -n` → 命中行 ≤20 行再 `read_file` 局部读。
2. **每文件限流**：`-m 3`（`-m` 是每个文件的命中上限，不是总数）。
3. **命中量失控就收窄条件**（`-g` / `-t` / 更精确模式），不要先 `--stats` 再全量读。
4. **计数能回答的问题不用 `-n`**：问「几处」用 `-c`，问「哪些文件」用 `-l`。
5. **未命中就是结论**（退出码 1）：换关键词或换目录，不要对同一条命令重试或退回全文搜索。

## 退出码

| 码 | 含义 | 处理 |
|:-:|---|---|
| 0 | 有命中 | 继续 |
| 1 | 无命中 | 结论：不存在；改关键词/目录后再搜 |
| 2 | 参数或 IO 错误 | 修正命令 |

## 无 rg 时（按序降级）

1. 宿主自带检索工具（多数宿主就是 ripgrep 内核，等价于 `grep` / `glob` 类工具）。
2. `git grep -n 'PATTERN'`（只看已跟踪文件）。
3. POSIX：`grep -rn 'PATTERN' .`；PowerShell：`Select-String -Pattern 'PATTERN' -Path *.py -List`。

## 平台注意

- PowerShell 下用**单引号**包模式，避免 `$`、反引号被 shell 先行展开；模式含中文或 `+` 时改写 `.py` 脚本执行（见 [`windows-powershell.md`](windows-powershell.md) 陷阱 3）。
- 中文命中显示乱码多为控制台编码问题，命中本身有效（陷阱 2）：用 `read_file` 复核，**不要**据此转码重写文件。
- 外部资料检索不属于本文件范围，见 [`search.md`](search.md)。
