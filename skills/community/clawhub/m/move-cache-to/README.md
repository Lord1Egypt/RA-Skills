# move-cache-to

生成 WorkBuddy 缓存迁移批处理脚本的技能。

## 使用

在 WorkBuddy 中说：

> 用 move-cache-to 生成一个缓存迁移脚本

或直接运行：

```bash
python scripts/generate_move_cache_bat.py --output "WorkBuddy缓存迁移.bat"
```

生成的 `.bat` 双击运行后会询问目标盘符，随后把 WorkBuddy 的大体积缓存/组件复制到该盘，并在原位置建立目录联接，备份统一放在 `%USERPROFILE%\.workbuddy_old`。

详见 `SKILL.md` 与 `references/migration-notes.md`。
