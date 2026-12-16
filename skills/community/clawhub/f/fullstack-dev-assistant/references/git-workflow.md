# Git 工作流与规范

## 一、提交规范（Conventional Commits）

### Commit Message 格式
```
<type>(<scope>): <subject>
```

### Type 类型
| 类型 | 说明 |
|---|---|
| `feat` | 新功能 |
| `fix` | 修复 bug |
| `docs` | 文档更新 |
| `style` | 代码格式（不影响代码运行） |
| `refactor` | 重构（不是新增功能也不是修bug） |
| `perf` | 性能优化 |
| `test` | 测试相关 |
| `chore` | 构建过程/辅助工具变动 |
| `ci` | CI/CD 配置变动 |
| `revert` | 回滚提交 |

### 示例
```
feat(auth): 添加微信登录功能
fix(api): 修复分页查询 total 不正确问题
docs(readme): 更新部署说明
style: 统一 ESLint 格式化
refactor(user): 重构用户服务层
perf(db): 添加索引优化列表查询
```

## 二、分支管理策略（简化版 Git Flow）

### 分支类型
- `main` / `master`：主分支，永远可部署，保护分支，不能直接 push
- `develop`：开发分支，集成最新代码
- `feature/xxx`：功能分支，从 develop 切，开发完合回 develop
- `fix/xxx`：bugfix 分支，从 develop 切，修复完合回 develop
- `hotfix/xxx`：线上紧急修复，从 main 切，修复完同时合 main 和 develop
- `release/vx.x.x`：发布分支，从 develop 切，测试改 bug 完合 main 和 develop

### 工作流程
1. 从最新 develop 切功能分支：`git checkout -b feature/user-login develop`
2. 开发、提交代码
3. 开发完成推送到远程，提 Pull Request / Merge Request 到 develop
4. Code Review 通过后合并，删除功能分支
5. 版本发布时切 release 分支测试，改完后合并 main 打 tag
6. 线上出 bug 从 main 切 hotfix 修复

## 三、Git 配置约定

### .gitignore 模板（Node.js 项目）
```gitignore
# 依赖
node_modules/
.pnp
.pnp.js

# 构建产物
dist/
build/
out/
.next/
.nuxt/
.output/

# 环境变量
.env
.env.local
.env.*.local

# 日志
logs/
*.log
npm-debug.log*
yarn-debug.log*
pnpm-debug.log*
lerna-debug.log*

# 编辑器
.idea/
.vscode/*
!.vscode/settings.json
!.vscode/extensions.json
.DS_Store
*.suo
*.ntvs*
*.njsproj
*.sln
*.sw?

# 测试覆盖率
coverage/
.nyc_output/

# 临时文件
*.tmp
*.temp
.cache/
.parcel-cache/
.eslintcache
```

### Husky 9 + Commitlint + lint-staged

```bash
npm install -D husky @commitlint/cli @commitlint/config-conventional lint-staged
npx husky init                 # 生成 .husky/pre-commit 并写入 prepare 脚本
```

```bash
# .husky/pre-commit
npx lint-staged

# .husky/commit-msg
npx --no -- commitlint --edit "$1"
```

`commitlint.config.js`：

```js
export default { extends: ['@commitlint/config-conventional'] };
```

package.json 增加：

```json
{
  "lint-staged": {
    "*.{js,ts,jsx,tsx}": ["eslint --fix", "prettier --write"],
    "*.{json,css,md}": ["prettier --write"]
  }
}
```

注意：Husky 9 不再使用 `npx husky add` 和 `husky install`，旧教程照抄会报错。

## 四、常用 Git 命令速查

```bash
# 初始化
git init
git clone <url>

# 日常操作
git status                     # 查看状态
git add .                      # 暂存所有改动
git commit -m "feat: xxx"      # 提交
git pull --rebase              # 拉取（rebase 避免多余 merge commit）
git push                       # 推送

# 分支操作
git checkout -b feature/xxx    # 新建并切换分支
git checkout develop           # 切换分支
git branch -a                  # 查看所有分支
git merge feature/xxx          # 合并分支到当前分支
git branch -d feature/xxx      # 删除本地分支
git push origin --delete feature/xxx  # 删除远程分支

# 撤销与回滚
git reset --hard HEAD^         # 撤销最后一次提交（危险！本地用）
git reset --soft HEAD^         # 撤销提交但保留改动
git revert <commit-hash>       # 新建一个提交来撤销指定提交（安全，用于公共分支）
git stash                      # 暂存当前改动，切分支用
git stash pop                  # 恢复暂存的改动

# 查看历史
git log --oneline --graph      # 查看图形化历史
git diff                       # 查看未暂存改动
git diff --staged              # 查看已暂存改动
git blame <file>               # 查看每行代码最后修改人

# Tag 版本
git tag v1.0.0                 # 打 tag
git push origin v1.0.0         # 推送 tag
```

## 五、PR/MR 规范
- 标题遵循 Commit Message 规范
- 描述清楚：做了什么改动、为什么要改、怎么测试
- 关联对应的 Issue 或任务号
- 不要太大，一个 PR 只做一件事，建议 < 400 行代码
- CI 检查通过才能合并
- 至少一个人 Code Review 通过才能合并
- 合并前 rebase 到目标分支最新代码，解决冲突
