# 插屏广告（Interstitial）

## Overview

全屏插页式广告（含视频插屏），适合关卡结束、页面切换等自然停顿点展示。

## 类与包

```java
import com.windmill.sdk.interstitial.WMInterstitialAd;
import com.windmill.sdk.interstitial.WMInterstitialAdRequest;
import com.windmill.sdk.interstitial.WMInterstitialAdListener;
```

## Quick Start

```java
WMInterstitialAdRequest request = new WMInterstitialAdRequest("PLACEMENT_ID", "USER_ID", null);
WMInterstitialAd interstitialAd = new WMInterstitialAd(activity, request);
interstitialAd.setInterstitialAdListener(new WMInterstitialAdListener() { ... });
interstitialAd.loadAd();

// 展示
if (interstitialAd.isReady()) {
    interstitialAd.showAd(activity, null);
}

// onDestroy(): interstitialAd.destroy();
```

## WMInterstitialAd

### 构造方法

```java
WMInterstitialAd(Activity activity, WMInterstitialAdRequest adRequest)
```

### 方法列表

| 方法 | 说明 |
|------|------|
| `loadAd()` | 加载广告 |
| `isReady()` | 是否有可展示广告 |
| `showAd(Activity, HashMap<String, String> options)` | 展示广告 |
| `destroy()` | 释放资源（onDestroy 必调） |
| `setInterstitialAdListener(WMInterstitialAdListener)` | 设置广告事件监听 |
| `setAdSourceStatusListener(WMAdSourceStatusListener)` | 广告源（渠道）状态监听 |
| `setAutoAdLoadListener(WMAutoAdLoadListener)` | 自动加载结果监听 |
| `setFilter(WMAdFilter)` | 广告过滤规则 |
| `setCustomGroup(HashMap<String, String>)` | 自定义分组 |
| `setActivityChannelFilterList(Set<Integer>)` | 渠道过滤 |
| `checkValidAdCaches()` | 获取有效缓存 `List<AdInfo>` |
| `getLoadFailMessages()` | 各渠道加载失败原因汇总 |

### WMInterstitialAdRequest

```java
new WMInterstitialAdRequest(String placementId, String userId, Map<String, Object> options)
// 可选：控制自动隐藏、品牌区文案
new WMInterstitialAdRequest(String placementId, String userId, Map<String, Object> options, boolean disableAutoHideAd)
new WMInterstitialAdRequest(String placementId, String userId, Map<String, Object> options,
                            String appTitle, String appDesc, boolean disableAutoHideAd)
```

## WMInterstitialAdListener

| 回调 | 时机 |
|------|------|
| `onInterstitialAdLoadSuccess(String placementId)` | 加载成功 |
| `onInterstitialAdLoadError(WindMillError, String placementId)` | 加载失败 |
| `onInterstitialAdPlayStart(AdInfo)` | 展示开始 |
| `onInterstitialAdPlayError(WindMillError, String placementId)` | 展示失败 |
| `onInterstitialAdPlayEnd(AdInfo)` | 播放结束（视频插屏） |
| `onInterstitialAdClicked(AdInfo)` | 广告被点击 |
| `onInterstitialAdClosed(AdInfo)` | 广告关闭 —— 适合在此预加载下一次 |

## 完整示例

```java
public class LevelFinishActivity extends Activity {

    private WMInterstitialAd interstitialAd;

    private void initAd() {
        if (!WindMillAd.sharedAds().isInitSuccess()) return;

        WMInterstitialAdRequest request =
                new WMInterstitialAdRequest("PLACEMENT_ID", "USER_ID", null);
        interstitialAd = new WMInterstitialAd(this, request);
        interstitialAd.setInterstitialAdListener(new WMInterstitialAdListener() {
            @Override public void onInterstitialAdLoadSuccess(String placementId) { }
            @Override public void onInterstitialAdLoadError(WindMillError error, String placementId) { }
            @Override public void onInterstitialAdPlayStart(AdInfo adInfo) { }
            @Override public void onInterstitialAdPlayError(WindMillError error, String placementId) { }
            @Override public void onInterstitialAdPlayEnd(AdInfo adInfo) { }
            @Override public void onInterstitialAdClicked(AdInfo adInfo) { }
            @Override public void onInterstitialAdClosed(AdInfo adInfo) {
                interstitialAd.loadAd(); // 关闭后预加载下一次
            }
        });
        interstitialAd.loadAd();
    }

    public void onLevelFinished() {
        if (interstitialAd != null && interstitialAd.isReady()) {
            interstitialAd.showAd(this, null);
        }
    }

    @Override
    protected void onDestroy() {
        if (interstitialAd != null) {
            interstitialAd.destroy();
            interstitialAd = null;
        }
        super.onDestroy();
    }
}
```

## Important Notes

1. **展示时机选自然停顿点**，避免打断用户操作链路影响留存。
2. **关闭回调中预加载下一次**，保证下次展示零等待。
3. **展示前 isReady() 检查**；素材过期展示返回 800133。
4. **onDestroy 必须 destroy()**。
