# 开发踩坑大全（真实项目血泪总结）

## JavaScript/TypeScript 坑点

1. **Array.sort 是原地排序，并且默认按字符串排序！**
   ```js
   [10, 2, 13].sort() // 返回 [10, 13, 2]，不是 [2, 10, 13]
   // 正确数字排序
   arr.sort((a, b) => a - b)
   ```

2. **0.1 + 0.2 !== 0.3**：金额计算用 decimal.js 或数据库里存"分"为单位的整数

3. **typeof null === 'object'**：历史遗留bug，判空用 `x === null` 不要用 typeof

4. **this 指向问题**：箭头函数不绑定 this，在 class 方法里传回调要 bind 或用箭头函数属性

5. **Promise 没有 catch**：不加 catch 的 Promise 出错会导致 UnhandledPromiseRejection 可能崩溃进程
   ```js
   // 不好
   doAsyncThing()
   // 好
   doAsyncThing().catch(err => console.error(err))
   ```

6. **JSON.stringify 丢东西**：会忽略 undefined、Symbol、函数，循环引用直接报错

7. **数组方法坑点**：
   - `map` 不是 forEach，你要返回值用 map，不要用 map 做副作用
   - `filter(Boolean)` 过滤假值很好用，但也会过滤掉 `0` 和 `''`，注意业务场景
   - `every` 空数组返回 true，`some` 空数组返回 false，注意边界

8. **React useEffect 闭包陷阱**：依赖数组里的引用类型每次渲染都是新的，会导致无限触发。基本类型放依赖，引用类型用 useMemo/useCallback 包裹，或者用 ref 存最新值。

9. **React 渲染两次**：React 18 StrictMode 开发环境组件会双调用，不要在 useEffect 里直接发请求不做清理，会发两次。

10. **await 在 forEach 里不生效**：要串行等待用 for...of，不要用 forEach/map 传 async
    ```js
    // ❌ 错误：不等待
    items.forEach(async item => await process(item))
    // ✅ 正确
    for (const item of items) { await process(item) }
    ```

## CSS/前端坑点

1. **iOS Safari 100vh 问题**：Safari 底部工具栏会挡住，100vh 实际超出屏幕。用 `height: 100dvh` 或者 JS 动态设置。

2. **点击延迟 300ms**：移动端设置 `<meta name="viewport" content="width=device-width">` 就解决了。

3. **输入框聚焦页面放大**：iOS Safari 输入框字体小于 16px 时聚焦会自动放大页面，input font-size ≥16px 解决。

4. **z-index 不生效**：父元素设置了 `transform`/`opacity`/`filter` 会创建新的层叠上下文，z-index 只在当前上下文比较。

5. **图片底部空白**：img 是 inline 元素，下方会有基线间隙，加 `display: block` 或 `vertical-align: middle` 解决。

6. **滚动穿透**：弹层打开后背景还能滚动，iOS 上需要给 body 加 `position: fixed; width: 100%` 才能阻止。

7. **position: sticky 不生效**：父元素不能有 `overflow: hidden/auto`，必须有 top/bottom 值。

8. **flex 布局内容被挤压**：flex 子项默认 `min-width: auto`，内容长会超出，加 `min-width: 0` 或 `overflow: hidden` 解决。

## Node.js 后端坑点

1. **未捕获异常导致进程退出**：
   ```js
   process.on('uncaughtException', (err) => {
     console.error('未捕获异常:', err)
     // 记录日志后优雅退出，不要继续运行
     process.exit(1)
   })
   process.on('unhandledRejection', (reason, promise) => {
     console.error('未处理的 Promise rejection:', reason)
   })
   ```

2. **async 错误在 Express 不处理会挂**：Express 不会自动捕获 async 函数错误，要包装一层或者用 Fastify。
   ```js
   // Express 异步路由错误处理包装
   const asyncHandler = fn => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next)
   app.get('/api', asyncHandler(async (req, res) => { ... }))
   ```

3. **CORS 带凭证时不能用 origin: ***：必须明确指定允许的域名，并且 `credentials: true`。

4. **POST 请求大小限制**：Express 默认 body 大小限制 100kb，上传大文件要配置 limit，或者用专门的上传中间件（multer/busboy）。

5. **时间时区坑**：服务器默认 UTC，存数据库时最好存 UTC 时间戳，前端根据用户时区格式化。`new Date('2024-01-01')` 会被解析为 UTC 0点，`new Date('2024/01/01')` 是本地时间，容易踩坑。

6. **进程内存泄漏**：全局变量、未清理的定时器/事件监听器、闭包引用不释放会导致内存泄漏，用 `--inspect` 打 heap snapshot 分析（堆快照可能含 Token/密码等内存数据，只在本地保存并限制访问，用完删除、不要上传；抓取会暂停服务，避开生产高峰）。

7. **SQL 注入不要自己拼字符串**：永远用参数化查询！永远用 ORM 或预编译语句！

## 数据库坑点

1. **Prisma 迁移不要手动改数据库**：用 `prisma migrate dev` 生成迁移文件，生产用 `prisma migrate deploy`，不要手动改表结构；生产迁移前先备份/在副本演练并让用户确认，保留回滚方案。

2. **N+1 查询问题**：循环里查数据库非常慢，用 include/select 预加载一次性查出来。

3. **软删除唯一索引冲突**：deleted_at 软删除的数据还在数据库，唯一索引会冲突，要建联合唯一索引 `(unique_field, deleted_at)`。

4. **事务大小不要太大**：不要在事务里做 HTTP 请求等慢操作，长事务会锁表拖垮整个库。

5. **分页不要用 offset 太大**：深分页 `LIMIT 10000, 20` 性能很差，用游标分页（where id < lastId）替代。

6. **不要 SELECT ***：只查需要的字段，避免读取不需要的大文本/二进制字段。

## 微信小程序坑点

1. **wx.request 并发最多 10 个**：超过的请求会排队，批量接口要合并或并发控制。

2. **wx.navigateTo 最多 10 层页面栈**：超过后跳转失败，用 redirectTo 或 reLaunch 替换。

3. **Canvas 1.0 和 2.0 API 不兼容**：新代码用 Canvas 2D，type="2d"，不要用旧版。

4. **订阅消息一次授权只能发一次**：用户点击一次按钮只能弹一次授权，拒绝后不能再弹，只能引导用户去设置页开。

5. **本地存储单个 key 1MB 上限**：不要存大对象，总上限 10MB。

6. **iOS WKWebView 软键盘收起后页面不回落**：监听键盘收起事件滚一下页面。

## 部署/运维坑点

1. **Docker 容器时区问题**：镜像默认 UTC，要挂载 `/etc/localtime` 或设置 `TZ=Asia/Shanghai` 环境变量。

2. **Node.js 进程不要用 root 运行**：Dockerfile 里创建普通用户 USER node 运行。

3. **端口监听要 0.0.0.0 不要只 127.0.0.1**：Docker 容器里监听 127.0.0.1 外部访问不到。

4. **CORS 预检 OPTIONS 请求被拦截**：自定义 header 会发 OPTIONS 预检，后端要返回 200 带 CORS 头，不能被认证中间件拦掉。

5. **HTTPS 页面不能请求 HTTP 接口**：混合内容会被浏览器拦截，部署必须全 HTTPS。

6. **Nginx 反向代理大文件上传超时**：加 `client_max_body_size 100m;` 和 `proxy_read_timeout 300s;` 配置。

7. **PM2 集群模式和定时任务冲突**：集群模式每个进程都会跑一次定时任务，要加锁或者只在一个进程跑。
