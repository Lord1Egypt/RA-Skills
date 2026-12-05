# 初始化与全局配置（Initialization）

## Overview

SDK 入口为单例 `com.windmill.sdk.WindMillAd`。Android SDK **v5.6.3 起**将初始化与启动拆分为 `init(context, config)` 和 `start(listener)`：前者保存配置，后者真正启动 SDK。用户同意隐私授权后再调用 `init()`；所有广告请求必须等到 `onStartSuccess()` 或确认 `isStartSuccess()` 为 true。

## WindMillAd

```java
import com.windmill.sdk.WindMillAd;

WindMillAd ads = WindMillAd.sharedAds(); // 获取单例
```

### 初始化并启动（v5.6.3 起）

```java
WMAdConfig config = new WMAdConfig.Builder()
        .appId("YOUR_APP_ID")
        .build();

// 在用户完成隐私授权后调用。建议传 Application Context。
ads.init(context.getApplicationContext(), config);

// 建议仅在主进程且应用前台时启动。等待成功回调后再请求广告。
ads.start(new WindMillAd.WindMillAdStartListener() {
    @Override
    public void onStartSuccess() {
        // SDK 已启动，可以请求广告
    }

    @Override
    public void onStartFailed(int errorCode, String errorMsg) {
        // 检查启动错误码及错误信息
    }
});
```

### 方法列表

| 方法 | 说明 |
|------|------|
| `sharedAds()` | 获取单例实例 |
| `init(Context, WMAdConfig)` | 保存初始化配置；config 中必须通过 Builder 设置有效 appId。此调用本身不会启动 SDK。v5.6.3 起使用。 |
| `start(WindMillAdStartListener)` | 启动 SDK；建议仅在主进程且前台调用。v5.6.3 起使用。 |
| `isStartSuccess()` | 是否启动成功；请求广告前检查。v5.6.3 起使用。 |
| `startWithAppId(Context, String appId, WMAdConfig, WindMillAdInitListener)` | 旧版一体式初始化并启动接口，v5.6.3 起标记废弃，保留兼容。 |
| `isInit()` / `isInitSuccess()` | 旧状态方法，v5.6.3 起标记废弃；语义等同 `isStartSuccess()`。 |
| `setDebugEnable(boolean)` | 调试日志开关，tag `ToBid` |
| `setUserId(String)` | 设置用户 ID（激励视频服务端校验等场景使用） |
| `setUserAge(int)` / `setAdult(boolean)` | 年龄与成年状态，详见[隐私合规](privacy-compliance.md) |
| `setPersonalizedAdvertisingOn(boolean)` / `setProgrammaticRecommendOn(boolean)` | 个性化与程序化推荐开关，详见[隐私合规](privacy-compliance.md) |
| `setUserGDPRConsentStatus(WindMillConsentStatus)` / `setIsAgeRestrictedUser(WindMillUserAgeStatus)` | GDPR 与年龄限制状态，详见[隐私合规](privacy-compliance.md) |
| `setSupportMultiProcess(boolean)` | 多进程支持 |
| `requestPermission(Activity)` | 统一申请运行时权限（PHONE_STATE/FINE_LOCATION/WRITE_EXTERNAL_STORAGE） |
| `getSdkVersion()` | SDK 版本号 |
| `openPrivacyView(Context)` | 打开个人信息查询与删除页面 |

## WMAdConfig

Builder 模式构建，传入 `init(context, config)`：

```java
WMAdConfig config = new WMAdConfig.Builder()
        .appId("YOUR_APP_ID")
        .customController(new WMCustomController() { ... }) // 隐私控制器
        .enableVersionExt(true)                             // 版本号附带扩展信息
        .addOptions(map)                                    // 扩展参数
        .build();
```

| Builder 方法 | 说明 |
|------|------|
| `appId(String)` | 设置 App ID |
| `customController(WMCustomController)` | 设置隐私数据控制器 |
| `enableVersionExt(boolean)` | `getVersionName()` 是否返回扩展版本 |
| `addOptions(Map<String, Object>)` | 附加扩展参数 |

## WMCustomController（隐私数据控制）

设备信息许可及自定义数据的完整说明见[隐私合规模块](privacy-compliance.md#设备信息采集控制)。以下仅展示可覆写方法速查。

抽象类，所有方法均有默认实现（默认允许 / 返回 null），按需覆写：

```java
new WMCustomController() {
    @Override public boolean isCanUseLocation() { return false; }   // 禁止 SDK 主动定位
    @Override public Location getLocation() { return null; }        // 禁用时由宿主传入位置
    @Override public boolean isCanUseAndroidId() { return true; }   // 允许使用 AndroidId
    @Override public String getAndroidId() { return null; }         // 或宿主传入
    @Override public boolean isCanUseOaid() { return true; }        // 允许获取 OAID
    @Override public String getDevOaid() { return null; }           // 或宿主传入 OAID
    @Override public boolean isCanUseAppList() { return true; }     // 应用安装列表
    @Override public boolean isCanUseWriteExternal() { return true; }
    @Override public boolean isCanUseSensor() { return true; }      // 传感器（摇一摇等）
    @Override public boolean isCanUseSimOperator() { return true; } // 运营商信息
    @Override public boolean isCanUseSpaceSize() { return true; }   // 存储空间信息
    @Override public boolean isCanUsePermissionRecordAudio() { return true; } // 录音权限
}
```

| 方法 | 默认 | 说明 |
|------|------|------|
| `isCanUseLocation()` / `getLocation()` | true / null | 是否允许定位；禁用时宿主可传入位置 |
| `isCanUseAndroidId()` / `getAndroidId()` | true / null | AndroidId 采集控制与宿主透传 |
| `isCanUseOaid()` / `getDevOaid()` | true / null | OAID 采集控制与宿主透传 |
| `isCanUseAppList()` / `getInstalledPackages()` | true / null | 应用列表采集控制与宿主透传 |
| `isCanUseWriteExternal()` | true | 写外部存储权限使用 |
| `isCanUsePermissionRecordAudio()` | true | 录音权限使用（部分互动广告） |
| `isCanUseSpaceSize()` | true | 存储空间信息采集 |
| `isCanUseSensor()` | true | 传感器信息采集 |
| `isCanUseSimOperator()` / `getDevSimOperatorCode()` / `getDevSimOperatorName()` | true / null / null | 运营商信息采集与宿主透传 |

## 隐私合规

个性化、程序化推荐、年龄状态、GDPR 与设备信息许可配置请统一参考[隐私合规模块](privacy-compliance.md)。

## v5.6.3 迁移与注意事项

1. **先完成隐私授权，再调用 init()**。该方法仅保存配置，不启动插件、Core 或设备信息采集。
2. **调用顺序为 init(context, config) → start(listener)**。只有 onStartSuccess() 表示可以请求广告；单独调用 init() 不代表 SDK 可用。也可用 isStartSuccess() 检查启动状态。
3. init() 要求 context、config 和 config 中的 appId 有效；参数无效时会抛出 IllegalArgumentException。建议使用 Application Context。
4. 建议只调用一次 start()，并在主进程、应用前台调用。启动失败经 onStartFailed(errorCode, errorMsg) 返回；SDK 源码显示失败后允许再次尝试启动。
5. 启动过程中重复调用 start() 会失败回调；启动成功后重复调用会成功回调。启动中或已成功后调用 init() 不会替换配置。
6. startWithAppId(...) 在 v5.6.3 起废弃但仍可兼容旧接入；新接入迁移为 WMAdConfig.Builder().appId(appId)、init(context, config)、start(listener)。
7. **WMCustomController 一旦设置作用于全局**，请在初始化时一次性配好。
