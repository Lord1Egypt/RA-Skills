# 激励视频广告（Rewarded Video）

## Overview

全屏视频广告，用户完整观看后获得奖励。**奖励发放以 `onVideoRewarded` 回调为准；若开启服务端激励校验，以服务端回调为最终依据（部分广告源不支持客户端兜底展示，见 800135）。**

## 类与包

```java
import com.windmill.sdk.reward.WMRewardAd;
import com.windmill.sdk.reward.WMRewardAdRequest;
import com.windmill.sdk.reward.WMRewardAdListener;
import com.windmill.sdk.reward.WMRewardInfo;
```

## Quick Start

```java
WMRewardAdRequest request = new WMRewardAdRequest("PLACEMENT_ID", "USER_ID", null);
WMRewardAd rewardAd = new WMRewardAd(activity, request);
rewardAd.setRewardAdListener(new WMRewardAdListener() { ... });
rewardAd.loadAd();

// 展示（如按钮点击时）
if (rewardAd.isReady()) {
    rewardAd.showAd(activity, null);
}

// onDestroy(): rewardAd.destroy();
```

## WMRewardAd

### 构造方法

```java
WMRewardAd(Activity activity, WMRewardAdRequest adRequest)
```

### 方法列表

| 方法 | 说明 |
|------|------|
| `loadAd()` | 加载广告 |
| `isReady()` | 是否有可展示广告 |
| `showAd(Activity, HashMap<String, String> options)` | 展示广告 |
| `destroy()` | 释放资源（onDestroy 必调） |
| `setRewardAdListener(WMRewardAdListener)` | 设置广告事件监听 |
| `setAdSourceStatusListener(WMAdSourceStatusListener)` | 广告源（渠道）状态监听 |
| `setAutoAdLoadListener(WMAutoAdLoadListener)` | 自动加载结果监听 |
| `setFilter(WMAdFilter)` | 广告过滤规则 |
| `setCustomGroup(HashMap<String, String>)` | 自定义分组 |
| `setActivityChannelFilterList(Set<Integer>)` | 渠道过滤 |
| `checkValidAdCaches()` | 获取有效缓存 `List<AdInfo>` |
| `getLoadFailMessages()` | 各渠道加载失败原因汇总 |

### WMRewardAdRequest

```java
new WMRewardAdRequest(String placementId, String userId, Map<String, Object> options)
```

`userId` 建议传真实用户 ID：开启服务端激励校验时用于校验归属。

## WMRewardAdListener

| 回调 | 时机 |
|------|------|
| `onVideoAdLoadSuccess(String placementId)` | 加载成功 |
| `onVideoAdLoadError(WindMillError, String placementId)` | 加载失败 |
| `onVideoAdPlayStart(AdInfo)` | 开始播放 |
| `onVideoAdPlayError(WindMillError, String placementId)` | 播放失败 |
| `onVideoAdPlayEnd(AdInfo)` | 播放结束 |
| `onVideoAdClicked(AdInfo)` | 广告被点击 |
| `onVideoRewarded(AdInfo, WMRewardInfo)` | **满足奖励条件（发奖依据）** |
| `onVideoAdClosed(AdInfo)` | 广告关闭 |

## WMRewardInfo

| 方法 | 说明 |
|------|------|
| `isReward()` | 是否达成奖励 |
| `getTrans_id()` | 聚合侧交易 ID |
| `getThird_trans_id()` | 渠道侧交易 ID |
| `getUser_id()` | 请求时传入的 userId |
| `getCustomData()` | 服务端激励校验透传的自定义数据 `Map<String, Object>` |

## 奖励发放最佳实践

```java
private volatile boolean rewardGranted = false;

@Override
public void onVideoRewarded(AdInfo adInfo, WMRewardInfo rewardInfo) {
    if (rewardInfo != null && rewardInfo.isReward()) {
        rewardGranted = true; // 只置标记，不在这里直接发奖
    }
}

@Override
public void onVideoAdClosed(AdInfo adInfo) {
    if (rewardGranted) {
        grantRewardToUser(); // 关闭时统一发放，保证只发一次
        rewardGranted = false;
    }
    rewardAd.loadAd(); // 预加载下一次
}
```

- 播放开始时重置标记：`onVideoAdPlayStart` 中 `rewardGranted = false`。
- 开启服务端激励校验时，客户端回调仅作 UI 参考，最终发奖以服务端回调为准。

## Important Notes

1. **showAd 前必须 isReady()**，否则可能回调 800132。
2. **loadAd 期间不要重复 loadAd**（800060）；在成功/失败回调后再发起下一次加载。
3. **展示即消耗**：同一实例广告展示一次后即失效，需重新 loadAd。
4. **onDestroy 必须 destroy()**，防止内存泄漏与回调悬空。
5. **检查缓存有效性**：预加载后长时间未展示，展示前用 `checkValidAdCaches()` 确认（过期广告展示返回 800133）。
6. **主线程调用**：loadAd / showAd / destroy 均在主线程执行。
