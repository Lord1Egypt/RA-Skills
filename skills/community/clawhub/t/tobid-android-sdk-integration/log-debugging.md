# 日志开启与接入问题排查（Log Debugging）

## Overview

接入阶段绝大多数问题（广告不出、初始化失败、激励不到账、渲染异常）都能通过日志定位。本文给出 **开启方式 → 日志结构 → 按现象排查** 的完整路径，配合 [error-codes.md](error-codes.md) 使用。

结论先行：

1. SDK 日志**默认不输出**，必须 `setDebugEnable(true)` 后才可见；业务反馈"看不到任何 SDK 日志"时先查这一步。
2. logcat tag 统一为 `ToBid`；模块以 `[模块名]` 前缀区分（如 `[RewardAdapter]`、`[AdapterProxy]`）。
3. 失败先看三件套：`getErrorCode()` → `getExtraErrorCode()` → `ad.getLoadFailMessages()`。

## 开启日志

### 1. 打开 SDK 调试日志

```java
// 用户授权后启动 SDK 前调用，确保启动阶段日志也可见
WindMillAd.sharedAds().setDebugEnable(true);

WindMillAd ads = WindMillAd.sharedAds();
ads.init(context.getApplicationContext(), config);
ads.start(startListener);
```

- `setDebugEnable(true)` 会把 debug 开关下发给 SDK 内部日志工厂，**只有开启后才输出日志**。
- `setDebugEnable` 应在 `start()` 前调用，否则启动早期日志可能丢失。
- **正式包不要开启**，仅调试包 / 灰度包 / 问题复现包开启。

### 2. 抓取命令

```bash
# 只抓 SDK 日志
adb logcat -s ToBid:* -v time > ToBid.log

# SDK + 渠道日志（按需增删渠道 tag，如穿山甲 TTAdSdk、GDT GDTAd、快手 KSAdSDK）
adb logcat -s ToBid:* TTAdSdk:* GDTAd:* KSAdSDK:* -v time > ToBid.log

# 只看错误/警告
adb logcat -s ToBid:E ToBid:W -v time

# 只看初始化与策略链路
adb logcat -s ToBid:* | grep -E "WindMillAd|WMSDKImpl|AdnInitManager|StrategyLoader"
```

## 日志结构

### 加载链路（顺序阅读）

一次正常加载大致按以下顺序出现（tag 均为 `ToBid`）：

```
[WindMillAd]            Tobid:init Time: xxx              // SDK 初始化耗时
[WMSDKImpl]             SDKVersion: x.x.x appId: xxx initialization success
[WMSDKImpl]             activeId: xxx                      // 当前生效的配置/策略版本
[AdnInitManager]        ... 各渠道 SDK 初始化
[StrategyLoader]        loadAd <placementId>               // 拉取策略
[Waterfall...]          ... 瀑布流 / 竞价模板执行
[RewardAdapter] 等      callLoadSuccess / callLoadFail     // 适配器回传
[StrategyReport]        onReportAdDidLoad ...              // 上报
```

多个广告位并发时日志会混在一起，**用 placementId 搜索**可串起单次请求。

### 按模块检索

| 想确认 | 搜索关键字 |
|--------|-----------|
| SDK 是否初始化成功、版本、activeId | `WMSDKImpl`、`Tobid:init`、`WindMillAd` |
| 渠道 SDK 是否初始化成功 | `AdnInitManager`、`onNetworkInitSuccess`、`onNetworkInitFailed`、`AdapterProxy` |
| 策略是否下发 / 被过滤 | `StrategyLoader`、`Waterfall`、`filter` |
| 具体渠道报了什么错 | 适配器名 `RewardAdapter`/`SplashAdapter`/`NativeAdapter`，或 `[gdt.`、`[csj.` 等渠道前缀 |
| 加载/展示/播放结果上报 | `StrategyReport` |
| 插件化引擎问题 | `Athena` |

## 按现象排查

### 1. 初始化失败

排查顺序：

1. 搜 `WMSDKImpl`：是否出现 `initialization success`；`SDKVersion` / `appId` 是否符合预期。
2. 搜 `Tobid:init; core sdk instance is null`、`Athena`：插件引擎加载失败。
3. 搜 `AdnInitManager` / `onNetworkInitFailed`：确认依赖渠道是否都初始化成功（单渠道失败不一定影响整体，但要确认）。
4. `onInitFailed(-1, ...)` 多为 `appId` 为空，或初始化中/已失败时重复调用；失败后可重试。
5. 确认在用户同意隐私政策后才初始化。

