#!/bin/bash
# 词条表 · 中文 · unlock.sh

blk_unlock_help() {
  cat <<'EOF'
hekouwang-terminal-skill — 一条命令安装 Pro

  hkw pro install ~/Downloads/hekouwang-terminal-skill-paid-20260723.zip
  hkw pro install <zip> --dry-run        只说要做什么，不动任何文件
  hkw pro install <zip> --no-apply       安装并重新生成，但不重新部署主题
  hkw pro rollback                       恢复最近一次付费更新前快照
  hkw pro rollback --dry-run             只预演回滚，不改文件
  hkw pro install <zip> --allow-downgrade  明确安装旧版本
  hkw pro install <zip> --lang en        切回英文

直接调用仍兼容：./scripts/unlock.sh 接受相同参数；回滚使用 --rollback。
EOF
}
M_UL_DRY_ROLLBACK="DRY-RUN：将恢复最近一次付费更新前快照；本次未改任何文件"
M_UL_ROLLBACK_OK="已恢复付费更新快照 %s"
M_UL_ROLLBACK_NONE="没有找到付费更新快照"
M_UL_DOWNGRADE_BLOCKED="已阻止降级：当前 %s，升级包 %s"
M_UL_DOWNGRADE_HINT="只有明确需要旧版本时才使用 --allow-downgrade"
M_UL_SNAPSHOT_FAIL="无法创建付费更新安全快照"
M_UL_SNAPSHOT_OK="安全快照：%s"
M_UL_AUTO_ROLLBACK="更新失败，已自动恢复更新前的产品文件和部署文件"
M_UL_AUTO_ROLLBACK_FAIL="自动恢复失败；快照位置：%s"

M_UL_USAGE="用法：hkw pro install <付费包.zip> [--dry-run] [--no-apply] [--allow-downgrade]"
M_UL_USAGE_1="  还没有付费包？开源版本来就是完整可用的，不装它也不影响任何现有功能。"
M_UL_USAGE_2=""
M_UL_USAGE_3="  Pro 解锁的是：4 套品牌主题（含 2 套亮色）+ Ghostty/Warp/自带终端同步"
M_UL_USAGE_4="  + bat/fzf/eza/git diff/tmux/VS Code 全生态同色 + 字体优先级表 + 速查卡。"
M_UL_UNKNOWN_ARG="未知参数：%s"

M_UL_S1="1. 校验付费包"
M_UL_NO_FILE="文件不存在：%s"
M_UL_FILE_OK="文件存在（%s）"
M_UL_ZIP_OK="压缩包完整（unzip -t 通过）"
M_UL_ZIP_BAD="压缩包损坏或不完整，重新下载一次"
M_UL_IS_PAID="确认是付费包（含 %s）"
M_UL_NOT_PAID="这不像是本套装的付费包 —— 里面没有 %s"
M_UL_YOUR_ZIP="  你选的 zip 是：%s"

M_UL_S2="2. 校验安装位置"
M_UL_DIR_OK="当前目录是 hekouwang-terminal-lite-skill：%s"
M_UL_DIR_BAD="这里不像 hekouwang-terminal-lite-skill 目录（缺 theme.sh 或 config/themes/_generate.py）"
M_UL_DIR_FIX="  请在 clone 下来的 hekouwang-terminal-lite-skill 目录里运行 hkw pro install。"
M_UL_ALREADY="! Pro 已经装过一次了，本次会覆盖为新版本"

M_UL_S3="3. 解压（%s 个文件）"
M_UL_DRY_HEAD="═══ DRY-RUN：以下都不会真的执行 ═══"
M_UL_DRY_1="会把这些文件解压进 %s（同名覆盖）："
M_UL_DRY_MORE="…… 其余 %s 个"
M_UL_DRY_THEN="然后会自动："
M_UL_DRY_GEN="重新生成全部主题"
M_UL_DRY_APPLY="重新部署选中的主题并构建 bat 缓存"
M_UL_DRY_VERIFY="校验 Pro 模块、生成产物和实际部署"
M_UL_DRY_DOCTOR="运行 doctor --status，验收通过才保留本次更新"
M_UL_DRY_KEEP="不会碰：你的 ~/.zshrc、~/.zshrc.local、~/.ssh/"
M_UL_DRY_TAIL="运行 hkw pro install <zip> 并去掉 --dry-run 才会真的执行。"

M_UL_UNPACKED="已解压 %s 个文件"
M_UL_UNPACK_FAIL="解压失败"
M_UL_MARKER_MISSING="解压后仍然找不到 %s，请把上面的输出发给我"
M_UL_MARKER_OK="指纹文件已就位"
M_UL_S4="4. 重新生成主题"
M_UL_GEN_OK="生成完成"
M_UL_GEN_FAIL="生成器跑失败了"
M_UL_PRO_FILE_MISSING="Pro 验收：缺少 %s"
M_UL_PRO_THEME_MISMATCH="Pro 验收：预期当前主题是 %s，实际是 %s"
M_UL_PRO_VERIFY_OK="Pro 模块与生成产物已就位"
M_UL_PRO_DEPLOY_OK="主题 %s 的 Pro 部署已就位"
M_UL_PRO_VERIFY_FAIL="Pro 验收失败，将自动回滚到安装前状态"
M_UL_S5_SKIP="5. 跳过部署（--no-apply）"
M_UL_S5_SKIP_NOTE="  准备部署时，重新运行 hkw pro install <zip> 并去掉 --no-apply"
M_UL_NO_APPLY_DONE="  Pro 文件已安装；按你的要求跳过了主题部署"
M_UL_S5="5. 重新部署主题"
M_UL_KEEP_THEME="  当前主题是 %s，重新部署一遍让新增的生态配色生效"
M_UL_SWITCH_THEME="  切到默认品牌主题 %s（换别的：运行 hkw theme list 看全部七套）"
M_UL_S6="6. 运行 doctor --status 验收"
M_UL_DOCTOR_OK="doctor --status 验收完成"
M_UL_DOCTOR_FAIL="Pro 文件校验已通过，但 doctor --status 返回 %s；请查看上面的报告"
M_UL_DOCTOR_RETRY="将回滚本次更新，避免留下半套 Pro。解决报告中的问题后，重试 hkw pro install <zip>。"
M_UL_DONE="═══ 完成 ═══"
M_UL_DONE_1="  换主题：hkw theme pick            （hkw theme list 看全部七套）"
M_UL_DONE_3="  项目工作区：hkw workspace"
M_UL_DONE_4="  从一个品牌色推自己的主题：hkw palette --from '#e08a5f' --name 我的主题"
M_UL_DONE_5="  速查卡：docs/速查卡.pdf（A4，可直接打印）"
M_UL_DONE_6="  回滚本次 Pro 安装/更新：hkw pro rollback"
M_UL_APPLY_FAIL="主题部署失败，将自动回滚到之前的文件"
# 版本比对：老免费仓 + 新付费包 = 树里两个版本号不一致
M_UL_VER_SKEW="你的开源版是 %s，这个付费包是 %s"
M_UL_VER_SKEW_FIX="建议先 git pull 再运行 hkw pro install <zip> —— 否则免费档那半边会比付费件旧一个版本"
