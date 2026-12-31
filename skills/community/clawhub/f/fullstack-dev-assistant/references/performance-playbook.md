# 性能优化手册

先测量再优化。没有基线数字的"优化"通常是浪费时间。

## 量化目标

| 指标 | 目标 |
|---|---|
| API P95 | < 200ms（简单查询）/ < 500ms（复杂聚合） |
| 首屏 LCP | < 2.5s |
| INP | < 200ms |
| CLS | < 0.1 |
| 初始 JS | < 200KB（gzip 传输量） |
| 初始 CSS | < 100KB（gzip 传输量） |
| DOM 节点数 | < 1500 |
| 首页总请求 | < 30 个（含第三方） |

> 「初始 JS/CSS」指首页 HTML 直接引用的资源，按服务端压缩后的传输字节算，不是源码体积。
> 这两项和 DOM 节点数 `perf-check` 能直接测；LCP/INP/CLS 需要真实浏览器，脚本不给假数字。

## 前端

**加载**
- 路由级代码分割（`React.lazy` / 动态 `import()`）
- 首屏关键资源 `preload`，非关键 `prefetch`/懒加载
- 图片 WebP/AVIF + `srcset` + 固定宽高（防 CLS）
- 字体 `font-display: swap`，只加载用到的字重
- 第三方脚本 `defer` / 延迟到交互后

**渲染**
- 列表 key 用稳定 id，不用 index（会错位复用）
- 大列表虚拟化（tanstack virtual / vue-virtual-scroller）
- `memo`/`useMemo` 只用在确有性能收益的地方，别盲目包
- 避免在渲染函数里创建大对象/大数组
- 复杂计算放 Web Worker

**排查**
```bash
node "$SKILL_DIR/scripts/bundle-analyze.mjs"
node "$SKILL_DIR/scripts/lighthouse-basic.mjs" --run
```
看最大的 chunk 是谁，再决定拆还是换。

Lighthouse 默认保留 Chrome 沙箱；仅在受信任的本地目标上因容器/权限限制确需关闭时，才显式设置 `FDA_LH_NO_SANDBOX=1`——关闭后页面脚本以当前账户权限运行，风险自负。

## 后端

**数据库**
- 高频查询字段建索引；用 `EXPLAIN ANALYZE` 验证命中
- 避免 `SELECT *`，只取需要的列
- 解决 N+1：`include` / `select` / 批量 `IN`
- 深分页用游标（`WHERE id < lastId`），不用大 offset
- 事务尽量短，不在事务里做 HTTP 调用
- 连接池大小 = 数据库可承受并发的一部分，不是越大越好

**缓存**
- 热点读走 Redis，设置 TTL + 随机抖动防雪崩
- 缓存穿透：空结果也缓存短时间；布隆过滤器防恶意 key
- 缓存击穿：单飞（singleflight）或互斥锁
- 写完主动删缓存，或接受最终一致（明确业务可接受）

**接口**
- 列表必须分页且有上限
- 聚合接口减少往返；但别做成"万能接口"
- 大响应考虑流式/压缩
- 慢操作异步化（队列），接口立即返回任务 id

## 测量方法

```bash
# 接口耗时（服务已启动）
node "$SKILL_DIR/scripts/perf-check.mjs" --base http://localhost:3000

# 压测（仅限本地/测试环境、只读接口；不要对生产或写接口压测，会造脏数据并影响真实用户）
npx autocannon@8.0.0 -c 50 -d 10 http://localhost:3000/api/health
```

`perf-check` 输出的四段各自回答一个问题：

| 段落 | 回答的问题 | 依赖 |
|---|---|---|
| 接口响应时间 | 后端慢不慢 | 服务已启动 |
| 首屏资源预算 | 打开首页要下载多少东西 | 服务已启动 |
| 构建产物 | 产物里有没有超限大文件、sourcemap 泄露 | 有 `dist/` 等产物目录 |
| 依赖体积 Top 10 | 哪个依赖在拖肥包体 | 有 `node_modules` |

首屏预算的判定细节（可直接对照代码复核）：`<script>` 在 `<head>` 里且无 `async`/`defer`（`type="module"` 天然 defer）算阻塞；`<link rel="stylesheet">` 除 `media="print"` 外都算阻塞；只统计外链资源，内联内容计入 HTML 自身体积。服务不可达时这一节整体跳过，结论记「未验证」而不是「通过」。

看 P50/P95/P99，不看平均值。平均值会把长尾藏起来。

## 常见误区

- 没测就上 Redis：可能瓶颈在 SQL，不在读
- 盲目加索引：写放大、占用空间，且优化器可能不用
- 用 `Promise.all` 打爆下游：要限并发（`p-limit`）
- 前端把所有依赖塞进一个 vendor chunk：首屏更慢
- 只看 Lighthouse 分数，不看真实用户监控（RUM）