### 2. 加载失败 / 无填充

1. 看加载失败回调的 `getErrorCode()`，对照 [error-codes.md](error-codes.md)。
2. 打印 `getLoadFailMessages()`：区分"整体无策略"（如 800090）还是"各渠道均失败"（如 800110）。
3. `800110` 无填充属正常业务态：查平台各渠道填充率报表，确认广告位已开量。
4. `800040` 适配器缺失：检查 `libs/AdNetworks/<channel>` 引入，见 [setup.md](setup.md)。
5. 被限频/过滤（`800061/800070/800071/800072/800150/800170`）：检查平台频次、底价、过滤配置。

### 3. 加载成功但不能展示

| 现象 | 错误码 | 处理 |
|------|--------|------|
| `isReady()` 为 false / 素材过期 | 800133 | 重新 `loadAd()`；展示前用 `checkValidAdCaches()` 确认 |
| 上一支还在播放 | 800131 | 等 `on*Closed` 后再展示 |
| 当前无可用广告 | 800132 | 重新加载 |
| 渠道未就绪 | 800134 | 等加载成功回调后再展示 |
| context 非 Activity | 子码 140 | 构造广告对象时传 Activity |

开屏额外注意：必须等 `onSplashAdSuccessLoad` 后再展示，且在 `onSplashAdFailToLoad` / `onSplashAdFailToPresent` / `onSplashClosed` 三处都兜底进入主界面（见 [splash.md](splash.md)）。

### 4. 激励视频不到账

**唯一的发奖依据是 `onVideoRewarded(adInfo, rewardInfo)` 回调且 `rewardInfo.isReward() == true`。**

```
回调顺序：onVideoAdPlayStart → onVideoAdPlayEnd → onVideoRewarded → onVideoAdClosed
```

- 只在 `onVideoAdPlayEnd` 或 `onVideoAdClosed` 里发奖是**错误**的（用户可能中途关闭）。
- 推荐：`onVideoRewarded` 只置标记，`onVideoAdClosed` 统一发放且只发一次（见 [rewarded-video.md](rewarded-video.md)）。
- 开启服务端激励校验时以服务端回调为准，可用 `rewardInfo.getTrans_id()` 到服务端校验（`800135` 表示该广告源不支持客户端兜底展示）。
- 若完全没进入播放：回到"加载失败"排查；若播放了但没有 `onVideoRewarded`：确认是否完整观看、是否为支持奖励的视频广告源。

### 5. 渲染异常（原生 / 模板）

- 模板广告：先 `render()` 再 `getExpressAdView()`，容器需已 attach 且有宽高，否则可能出现 0x0。
- 自渲染：**必须** `bindViewForInteraction(context, view, clickableViews, ...)`，否则无曝光/点击统计；视频素材还需 `bindMediaView()`。
- 日志搜 `NativeAdapter` / `callNativeAdRenderSuccess` 确认渲染结果；尺寸为 0 时检查容器布局。
- `800101`：原生混出场景下用原生渲染开屏/插屏/横幅，需改用原生自渲染广告位。

### 6. 渠道级状态定位

用 `WMAdSourceStatusListener` 观察每个渠道的竞价/加载成败，快速区分"个别渠道问题"还是"全局无填充"（见 [common-models.md](common-models.md)）。

```java
rewardAd.setAdSourceStatusListener(new WMAdSourceStatusListener() {
    @Override public void onAdSourceLoadFailed(AdInfo info, WindMillError error) {
        Log.w("Ad", "source fail net=" + info.getNetworkName()
                + " code=" + error.getErrorCode() + " sub=" + error.getExtraErrorCode());
    }
    // 其余回调见 common-models.md
});
```

## 反馈问题请附带

1. **完整日志**：开启 debug 后从初始化到问题重现的全过程（只截 E 级别往往不够，D 级别才看得到加载链路）。
2. **错误信息**：`getErrorCode()`、`getMessage()`、`getExtraErrorCode()`，以及 `getLoadFailMessages()`。
3. **SDK 信息**：`SDKVersion`、`activeId`（日志 `WMSDKImpl` 中可见）。
4. **环境**：广告类型、placementId、是否开启竞价/服务端激励校验、Android 版本、机型。
