# WorkBuddy 缓存迁移说明

## 迁移内容（源 → 目标）

数据在运行时由用户选择的盘符 `<DRIVE>` 决定，根目录为 `<DRIVE>:\WorkBuddyCache`。

| 源目录 | 目标目录 | 备份目录（位于 `%USERPROFILE%\.workbuddy_old`） |
|---|---|---|
| `%USERPROFILE%\.workbuddy\binaries` | `<DRIVE>:\WorkBuddyCache\wb\binaries` | `binaries` |
| `%USERPROFILE%\.workbuddy\plugins` | `<DRIVE>:\WorkBuddyCache\wb\plugins` | `plugins` |
| `%USERPROFILE%\.workbuddy\connectors-marketplace-sources` | `<DRIVE>:\WorkBuddyCache\wb\connectors-marketplace-sources` | `connectors-marketplace-sources` |
| `%USERPROFILE%\.workbuddy\app` | `<DRIVE>:\WorkBuddyCache\wb\app` | `app` |
| `%USERPROFILE%\.workbuddy\external-packages` | `<DRIVE>:\WorkBuddyCache\wb\external-packages` | `external-packages` |
| `%USERPROFILE%\.workbuddy\cache` | `<DRIVE>:\WorkBuddyCache\wb\cache` | `cache` |
| `%USERPROFILE%\.workbuddy\logs` | `<DRIVE>:\WorkBuddyCache\wb\logs` | `logs` |
| `%USERPROFILE%\.workbuddy\traces` | `<DRIVE>:\WorkBuddyCache\wb\traces` | `traces` |
| `%USERPROFILE%\.cache\babeldoc` | `<DRIVE>:\WorkBuddyCache\cache\babeldoc` | `cache_babeldoc` |

旧版脚本生成的 `*_wb_bak_*` 目录会被移动到 `%USERPROFILE%\.workbuddy_old\legacy`。

## 为什么用目录联接

`mklink /J` 创建的 Junction 对应用程序透明：WorkBuddy 仍访问原来的 C 盘路径，实际数据落在目标盘。配置、记忆、数据库、settings.json 等小文件不迁移，因此行为与设置不变。Junction 不需要管理员权限。

## 执行顺序与失败处理

1. 校验目标盘符（存在、不是 C 盘）
2. 检测 WorkBuddy 进程，必要时关闭
3. `robocopy /E /COPY:DAT /DCOPY:DAT /R:1 /W:1 /MT:16` 复制
4. 把原目录移动到 `.workbuddy_old`
5. `mklink /J` 建立联接并用 `fsutil reparsepoint query` 验证
6. 任一步失败则把备份移回原位置（回滚），D 盘副本保留

## 编码与批处理陷阱

- 生成文件必须是 **GBK**（cp936）编码，且**不含** `chcp 65001`。
- `IF (...)` 块内的 `echo` 不能含 ASCII `(` 或 `)`。
- 中文注释用 `REM`，可以放在 block 外。
- 路径含空格时全部使用引号。

## 如何验证迁移成功

```powershell
$paths = @("$env:USERPROFILE\.workbuddy\binaries", "$env:USERPROFILE\.cache\babeldoc")
Get-Item $paths | Select-Object Name, LinkType, Target
```

`LinkType` 应为 `Junction`，`Target` 指向 `<DRIVE>:\WorkBuddyCache\...`。再检查 `.workbuddy_old\legacy` 是否保存了旧备份，确认 WorkBuddy 正常运行后才删除备份。
