# 10 条日常技巧（免费版）

按使用频率排，每条只写「什么时候用 + 命令 + 一个坑」。

1. **装之前先预演**：`./bin/hkw install --dry-run` 列出会改的文件和系统设置，确认后再去掉 `--dry-run`。
2. **国内网络卡住**：`CN=1 ./bin/hkw install` 走镜像；卡在 `portable-ruby` / `SSL_ERROR_SYSCALL` 时先用这条。
3. **已有 `.zshrc` 不要直接 install**：先 `./bin/hkw migrate` 看报告，再 `--apply`；它会按段落迁移，不会拦腰砍断 `for…done`。
4. **只看不换**：`./bin/hkw theme preview ember` 渲染一整块假终端（提示符、eza、git diff、语法高亮），不动物理配置。
5. **一次看全部**：`./bin/hkw theme list` 出画廊，每套带 16 色条。
6. **换之前看清单**：`./bin/hkw theme plan ember` 列出本次会管理的文件，一个字节都不写。
7. **换错了回退**：`./bin/hkw theme rollback` 恢复换肤前快照；快照不自动清理。
8. **一眼体检**：`./bin/hkw doctor --status` 看主题 / 跟随 / Node / 语义 / Ghostty 重载的状态机；加 `--json` 可得机器可读输出。
9. **安全检查 shell 语法**：`./bin/hkw doctor --profile` 只跑 `zsh -n`，不执行你的配置。
10. **卸载前先看清单**：`./bin/hkw uninstall --dry-run` 列出会还原什么；确认后才执行 `./bin/hkw uninstall`。

## 一条给 AI CLI 的

`Shift + Enter` 换行不提交。给 Claude Code / CodeBuddy 写多行 prompt 时，这是每天用得最多的一条。
