# 多平台部署指南

## 选择建议

| 场景 | 推荐 |
|---|---|
| 纯前端 / Next.js | Vercel、Netlify、Cloudflare Pages |
| 全栈小项目（Node + DB） | Railway、Render、Fly.io、Zeabur |
| 国内业务 | 阿里云 / 腾讯云（ECS + RDS + OSS/CDN），注意备案 |
| 需要完全可控 | Docker + 云主机 + Nginx + 托管数据库 |

## Vercel（前端 / Next.js）

1. 仓库导入 Vercel，框架自动识别
2. 在 Project Settings 配置环境变量（Preview 和 Production 分开）
3. 数据库用托管服务（Neon/Supabase/PlanetScale），不要连本机
4. 自定义域名 + HTTPS 自动生效

注意：Serverless 函数有执行时长限制；长任务（大文件处理、批量任务）要拆到队列或独立服务。

## Docker（通用）

```dockerfile
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
RUN addgroup -S app && adduser -S app -G app
COPY package*.json ./
RUN npm ci --omit=dev && npm cache clean --force
COPY --from=builder --chown=app:app /app/dist ./dist
USER app
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=3s CMD node -e "fetch('http://127.0.0.1:3000/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
CMD ["node", "dist/server.js"]
```

```bash
docker build -t my-app:1.0.0 .
docker run -d --name my-app -p 3000:3000 --env-file .env --restart unless-stopped my-app:1.0.0
```

要点：多阶段构建、非 root 用户、`--omit=dev`、健康检查、镜像打版本 tag（不要 latest）。

## Nginx 反代

```nginx
server {
    listen 80;
    server_name example.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    http2 on;   # nginx >= 1.25.4；更老的版本用 listen 443 ssl http2;
    server_name example.com;

    ssl_certificate     /etc/nginx/cert/fullchain.pem;
    ssl_certificate_key /etc/nginx/cert/privkey.pem;

    gzip on;
    gzip_types text/css application/javascript application/json image/svg+xml;

    root /var/www/app/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
        add_header Cache-Control "no-cache";
    }

    location /api/ {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
        client_max_body_size 20m;
    }
}
```

SSE / WebSocket 需要额外：`proxy_buffering off;`、`proxy_http_version 1.1;`、`proxy_set_header Upgrade $http_upgrade;`、`proxy_set_header Connection "upgrade";`。

## 进程守护

- Docker：`restart: unless-stopped` + 编排系统健康检查
- 裸机：PM2 或 systemd。PM2 集群模式下定时任务会每个进程各跑一次，用 Redis 锁或单独进程
- 一定配置优雅停机：收到 `SIGTERM` 后停止接新请求，处理完存量再退出

## 上线检查

```bash
node "$SKILL_DIR/scripts/doctor.mjs" --full
node "$SKILL_DIR/scripts/doctor.mjs" --with-server
```

人工确认：
- [ ] 生产环境变量已配置（不是复制本机 `.env`）
- [ ] 数据库迁移已执行并备份
- [ ] 健康检查端点可访问
- [ ] HTTPS 正常，Cookie 的 `secure` 生效
- [ ] 日志能定位请求（requestId），错误有告警
- [ ] 回滚方案：镜像 tag / 迁移回滚脚本
- [ ] 限流、防刷、备份任务已开启

## 常见部署坑

- 容器内监听 `127.0.0.1` → 外部访问不到，必须 `0.0.0.0`
- 容器时区是 UTC → 设置 `TZ=Asia/Shanghai`，或代码统一用 UTC
- Nginx 默认 1MB 上传限制 → `client_max_body_size`
- 前端构建时注入的环境变量写死 → 运行时配置用 `/config.js` 或后端接口下发
- 发布后用户白屏 → 旧 chunk 404，加 chunk 加载失败重试/刷新
