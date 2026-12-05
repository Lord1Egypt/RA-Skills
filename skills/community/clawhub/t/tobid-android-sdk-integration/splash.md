# 开屏广告（Splash）

## Overview

开屏广告在应用启动时全屏展示。SDK 负责加载与渲染，倒计时与跳过按钮由三方渠道 SDK 实现。**核心要求：任何失败路径都必须兜底跳转主界面，不能阻塞用户进入 App。**

## 类与包

```java
import com.windmill.sdk.splash.WMSplashAd;
import com.windmill.sdk.splash.WMSplashAdRequest;
import com.windmill.sdk.splash.WMSplashAdListener;
```

## Quick Start

```java
WMSplashAdRequest request = new WMSplashAdRequest("PLACEMENT_ID", "USER_ID", null);
WMSplashAd splashAd = new WMSplashAd(activity, request);

// 先设置监听器，再加载
splashAd.setSplashAdListener(new WMSplashAdListener() { ... });

// 一步式：加载成功即展示到指定容器
splashAd.loadAdAndShow(adContainer);

// 页面销毁时
// onDestroy(): splashAd.destroy();
```

## WMSplashAd

### 构造方法

```java
WMSplashAd(Activity activity, WMSplashAdRequest adRequest)
```

### 方法列表

| 方法 | 说明 |
|------|------|
| `loadAdAndShow(ViewGroup adContainer)` | 加载成功后直接展示（推荐启动页场景） |
| `loadAdOnly()` | 仅预加载 |
| `showAd(ViewGroup adContainer)` | 展示已预加载的广告 |
| `isReady()` | 是否有可展示广告 |
| `destroy()` | 释放资源（onDestroy 必调） |
| `setSplashAdListener(WMSplashAdListener)` | 设置广告事件监听 |
| `setAdSourceStatusListener(WMAdSourceStatusListener)` | 设置广告源（渠道）状态监听 |
| `setFilter(WMAdFilter)` | 设置广告过滤规则 |
| `setCustomGroup(HashMap<String, String>)` | 设置自定义分组（流量分组实验） |
| `setActivityChannelFilterList(Set<Integer>)` | 渠道过滤 |
| `setAutoLoadListener(WMAutoAdLoadListener)` | 自动加载结果监听 |
| `checkValidAdCaches()` | 获取有效缓存 `List<AdInfo>` |
| `getLoadFailMessages()` | 获取各渠道加载失败原因汇总 |

### WMSplashAdRequest 构造

```java
// 基础
new WMSplashAdRequest(String placementId, String userId, Map<String, Object> options)
// 控制是否自动隐藏
new WMSplashAdRequest(String placementId, String userId, Map<String, Object> options, boolean disableAutoHideAd)
// 完整（开屏底部品牌区展示应用名/简介时使用）
new WMSplashAdRequest(String placementId, String userId, Map<String, Object> options,
                      String appTitle, String appDesc, boolean disableAutoHideAd)
```

另支持 `setAppTitle(String)` / `setAppDesc(String)` / `setDisableAutoHideAd(boolean)`。

## WMSplashAdListener

| 回调 | 时机 |
|------|------|
| `onSplashAdSuccessLoad(String placementId)` | 加载成功 |
| `onSplashAdFailToLoad(WindMillError, String placementId)` | 加载失败 —— **必须兜底跳转** |
| `onSplashAdSuccessPresent(AdInfo)` | 展示成功 |
| `onSplashAdFailToPresent(WindMillError, String placementId)` | 展示失败 —— **必须兜底跳转** |
| `onSplashAdClicked(AdInfo)` | 广告被点击 |
| `onSplashClosed(AdInfo)` | 广告关闭/倒计时结束 —— **跳转主界面** |

## 完整示例

```java
public class SplashActivity extends Activity {

    private WMSplashAd splashAd;
    private ViewGroup adContainer;
    private final Handler timeoutHandler = new Handler(Looper.getMainLooper());
    private final Runnable goMainRunnable = this::goToMainActivity;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_splash);
        adContainer = findViewById(R.id.splash_container);

        // 5s 超时双保险，防止回调异常时卡死启动页
        timeoutHandler.postDelayed(goMainRunnable, 5000);

        if (!WindMillAd.sharedAds().isInitSuccess()) {
            goToMainActivity();
            return;
        }
        initSplashAd();
    }

    private void initSplashAd() {
        WMSplashAdRequest request = new WMSplashAdRequest("PLACEMENT_ID", "USER_ID", null);
        splashAd = new WMSplashAd(this, request);
        splashAd.setSplashAdListener(new WMSplashAdListener() {
            @Override public void onSplashAdSuccessLoad(String placementId) { }
            @Override public void onSplashAdFailToLoad(WindMillError error, String placementId) {
                goToMainActivity(); // 兜底
            }
            @Override public void onSplashAdSuccessPresent(AdInfo adInfo) { }
            @Override public void onSplashAdFailToPresent(WindMillError error, String placementId) {
                goToMainActivity(); // 兜底
            }
            @Override public void onSplashAdClicked(AdInfo adInfo) { }
            @Override public void onSplashClosed(AdInfo adInfo) {
                goToMainActivity();
            }
        });
        splashAd.loadAdAndShow(adContainer);
    }

    private void goToMainActivity() {
        timeoutHandler.removeCallbacks(goMainRunnable);
        if (isFinishing()) return;
        startActivity(new Intent(this, MainActivity.class));
        finish();
    }

    @Override
    protected void onDestroy() {
        timeoutHandler.removeCallbacksAndMessages(null);
        if (splashAd != null) {
            splashAd.destroy();
            splashAd = null;
        }
        super.onDestroy();
    }
}
```

## Important Notes

1. **三处跳转缺一不可**：`onSplashAdFailToLoad`、`onSplashAdFailToPresent`、`onSplashClosed` 都必须进入主界面。
2. **超时双保险**：渠道回调异常丢失时，超时 Handler 保证用户不被卡死；注意 `goToMainActivity` 要防重入（removeCallbacks + isFinishing 判断）。
3. **未初始化成功直接进主页**：`isInitSuccess()` 为 false 时不要发起加载。
4. **预加载场景**：可用 `loadAdOnly()` 提前加载，启动时 `isReady()` 后 `showAd(container)`。
5. **`disableAutoHideAd=true`** 表示广告不自动关闭，需宿主自行控制关闭时机（配合自定义跳过逻辑）。
6. **Activity 泄漏防护**：SDK 内部对 Activity 弱引用持有，但宿主仍必须在 `onDestroy` 调 `destroy()`。
