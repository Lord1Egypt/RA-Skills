---
name: move-cache-to
description: 生成 WorkBuddy 缓存迁移批处理脚本。当用户要把 WorkBuddy 在 C 盘的大体积缓存/组件迁移到其他磁盘、释放 C 盘空间、用目录联接(Junction)保持原路径不变，或提到“缓存迁移”“move cache”“迁移到其他盘”时使用。生成的脚本在运行时询问目标盘符，备份统一放到 %USERPROFILE%\.workbuddy_old。
---

# Move Cache To — WorkBuddy 缓存迁移脚本生成器

## 何时使用

- 用户说「把 WorkBuddy 缓存迁到 D 盘 / E 盘」「C 盘满了，迁移缓存」「WorkBuddy 缓存迁移到其他盘」
- 用户需要一个可双击运行的 `.bat`，把 `.workbuddy` 下的大目录搬到别的盘而**不影响 WorkBuddy 功能**
- 用户要用目录联接（Junction）保留原路径

## 执行流程

1. 运行生成器：

   ```bash
   python scripts/generate_move_cache_bat.py --output "WorkBuddy缓存迁移.bat"
   ```

   - `--output` 可省略，默认输出到当前目录的 `WorkBuddy缓存迁移.bat`。
   - 输出文件固定为 **GBK 编码**（中文 Windows cmd 可直接双击运行）。

2. 把生成的 `.bat` 交给用户，提示：
   - 双击运行后，先**输入目标盘符**（例如 `D`），脚本会校验盘符是否存在，且不能是 C 盘。
   - 建议先完全退出 WorkBuddy；脚本也会提供“自动关闭 WorkBuddy”选项。
   - 完成后先启动 WorkBuddy 验证，再决定是否删除备份。

3. 如果用户只是想**检查迁移结果**，不要运行生成器，直接核查：
   - 原路径是否为 Junction、是否指向目标盘的 `WorkBuddyCache`
   - `%USERPROFILE%\.workbuddy_old\legacy` 是否存放了旧备份

## 生成的脚本具备的行为

- 运行时询问目标盘符，数据复制到 `<盘符>:\WorkBuddyCache`
- 检测 WorkBuddy 进程：可选择「我已退出 / 自动关闭 / 取消」
- 逐项显示 `复制 → 备份 → 建立联接` 三步提示
- 使用 `robocopy` 复制，`mklink /J` 建立目录联接，`fsutil` 验证；失败自动回滚
- 备份统一放在 `%USERPROFILE%\.workbuddy_old`，旧版 `*_wb_bak_*` 自动归入 `.workbuddy_old\legacy`
- 脚本注释中写有完整备份路径清单
- 结束显示汇总，并询问是否删除整个备份目录；最后有完成提示并等待按键

## 关键约束

- **不要**把生成的 `.bat` 改成 UTF-8，也不要加 `chcp 65001`；中文 Windows 下应使用 GBK 编码。
- **不要**在 `IF (...)` 代码块的 `echo` 里使用 ASCII 括号 `(` `)`，会提前结束代码块。
- 备份中保留配置、记忆、数据库等文件不迁移；只移动大体积缓存/组件目录。
- 删除 `.workbuddy_old` 不可撤销；必须由用户明确确认后才执行。

详细路径映射与排错见 `references/migration-notes.md`。
