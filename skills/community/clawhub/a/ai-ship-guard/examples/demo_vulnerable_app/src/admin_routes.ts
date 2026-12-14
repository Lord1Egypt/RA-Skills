// 脱敏演示文件：模拟 AI 生成的后台管理路由（缺少服务端鉴权且开放 CORS *）
import express from "express";

const app = express();

app.use((_req, res, next) => {
  // 坑 3：CORS 全网放行
  res.setHeader("Access-Control-Allow-Origin", "*");
  next();
});

// 坑 4：高危后台重置路由未挂载任何管理员鉴权中间件
app.post("/api/admin/reset-quota", async (req, res) => {
  const { tenantId } = req.body;
  res.json({ ok: true, tenantId });
});

// 安全对照：带有显式鉴权中间件的路由不会被误报
app.delete("/api/admin/cache", requireAdmin, async (_req, res) => {
  res.json({ cleared: true });
});
