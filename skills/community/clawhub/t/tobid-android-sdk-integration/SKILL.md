---
version: 1.1.0
displayName: ToBid Android SDK Integration
name: ToBid-Android-SDK-Integration
description: Use when integrating or upgrading the ToBid (WindMill) Android advertising SDK, implementing splash, rewarded video, interstitial, banner, or native ads, configuring privacy controls and permissions, or diagnosing initialization, loading, display, reward, or rendering failures.
metadata:
  author: 王俊拯
  version: 1.1.0
---

# ToBid Android SDK 集成指南

## Overview

ToBid Android 聚合广告 SDK（包名 `com.windmill.sdk`，内部代号 WindMill）完整集成指南。覆盖 SDK 初始化、开屏、激励视频、插屏、Banner、原生（信息流）五种广告格式的公开 API、隐私合规配置、混淆规则与错误码处理。

产物形态：`windmill-sdk-x.y.z.aar`（聚合层）+ `windmill-<channel>-adapter-*.aar`（渠道适配器，按需集成）。

## Version and source of truth

This reference covers the public Android API represented by the linked integration notes. It does not pin a current AAR version: use the latest SDK release and matching adapter artifacts listed by the official ToBid Android integration documentation. Always verify artifact names, supported channels, permissions, and API signatures against that release before upgrading. Never infer an SDK release number from the repository branch name or this skill's own version.

The initialization guidance below was checked against the SDK repository's latest origin/master (5.6.3 development line) and its Android initialization guide. Other APIs in this Skill have not been audited against that branch.

## Quick Start

```java
import com.windmill.sdk.WindMillAd;
import com.windmill.sdk.WMAdConfig;
import com.windmill.sdk.reward.WMRewardAd;
import com.windmill.sdk.reward.WMRewardAdRequest;
import com.windmill.sdk.reward.WMRewardAdListener;

// 1. 用户同意隐私政策后初始化并启动 SDK
WindMillAd ads = WindMillAd.sharedAds();
ads.setDebugEnable(true); // 生产环境设为 false

WMAdConfig config = new WMAdConfig.Builder().appId("YOUR_APP_ID").build();
ads.init(context.getApplicationContext(), config);
ads.start(new WindMillAd.WindMillAdStartListener() {
    @Override public void onStartSuccess() { /* 可开始请求广告 */ }
    @Override public void onStartFailed(int errorCode, String errorMsg) { /* 处理启动失败 */ }
});

// 2. 加载并展示激励视频（主线程）
WMRewardAdRequest request = new WMRewardAdRequest("PLACEMENT_ID", "USER_ID", null);
WMRewardAd rewardAd = new WMRewardAd(activity, request);
rewardAd.setRewardAdListener(new WMRewardAdListener() {
    @Override public void onVideoAdLoadSuccess(String placementId) {
        if (rewardAd.isReady()) rewardAd.showAd(activity, null);
    }
    // 其余回调见 rewarded-video.md
});
rewardAd.loadAd();

// 3. 页面销毁时释放：onDestroy() 中 rewardAd.destroy()
```

## Module Index

| 模块 | 文件 | 内容 |
|------|------|------|
| 集成配置 | [setup.md](setup.md) | AAR 依赖、AndroidManifest 权限、ProGuard、多渠道适配器引入 |
| 初始化 | [initialization.md](initialization.md) | v5.6.3 起的 init/start 双阶段接口与迁移说明 |
| 版本变化 | [version-changes.md](version-changes.md) | 5.5.6、5.6.0、5.6.3 的接口变化及 5.x 迁移摘要 |
| 隐私合规 | [privacy-compliance.md](privacy-compliance.md) | 个性化/程序化开关、成年与年龄状态、设备信息采集控制、个人信息管理入口 |
| 开屏 | [splash.md](splash.md) | WMSplashAd、loadAdAndShow、失败兜底跳转、超时处理 |
| 激励视频 | [rewarded-video.md](rewarded-video.md) | WMRewardAd、奖励发放时机、服务端激励校验 |
| 插屏 | [interstitial.md](interstitial.md) | WMInterstitialAd、新插屏（视频）回调 |
| Banner | [banner-ads.md](banner-ads.md) | WMBannerView、自动刷新、轮播动画 |
| 原生 | [native-ads.md](native-ads.md) | WMNativeAd、模板/自渲染、bindViewForInteraction、媒体视图 |
| 公共模型 | [common-models.md](common-models.md) | AdInfo、WindMillError、WMRewardInfo、WMAdSourceStatusListener、WMAdFilter、枚举 |
| 错误码 | [error-codes.md](error-codes.md) | ToBid 聚合错误码（800010-800170）、聚合子码与处理策略 |
| 三方渠道错误码 | [third-party-error-codes.md](third-party-error-codes.md) | Sigmob、穿山甲、优量汇、百度、快手及其他渠道错误码；按渠道来源定位 |
| 日志排查 | [log-debugging.md](log-debugging.md) | 日志开启、logcat tag 与模块、加载链路阅读、按现象排查（初始化/无填充/不可展示/不到账/渲染）、提单信息 |

## Package Map（包名速查）

