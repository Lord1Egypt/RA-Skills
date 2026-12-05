# ToBid Android SDK 版本变化

本模块只记录宿主应用可直接调用的 ToBid Android SDK 公开 API 变化，不涉及 SDK 内部实现、渠道适配器内部接口或第三方渠道 SDK 变化。判断接口是否可用时，以实际接入的 SDK AAR/API 为准。

## 版本接口变化

| 版本 | 接口变化 | 接入影响 |
|---|---|---|
| 5.5.6 | 对比 5.5.5，未发现 ToBid Android SDK 公开 API 方法签名增删。 | 未发现必须进行的公开 API 迁移。 |
| 5.6.0 | Native 新增竞价/最高价缓存相关 API：`WMNativeAd.setNativeSendNoticeListener(WMNativeSendNoticeListener)`、`setNativeLossHighestListener(WMNativeLossHighestListener)`、`getLossHighestNativeAdDataList()`。 | 仅在需要监听原生广告竞价提示、最高价落败信息或读取最高价缓存时使用；不影响普通原生广告加载展示流程。 |
| 5.6.3 | 新增两阶段初始化：`init(Context, WMAdConfig)`、`start(WindMillAdStartListener)`；新增 `isStartSuccess()`、`isConfigured()`。`startWithAppId(...)`、`isInit()`、`isInitSuccess()` 标记 `@Deprecated`，仍保留兼容。 | 新接入建议在 `WMAdConfig.Builder` 设置 `appId`，用户完成隐私授权后调用 `init()`、`start()`，等待 `onStartSuccess()` 再请求广告。升级后旧入口无需立即迁移，但新 API 必须使用包含它们的 SDK AAR。 |

### 5.6.0 Native 新增接口

```java
nativeAd.setNativeSendNoticeListener(sendNoticeListener);
nativeAd.setNativeLossHighestListener(lossHighestListener);
List<WMNativeAdData> highestPriceAds = nativeAd.getLossHighestNativeAdDataList();
```

监听器类型为 `WMNativeSendNoticeListener` 和 `WMNativeLossHighestListener`。这些接口用于 Native 的竞价通知/最高价缓存相关场景；如目标 SDK AAR 中不存在对应类型或方法，不要只凭版本字符串假设可用，应检查实际 SDK 包或 API 文档。

### 5.6.3 初始化迁移

旧调用：

```java
ads.startWithAppId(context, appId, config, initListener);
```

新调用：

```java
WMAdConfig config = new WMAdConfig.Builder()
        .appId(appId)
        .build();
ads.init(context.getApplicationContext(), config);
ads.start(new WindMillAd.WindMillAdStartListener() {
    @Override public void onStartSuccess() {
        // SDK 已启动，现在可以请求广告
    }

    @Override public void onStartFailed(int errorCode, String errorMsg) {
        // 记录错误并按启动失败处理
    }
});
```

- `init()` 保存配置，不表示 SDK 已可请求广告；`start()` 才真正启动。
- `isStartSuccess()` 是新版启动状态检查；旧 `isInit()` / `isInitSuccess()` 在 5.6.3 起废弃，保留“启动成功”语义。`isConfigured()` 只表示有效 Context 与 AppId 已准备好，不代表启动成功。
- 旧 `startWithAppId(...)` 和 `WindMillAdInitListener` 继续可用。迁移新接口时须使用包含新方法的 5.6.3 或更新 SDK 制品。
- 初始化授权时序、重复调用和参数校验详见 [initialization.md](initialization.md)；隐私配置详见 [privacy-compliance.md](privacy-compliance.md)。

## 5.x 系列迁移参考（早期 5.x API 重命名）

以下为仓库迁移文档记录的 5.x 前后 API 命名调整。它们是跨版本系列迁移提示，不代表这些变化都在 5.5.6 首次引入。

| 广告类型 | 旧接口 | 5.x 接口 |
|---|---|---|
| Reward | `setRewardedAdListener()` / `show()` | `setRewardAdListener()` / `showAd()` |
| Banner | `setAdListener()` | `setBannerAdListener()` |
| Interstitial | `show()` | `showAd()` |
| Splash | 带 `WMSplashAdListener` 参数的构造函数 | 移除该构造参数，通过 listener setter 配置回调 |
| Native | `WMNativeAdData` | `WMCustomNativeAdData` |
| Native | `loadAd(NativeAdLoadListener)` | `loadAd(int adCount)`；通过 `setNativeAdListener()` 设置 listener |
| Native | `NativeADMediaListener`、`WMDislikeInteractionCallback` | `WMNativeADMediaListener`、`DislikeInteractionCallback` |
| Native request | `WMNativeAdRequest(placementId, userId, adCount, options)` | `WMNativeAdRequest(placementId, userId, options)` |
| Custom Adapter | `notifyBiddingResult(boolean, String, Map)` | `notifyBiddingResult(WMBidResult)` |

## 核对来源

- SDK 仓库 release tags：`tag_release_5.5.6`、`tag_release_5.6.0`、`tag_release_5.6.3`。
- SDK 仓库 `ReadMe/Android/迁移至5.x版本/README.md`。
- 对外 API 源码：`sdk/src/main/java/com/windmill/sdk/WindMillAd.java`、`sdk/src/main/java/com/windmill/sdk/natives/WMNativeAd.java`。
