# 微信生态开发指南

## 微信小程序

### 初始化
- 使用微信开发者工具创建项目，或用 Taro/uni-app 跨端
- `app.json` 配置页面路径、窗口表现、tabBar、分包
- 服务器域名必须在后台配置，开发环境可以勾选"不校验合法域名"

### 常见坑点
1. `wx.request` 并发限制最多 10 个
2. 本地存储 `wx.setStorageSync` 单个 key 上限 1MB，总上限 10MB
3. 分包加载：主包不超过 2MB，总包不超过 20MB
4. 订阅消息：每次用户点击只能弹一次授权，拒绝后不能再弹
5. 微信支付需要在后台配置支付授权目录
6. Canvas 2D 接口和旧版不兼容

### 性能优化
- 分包加载：`"subPackages": [{"root": "pages/xxx", "pages": [...]}]`
- 图片用 WebP 格式，按需懒加载
- `setData` 单次数据不超过 256KB，不要频繁调用
- 避免页面栈过深（最多 10 层）

## 公众号 H5

### JS-SDK 配置步骤
1. 后端通过 appid/secret 获取 jsapi_ticket（缓存 7200 秒）
2. 生成签名：sha1(jsapi_ticket=sM4AOVdWfPE4DxkXGEs8VMCPGGVi4C3VM0P37wVUCFvkVAy_90u5h9nbSlYy3-Sl-HhTdfl2fzFy1AOcHKP7qg&noncestr=Wm3WZYTPz0wzccnW&timestamp=1414587457&url=http://mp.weixin.qq.com?params=value)
3. 前端 `wx.config` 注入配置
4. `wx.ready` 后调用 JSSDK API

### 网页授权 OAuth2
1. 引导用户跳转：`https://open.weixin.qq.com/connect/oauth2/authorize?appid=APPID&redirect_uri=REDIRECT_URI&response_type=code&scope=snsapi_base&state=STATE#wechat_redirect`
2. 回调拿到 code，后端用 code 换取 openid/access_token
3. snsapi_base 静默授权只能拿 openid，snsapi_userinfo 需要用户确认拿头像昵称

## 微信支付

### JSAPI 支付流程
1. 后端调用统一下单接口，获取 prepay_id
2. 后端生成支付签名（paySign）
3. 前端调用 `wx.chooseWXPay` 或小程序 `wx.requestPayment`
4. 支付结果异步回调通知（必须验签！）
5. 回调返回成功才更新订单状态，不要依赖前端跳转

### 安全要点
- 商户 API 密钥不要放在前端
- 所有回调必须验签
- 订单金额单位是分，不要搞错
- 加幂等性处理，防止重复回调