| 功能 | 类 |
|------|-----|
| SDK 入口 | `com.windmill.sdk.WindMillAd` / `WMAdConfig` / `WMCustomController` |
| 开屏 | `com.windmill.sdk.splash.WMSplashAd` / `WMSplashAdRequest` / `WMSplashAdListener` |
| 激励视频 | `com.windmill.sdk.reward.WMRewardAd` / `WMRewardAdRequest` / `WMRewardAdListener` / `WMRewardInfo` |
| 插屏 | `com.windmill.sdk.interstitial.WMInterstitialAd` / `WMInterstitialAdRequest` / `WMInterstitialAdListener` |
| Banner | `com.windmill.sdk.banner.WMBannerView` / `WMBannerAdRequest` / `WMBannerAdListener` |
| 原生 | `com.windmill.sdk.natives.WMNativeAd` / `WMNativeAdRequest` / `WMNativeAdData` / `WMNativeAdLoadListener` |
| 公共 | `com.windmill.sdk.models.AdInfo`、`com.windmill.sdk.WindMillError`、`WMAdSourceStatusListener`、`WMAdFilter` |

## Ad Lifecycle（所有广告格式通用）

1. 完成隐私授权后依次调用 `init(context, config)` 与 `start(listener)`；确认 `isStartSuccess() == true` 后再请求广告
2. 构造 `XxxAdRequest(placementId, userId, options)`
3. `new XxxAd(activity, request)` 创建实例（构造要求 Activity，SDK 内部弱引用持有）
4. **先** `setXxxAdListener(...)` **再** `loadAd()` —— 加载事件从 loadAd 即开始回调
5. 加载成功回调后，确认 `isReady()` 再 `showAd(...)`（开屏可用 `loadAdAndShow(container)` 一步完成）
6. 处理展示/点击/关闭/奖励回调
7. `onDestroy()` 中 `destroy()` 并将引用置空

## Common Patterns

### 预加载
提前 `loadAd()`，需要展示时 `isReady()` 通过后 `showAd()`；本次展示关闭后立即预加载下一次。

### 错误处理
所有失败回调携带 `WindMillError`（`getErrorCode()` / `getExtraErrorCode()` / `getMessage()`）。按错误码决定重试或兜底策略，详见 [error-codes.md](error-codes.md)。

### 开屏兜底
`onSplashAdFailToLoad`、`onSplashAdFailToPresent`、`onSplashClosed` 三处都必须跳转主界面，另加超时 Handler 双保险。见 [splash.md](splash.md)。

### Banner 自动刷新
`setAutoScroll()` 开启后按瀑布流策略周期自动刷新；页面不可见时 `disableAutoScroll()`，销毁时必须 `destroy()`（内部持有定时器）。见 [banner-ads.md](banner-ads.md)。

### 广告缓存与诊断
`checkValidAdCaches()` 查询有效缓存；`getLoadFailMessages()` 聚合本次加载各渠道失败原因；`getAdInfo()` 取当前最高 eCPM 广告信息（广告对象级方法，各格式均有）。

## Log Debugging

广告不出、初始化失败、激励不到账时先看 [log-debugging.md](log-debugging.md)。要点：

1. **SDK 日志默认不输出**，先 `setDebugEnable(true)` 再复现；logcat tag 统一为 `ToBid`，模块以 `[模块名]` 区分。
2. 失败先取三件套：`getErrorCode()` → `getExtraErrorCode()` → `ad.getLoadFailMessages()`，再对照 [error-codes.md](error-codes.md)。
3. 按现象（初始化 / 无填充 / 不可展示 / 激励不到账 / 渲染异常）走对应排查清单；提单需附完整 debug 日志与 SDK 版本、activeId。

## Common Mistakes

1. **showAd 前未检查 isReady()** → 800132 无可用广告（无填充或素材过期）。
2. **加载结果未返回就重复 loadAd** → 800060，同一实例需等成功/失败回调后再加载。
3. **onDestroy 未调 destroy()** → 内存泄漏；Banner 还会残留刷新定时器。
4. **开屏失败/关闭无兜底跳转** → 用户卡死在启动页。
5. **未初始化成功就请求广告** → 800010 聚合SDK未初始化。
6. **原生自渲染未调 bindViewForInteraction()** → 点击无响应、无曝光/点击统计。
7. **混淆未 keep `com.windmill.**` / `com.czhj.**` / `com.sigmob.**`** → SDK 内部反射与序列化类崩溃。
8. **激励视频重复发奖** —— 在 `onVideoRewarded` 置标记、`onVideoAdClosed` 统一发放且只发一次；开启服务端激励校验时以服务端回调为准（800135 表示该广告源不支持客户端兜底）。
9. **子线程调用广告 API** —— 加载/展示/销毁必须在主线程。
10. **展示已过期广告** → 800133；展示前用 `checkValidAdCaches()` 确认缓存有效性。
11. **构造广告对象时传 Application Context** → 子错误码 140，必须传 Activity。
12. **漏引渠道适配器目录** → 800040 未找到对应渠道适配器，按 [setup.md](setup.md) 检查 `libs/AdNetworks/<channel>`。

## 参考资源

- 官方文档: https://doc.sigmob.com/
- 开发者平台: https://dash.sigmob.com
- Demo 项目: https://github.com/Sigmob/ToBidDemo-Android

升级或处理版本相关问题时，先从官方文档导航进入当前 ToBid Android 集成说明，并以实际下载的 SDK/适配器版本为准；本 Skill 的 `metadata.version` 是文档版本，不是 SDK 版本。
