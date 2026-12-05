# 公共模型与接口（Common Models）

## AdInfo（com.windmill.sdk.models.AdInfo）

广告信息对象，展示/点击回调中携带，描述当前命中广告的元数据。

| 方法 | 说明 |
|------|------|
| `getPlacementId()` | 聚合广告位 ID |
| `getNetworkId()` | 命中渠道 ID |
| `getNetworkName()` | 命中渠道名称 |
| `getNetworkPlacementId()` | 渠道侧广告位 ID |
| `geteCPM()` | 本次命中 eCPM（注意小写 e） |
| `getCurrency()` | 出价币种 |
| `getBidType()` | 竞价类型 |
| `isHeaderBidding()` | 是否头部竞价（客户端竞价）命中 |
| `getAdType()` | 广告格式类型 |
| `getNetwork_adType()` | 渠道侧广告子类型 |
| `getUserId()` | 请求时传入的 userId |
| `getLoadId()` | 本次加载 ID（问题排查用） |
| `getScene()` | 展示场景 |
| `getOptions()` | 请求时透传的 options |

## WindMillError（com.windmill.sdk.WindMillError）

错误接口，所有失败回调的错误参数均实现该接口。

| 方法 | 说明 |
|------|------|
| `getErrorCode()` | 聚合层错误码（800010-800170，见 error-codes.md） |
| `getExtraErrorCode()` | 二级错误码字符串（渠道侧错误码或聚合子码，如 110/140），无则返回 null |
| `getMessage()` | 错误描述 |

## WMAdSourceStatusListener（com.windmill.sdk.WMAdSourceStatusListener）

瀑布流各广告源（渠道）粒度状态监听，全广告格式通用，用于观察每个渠道的竞价与加载情况。

| 回调 | 时机 |
|------|------|
| `onAdSourceBiddingStart(AdInfo)` | 广告源开始竞价 |
| `onAdSourceBiddingSuccess(AdInfo)` | 广告源竞价成功 |
| `onAdSourceBiddingFailed(AdInfo, WindMillError)` | 广告源竞价失败 |
| `onAdSourceLoadStart(AdInfo)` | 广告源开始加载 |
| `onAdSourceLoadSuccess(AdInfo)` | 广告源加载成功 |
| `onAdSourceLoadFailed(AdInfo, WindMillError)` | 广告源加载失败 |

```java
rewardAd.setAdSourceStatusListener(new WMAdSourceStatusListener() {
    @Override public void onAdSourceBiddingStart(AdInfo adInfo) { }
    @Override public void onAdSourceBiddingSuccess(AdInfo adInfo) { }
    @Override public void onAdSourceBiddingFailed(AdInfo adInfo, WindMillError error) { }
    @Override public void onAdSourceLoadStart(AdInfo adInfo) { }
    @Override public void onAdSourceLoadSuccess(AdInfo adInfo) { }
    @Override public void onAdSourceLoadFailed(AdInfo adInfo, WindMillError error) { }
});
```

## WMAutoAdLoadListener

自动加载结果监听（开屏/激励/插屏/Banner/原生均支持 `setAuto(Ad)LoadListener`）。

| 回调 | 时机 |
|------|------|
| `onAutoAdLoadSuccess(String placementId)` | 自动加载成功 |
| `onAutoAdLoadFail(WindMillError, String placementId)` | 自动加载失败 |

## WMAdFilter（com.windmill.sdk.WMAdFilter）

链式广告过滤规则构建器（按广告属性过滤不想要的广告源），各广告对象通过 `setFilter(...)` 设置。

```java
WMAdFilter filter = new WMAdFilter()
        .equalTo("key", "value")
        .or()
        .greaterThan("ecpm", "10");
ad.setFilter(filter);
```

| 方法 | 说明 |
|------|------|
| `equalTo(String key, String value)` | 等于 |
| `in(String key, List values)` | 包含于 |
| `greaterThan` / `greaterThanEqual` / `lessThan` / `lessThanEqual` | 数值比较 |
| `and()` / `or()` | 条件组合 |

## 枚举

### WindMillConsentStatus（GDPR 同意状态）

`UNKNOWN(0)` / `ACCEPT(1)` / `DENIED(2)`，通过 `WindMillAd.setUserGDPRConsentStatus(...)` 设置。

### WindMillUserAgeStatus（年龄限制状态）

`WindAgeRestrictedStatusUnknown(0)` / `WindAgeRestrictedStatusYES(1)` / `WindAgeRestrictedStatusNO(2)`，通过 `WindMillAd.setIsAgeRestrictedUser(...)` 设置。

## 各广告对象通用方法速查

以下方法在 WMSplashAd / WMRewardAd / WMInterstitialAd / WMNativeAd / WMBannerView 上均可用：

| 方法 | 说明 |
|------|------|
| `isReady()` | 是否有可展示广告（Banner 另有展示态语义） |
| `destroy()` | 释放资源 |
| `setAdSourceStatusListener(...)` | 渠道级状态监听 |
| `setFilter(WMAdFilter)` | 广告过滤 |
| `setCustomGroup(HashMap<String, String>)` | 自定义分组（AB 实验/流量分组） |
| `setActivityChannelFilterList(Set<Integer>)` | 按渠道 ID 过滤 |
| `checkValidAdCaches()` | 有效缓存列表 `List<AdInfo>` |
| `getLoadFailMessages()` | 本次加载各渠道失败原因汇总（排查无填充时首选） |
