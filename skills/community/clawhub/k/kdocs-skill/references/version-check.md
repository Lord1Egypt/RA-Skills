# 版本检查与更新

从主 `SKILL.md` 文件头的 `version` 读取本地 Skill 版本。

运行 `kdocs-cli version`。若命令不存在，先按主 `SKILL.md` 的「工具安装与认证」安装，再检查版本。

- 两者相同，无需更新。
- CLI 版本较低，运行 `kdocs-cli upgrade -y`。升级会自动备份旧版本，失败时运行 `kdocs-cli upgrade --rollback`。若回滚也失败，从 Skill 根目录按环境运行 `bash scripts/setup.sh`、`powershell -File scripts/setup.ps1` 或 `node scripts/setup.cjs` 重新安装。
- Skill 版本较低，运行 `kdocs-cli call check_skill_update version=2.10.3 skill_name=kdocs`。仅当返回 `update_available: true` 时，使用 `instruction` 中的 ZIP 链接下载并解压替换当前 Skill 目录。

若仍无法更新，以当前 CLI 版本和各能力域参考页列出的可用工具为准，按主 `SKILL.md` 的「问题反馈」处理。
