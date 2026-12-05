# Banner 广告

## Overview

常驻视图广告，以 View 形式嵌入布局。支持按瀑布流策略周期**自动刷新**与多条广告**轮播切换动画**。Banner 内部持有刷新定时器，页面退出必须 `destroy()`。

## 类与包

```java
import com.windmill.sdk.banner.WMBannerView;
import com.windmill.sdk.banner.WMBannerAdRequest;
import com.windmill.sdk.banner.WMBannerAdListener;
```

## Quick Start

```java
WMBannerView bannerView = new WMBannerView(activity);
bannerContainer.addView(bannerView);

bannerView.setBannerAdListener(new WMBannerAdListener() { ... });
bannerView.loadAd(new WMBannerAdRequest("PLACEMENT_ID", "USER_ID", null));

// 页面销毁时
// onDestroy(): bannerView.destroy();
```

## WMBannerView

### 构造方法

```java
WMBannerView(Activity context)
WMBannerView(Activity context, AttributeSet attrs)              // 支持 XML 布局嵌入
WMBannerView(Activity context, AttributeSet attrs, int defStyle)
```

### 方法列表

| 方法 | 说明 |
|------|------|
| `loadAd(WMBannerAdRequest)` | 加载广告 |
| `isReady()` | 是否有可展示广告 |
| `destroy()` | 释放资源（停止定时器，onDestroy 必调） |
| `setBannerAdListener(WMBannerAdListener)` | 设置广告事件监听 |
| `setAdSourceStatusListener(WMAdSourceStatusListener)` | 广告源状态监听 |
| `setAutoScroll()` | 开启自动刷新/轮播 |
| `disableAutoScroll()` | 关闭自动刷新 |
| `setAutoAnimation(boolean)` | 多条广告轮播时是否启用切换动画 |
| `setAutoAdLoadListener(WMAutoAdLoadListener)` | 自动加载结果监听 |
| `setFilter(WMAdFilter)` | 广告过滤规则 |
| `setCustomGroup(HashMap<String, String>)` | 自定义分组 |
| `setActivityChannelFilterList(Set<Integer>)` | 渠道过滤 |
| `checkValidAdCaches()` | 获取有效缓存 `List<AdInfo>` |
| `getLoadFailMessages()` | 各渠道加载失败原因汇总 |

### WMBannerAdRequest

```java
new WMBannerAdRequest(String placementId, String userId, Map<String, Object> options)
```

## WMBannerAdListener

| 回调 | 时机 |
|------|------|
| `onAdLoadSuccess(String placementId)` | 加载成功 |
| `onAdLoadError(WindMillError, String placementId)` | 加载失败 |
| `onAdShown(AdInfo)` | 广告展示 |
| `onAdClicked(AdInfo)` | 广告被点击 |
| `onAdClosed(AdInfo)` | 广告被关闭（部分渠道带关闭按钮） |
| `onAdAutoRefreshed(AdInfo)` | 自动刷新出新广告 |
| `onAdAutoRefreshFail(WindMillError, String placementId)` | 自动刷新失败 |

## 完整示例

```java
public class MainActivity extends Activity {

    private WMBannerView bannerView;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);
        FrameLayout bannerContainer = findViewById(R.id.banner_container);

        if (!WindMillAd.sharedAds().isInitSuccess()) return;

        bannerView = new WMBannerView(this);
        bannerContainer.addView(bannerView);

        bannerView.setBannerAdListener(new WMBannerAdListener() {
            @Override public void onAdLoadSuccess(String placementId) { }
            @Override public void onAdLoadError(WindMillError error, String placementId) { }
            @Override public void onAdShown(AdInfo adInfo) { }
            @Override public void onAdClicked(AdInfo adInfo) { }
            @Override public void onAdClosed(AdInfo adInfo) { }
            @Override public void onAdAutoRefreshed(AdInfo adInfo) { }
            @Override public void onAdAutoRefreshFail(WindMillError error, String placementId) { }
        });

        bannerView.loadAd(new WMBannerAdRequest("PLACEMENT_ID", "USER_ID", null));
        bannerView.setAutoScroll(); // 按平台配置周期自动刷新
    }

    @Override
    protected void onDestroy() {
        if (bannerView != null) {
            bannerView.destroy(); // 停止刷新定时器
            bannerView = null;
        }
        super.onDestroy();
    }
}
```

## Important Notes

1. **页面退出必须 destroy()** —— Banner 内部持有自动刷新定时器，不销毁会持续发起请求并持有 Activity 引用。
2. **页面不可见时可 `disableAutoScroll()`**，返回前台再 `setAutoScroll()`，减少无效请求。
3. **尺寸自适应**：Banner 高度按渠道返回素材比例渲染，容器建议 wrap_content 高度。
4. **XML 嵌入**：可用双参构造直接在布局中声明 `<com.windmill.sdk.banner.WMBannerView .../>`。
5. **onAdClosed 后建议隐藏容器**：部分渠道 Banner 带关闭按钮，用户关闭后应收起广告位。
