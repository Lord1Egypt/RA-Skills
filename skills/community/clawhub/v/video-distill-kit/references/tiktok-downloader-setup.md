# 配置 TikTokDownloader（首次约 2 分钟）

项目位置：`~/.workbuddy/tools/TikTokDownloader`（JoeanAmier/TikTokDownloader，17k★，纯 Python）

## 首次配置

1. 生成配置文件：
   ```bash
   cd ~/.workbuddy/tools/TikTokDownloader
   python3 main.py
   ```
   首次启动会自动生成 `settings.json` 后退出提示配置。

2. 编辑 `settings.json` 关键项：
   - `cookie`：登录**网页版抖音**（douyin.com）→ F12 打开开发者工具 → Network 标签 → 刷新页面 → 点第一个请求 → Request Headers 里复制整串 `cookie:` 值粘贴进来
   - `download_api`：单作品下载的保存目录（默认 `./Downloads` 即可）
   - 其余项默认即可

3. 重新运行 `main.py`，菜单选 **单作品下载（粘贴链接）**，贴入视频分享链接。

## 日常使用

- 单条视频：运行 → 选单作品下载 → 贴链接
- 批量：选账号作品下载/合集下载（cookies 必须有效）

## 坑位提示

- cookies 失效（约数周）时下载报错 → 重新抓一次 cookie
- 抖音反爬多变，某版本失效时：`git pull` 更新后再试；仍不行改走"用户手动保存+本地文件"路径
- 分享链接短链（v.douyin.com）可直接用，无需展开
