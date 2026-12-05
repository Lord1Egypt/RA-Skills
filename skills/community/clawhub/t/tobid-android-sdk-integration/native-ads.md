# 原生广告（Native / 信息流）

## Overview

信息流广告，支持**模板渲染**（SDK 渲染好 View 直接使用）与**自渲染**（宿主自定义布局，SDK 提供素材数据）两种模式。自渲染模式必须调用 `bindViewForInteraction()` 注册可点击区域，否则无曝光/点击统计。

## 类与包

```java
import com.windmill.sdk.natives.WMNativeAd;
import com.windmill.sdk.natives.WMNativeAdRequest;
import com.windmill.sdk.natives.WMNativeAdData;
import com.windmill.sdk.natives.WMNativeAdLoadListener;
```

## Quick Start

```java
WMNativeAdRequest request = new WMNativeAdRequest("PLACEMENT_ID", "USER_ID", null);
WMNativeAd nativeAd = new WMNativeAd(activity, request);

nativeAd.setNativeAdLoadListener(new WMNativeAdLoadListener() {
    @Override
    public void onFeedAdLoad(List<WMNativeAdData> list, String placementId) {
        if (list != null && !list.isEmpty()) renderAd(list.get(0));
    }
    @Override
    public void onError(WindMillError error, String placementId) { }
});

nativeAd.loadAd(1); // 参数为请求条数

// onDestroy(): nativeAd.destroy();
```

## WMNativeAd

### 方法列表

| 方法 | 说明 |
|------|------|
| `loadAd(int adCount)` | 加载广告，参数为请求条数 |
| `destroy()` | 释放资源（onDestroy 必调） |
| `getNativeADDataList()` | 获取已加载的广告数据列表 |
| `setNativeAdLoadListener(WMNativeAdLoadListener)` | 设置加载监听 |
| `setAdSourceStatusListener(WMAdSourceStatusListener)` | 广告源状态监听 |
| `setAutoLoadListener(WMAutoAdLoadListener)` | 自动加载结果监听 |
| `setFilter(WMAdFilter)` | 广告过滤规则 |
| `setCustomGroup(HashMap<String, String>)` | 自定义分组 |
| `setActivityChannelFilterList(Set<Integer>)` | 渠道过滤 |
| `checkValidAdCaches()` | 获取有效缓存 `List<AdInfo>` |
| `getLoadFailMessages()` | 各渠道加载失败原因汇总 |

### WMNativeAdLoadListener

| 回调 | 时机 |
|------|------|
| `onFeedAdLoad(List<WMNativeAdData>, String placementId)` | 加载成功 |
| `onError(WindMillError, String placementId)` | 加载失败 |

## WMNativeAdData（广告数据）

### 模式判断

| 方法 | 说明 |
|------|------|
| `isExpressAd()` | 是否模板渲染广告 |
| `isNativeDrawAd()` | 是否 Draw 视频流类型 |
| `getAdInfo()` | 获取 AdInfo（eCPM、渠道名等） |

### 素材获取

| 方法 | 说明 |
|------|------|
| `getTitle()` / `getDesc()` / `getCTAText()` | 标题 / 描述 / 按钮文案 |
| `getIconUrl()` | 图标 URL |
| `getImageUrlList()` | 图片 URL 列表 `List<String>` |
| `getImageList()` | 图片对象列表 `List<WMImage>` |
| `getAdLogo()` | 广告标识 Bitmap |
| `getVideoWidth()` / `getVideoHeight()` | 视频尺寸 |
| `getAdChoice()` | 广告标识 View（合规要求展示） |

### 渲染与绑定

| 方法 | 说明 |
|------|------|
| `render()` | 渲染模板广告 |
| `getExpressAdView()` | 获取模板广告 View（render 后调用） |
| `bindViewForInteraction(Context, View, List<View> clickableViews, List<View> creativeViews, View disLikeView)` | **自渲染必调**：绑定点击区域与 dislike 按钮 |
| `bindMediaView(Context, ViewGroup)` | 绑定视频媒体容器（视频素材必调） |
| `bindImageViews(Context, List<ImageView>, int defaultImageRes)` | 绑定图片视图 |
| `setInteractionListener(NativeAdInteractionListener)` | 曝光/点击/渲染结果监听 |
| `setMediaListener(WMNativeADMediaListener)` | 视频播放监听 |
| `setDislikeInteractionCallback(Activity, WMDislikeInteractionCallback)` | 用户负反馈（不喜欢）回调 |
| `setVideoMute(boolean)` | 视频静音 |

### NativeAdInteractionListener（自渲染交互回调）

| 回调 | 时机 |
|------|------|
| `onADExposed(AdInfo)` | 广告曝光 |
| `onADClicked(AdInfo)` | 广告被点击 |
| `onADRenderSuccess(AdInfo, View, float width, float height)` | 渲染成功 |
| `onADError(AdInfo, WindMillError)` | 渲染/播放错误 |

### WMNativeADMediaListener（视频播放回调）

`onVideoLoad()` / `onVideoStart()` / `onVideoPause()` / `onVideoResume()` / `onVideoCompleted()` / `onVideoError(WindMillError)`

## 完整示例

```java
private void renderAd(WMNativeAdData adData) {
    if (adData.isExpressAd()) {
        // 模板渲染：SDK 返回完整 View
        adData.render();
        View expressView = adData.getExpressAdView();
        if (expressView != null) {
            adContainer.removeAllViews();
            adContainer.addView(expressView);
        }
    } else {
        // 自渲染：宿主布局 + SDK 素材
        View nativeView = LayoutInflater.from(this).inflate(R.layout.layout_native_ad, adContainer, false);

        ((TextView) nativeView.findViewById(R.id.ad_title)).setText(adData.getTitle());
        ((TextView) nativeView.findViewById(R.id.ad_desc)).setText(adData.getDesc());

        // 视频素材需绑定媒体容器
        ViewGroup mediaContainer = nativeView.findViewById(R.id.ad_media);
        adData.bindMediaView(this, mediaContainer);

        // 必须注册可点击区域，否则无点击响应与统计
        List<View> clickableViews = new ArrayList<>();
        clickableViews.add(nativeView.findViewById(R.id.ad_cta));
        clickableViews.add(nativeView.findViewById(R.id.ad_media));
        adData.bindViewForInteraction(this, nativeView, clickableViews, null, null);

        adData.setInteractionListener(new WMNativeAdData.NativeAdInteractionListener() {
            @Override public void onADExposed(AdInfo adInfo) { }
            @Override public void onADClicked(AdInfo adInfo) { }
            @Override public void onADRenderSuccess(AdInfo adInfo, View view, float w, float h) { }
            @Override public void onADError(AdInfo adInfo, WindMillError error) { }
        });

        adContainer.removeAllViews();
        adContainer.addView(nativeView);
    }
}
```

## Important Notes

1. **自渲染必须调 `bindViewForInteraction()`**：未绑定则点击无响应，且曝光/点击无统计（影响结算）。
2. **模板广告先 `render()` 再 `getExpressAdView()`**。
3. **视频素材必须 `bindMediaView()`**，并用 `setMediaListener` 监听播放状态。
4. **列表场景复用**：广告对象为一次性数据，列表滚动复用 ViewHolder 时需重新 bind。
5. **请求数量**：`loadAd(adCount)` 一次请求多条（信息流分页场景），返回数量可能少于请求数量。
6. **onDestroy 必须 destroy()**。
