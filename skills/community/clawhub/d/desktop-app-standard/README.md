# desktop-app-standard

安装整个目录。用[技能入口](SKILL.md)选择范围，例如「只读审计这个应用的依赖和发布链路」或「桌面整体验收，包含 WPF」。旧版 desktop-version-watch 用户替换技能目录，已有应用按[搭建指南](references/bootstrap.md)适配。

## 复建随包解析器

在仓库根按锁文件安装依赖，核对许可证。保留可读源码，构建后规范解析器中的 shell 示例与转义。

```sh
npx esbuild@0.25.12 node_modules/unbash/dist/parser.js --bundle --platform=node --format=esm --supported:template-literal=false --outfile=skills/desktop-app-standard/scripts/vendor/unbash.mjs
npx esbuild@0.25.12 node_modules/js-yaml/dist/js-yaml.mjs --platform=node --format=esm --supported:template-literal=false --outfile=skills/desktop-app-standard/scripts/vendor/js-yaml.mjs
node scripts/normalize-desktop-parsers.mjs
```
