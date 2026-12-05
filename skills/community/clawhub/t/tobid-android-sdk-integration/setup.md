# 集成配置（Setup）

## Overview

ToBid Android SDK 以 AAR 文件分发：1 个聚合层 AAR（`windmill-sdk-x.y.z.aar`）+ 每个广告渠道 1 个适配器 AAR（`windmill-<channel>-adapter-*.aar`）+ 渠道自有三方 SDK。全部放入宿主工程 `libs` 目录后通过 `fileTree` 引入，无 Maven 远程依赖。

## Gradle 依赖

```groovy
dependencies {
    // 聚合 SDK 本体（直接放 libs/ 根目录）
    implementation fileTree(dir: 'libs', include: ['*.aar'])

    // 按需引入渠道：适配器 AAR + 该渠道三方 SDK 同置于 libs/AdNetworks/<channel>/
    implementation fileTree(include: ['*.jar', '*.aar'], dir: 'libs/AdNetworks/csj')       // 穿山甲
    implementation fileTree(include: ['*.jar', '*.aar'], dir: 'libs/AdNetworks/gdt')       // 优量汇
    implementation fileTree(include: ['*.jar', '*.aar'], dir: 'libs/AdNetworks/kuaishou')  // 快手
    implementation fileTree(include: ['*.jar', '*.aar'], dir: 'libs/AdNetworks/baidu')     // 百度
    implementation fileTree(include: ['*.jar', '*.aar'], dir: 'libs/AdNetworks/huawei')    // 华为
    // 其他渠道目录名：meishu / mercury / qumeng / taptap / billowlink / klevin /
    // octopus / xbid / honor / vivo / oppo / mimo / huawei-lite / adscope 等
}
```

注意事项：

- **聚合层 AAR 不内含任何三方渠道 SDK**。漏引渠道目录运行时返回 800040（ERROR_ADAPTER_NOT_FIND）。
- 华为、荣耀等渠道的三方 SDK 可能需要额外 Maven 仓库（`developer.huawei.com/repo/`、`developer.hihonor.com/repo`），以各渠道接入文档为准。
- support 库与 AndroidX 宿主均可集成。
- 适配器 AAR 命名规范：`windmill-<channel>-adapter-<adapterVer>-<sdkVer>-release.aar`。升级 SDK 时聚合层与全部适配器**成套替换**，版本混用可能触发子错误码 111（NOT_MATCH_ADAPTER，渠道适配器版本不兼容）。

## AndroidManifest 权限

```xml
<!-- 必需 -->
<uses-permission android:name="android.permission.INTERNET" />
<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />

<!-- 可选（影响广告填充率与 eCPM，按合规要求声明） -->
<uses-permission android:name="android.permission.READ_PHONE_STATE" />
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />
<uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />
```

运行时权限可在初始化后统一申请：

```java
// 申请 READ_PHONE_STATE / ACCESS_FINE_LOCATION / WRITE_EXTERNAL_STORAGE（未授权的项）
WindMillAd.requestPermission(activity);
```

## ProGuard / R8 规则

```proguard
-dontwarn com.sigmob.**
-keep class com.sigmob.** { *; }
-dontwarn com.czhj.**
-keep class com.czhj.** { *; }
-dontwarn com.windmill.**
-keep class com.windmill.** { *; }
```

- 三个包必须 keep：SDK 内部存在反射调用与 protobuf 序列化类，混淆后会出现 `VerifyError` / 反射失败类崩溃。
- 各三方渠道 SDK 的混淆规则以对应渠道官方文档为准。

## 验证集成

1. 初始化日志：`WindMillAd.sharedAds().setDebugEnable(true)` 后过滤 logcat tag `ToBid`。
2. 初始化失败回调 `onInitFailed(errorCode, errorMsg)`：errorCode=-1 多为 appId 为空或重复初始化。
3. 广告请求失败时先查 [error-codes.md](error-codes.md)，并用 `ad.getLoadFailMessages()` 查看各渠道详细失败原因。
