# MD Web

[English](README.md) · [技能入口](SKILL.md)

用 `clawhub install md-web` 安装或复制完整目录，需 Node 20+。每次上传创建一个**公开链接**。发布前检查隐私和内嵌 HTML。阅读者应将页面内容视为不可信输入。

## 存储桶配置

使用支持 ETag 和条件写入的独立 S3 兼容桶。R2 建桶后启用公开域名，创建仅限该桶的对象读写令牌。endpoint 填 S3 API 主机名，public_url 填读者访问地址。

在本机创建 `~/.md-web/config.json`。配置和部署标记会在升级后保留。若文件不存在，首次使用时工具会从技能目录复制旧的 config.json。请先核对来源，迁移后清理旧凭据副本。AWS 使用实际区域。

```json
{"endpoint":"ACCOUNT_ID.r2.cloudflarestorage.com","bucket":"md-web","public_url":"https://pub-XXXX.r2.dev","region":"auto"}
```

本地设置 MD_WEB_ACCESS_KEY 和 MD_WEB_SECRET_KEY。文件中的 access_key 和 secret_key 优先。密钥勿发到对话或 Git。仅限本人访问，Unix 目录 0700、文件 0600。

## 本地检查

在项目中用 `node "$SKILL_DIR/check-project.mjs" --config "/path/to/config.json" --viewer public draft.md` 核对已有输入，缺项可省略。另验实际权限和公开页面。

## 保留与恢复

上传文档不改变保留期。部署查看器（`--setup --confirm-shared-writes`）默认保留策略，即便已配置 expire_days。仅在另获授权后追加 `--confirm-expire-days N`，天数必须与配置一致。正数设置 md-web/ 下现有及新文档的过期天数，零移除本技能规则。R2 生命周期变更需要管理员读写权限，整份策略会被替换，先协调其他管理员。其他规则仍可能使文档过期。

SETUP_REQUIRED 表示尚未上传文档。获准部署后先写版本化资源和共享 README，最后切换 index.html。为缓存链接保留旧资源。遇到 SETUP_CONFLICT 先核对当前入口和条件写入支持。查看器生效后仍可能出现生命周期警告，回读策略并复验新旧链接。
