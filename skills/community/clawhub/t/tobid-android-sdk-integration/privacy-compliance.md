# 隐私合规配置

本指南按 SDK v5.6.3 开发线的 ToBid Android 隐私设置文档、WMCustomController 源码与官方 Demo 整理。请将用户的授权和选择保存在宿主应用中，并依用户选择设置 SDK；不要把示例中的 true 当成适用于所有应用的默认同意。

## 推荐接入顺序

1. 展示并完成宿主应用的隐私告知与授权流程，读取用户当前选择。
2. 将个性化、程序化推荐、成年状态等选择同步给 WindMillAd。
3. 用 WMCustomController 配置设备信息采集许可和需要由宿主提供的信息。
4. 把 WMAdConfig 传入 init(context, config)，在用户同意隐私授权后调用 start(listener)。
5. 等待 onStartSuccess() 后再请求广告。用户更改可动态调整的开关时，依据新选择更新 SDK。

```java
WindMillAd ads = WindMillAd.sharedAds();

// 从应用隐私授权和用户设置读取，不要硬编码成同意。
ads.setAdult(userIsAdult);
ads.setPersonalizedAdvertisingOn(personalizedAllowed);
ads.setProgrammaticRecommendOn(programmaticAllowed);

WMAdConfig config = new WMAdConfig.Builder()
        .appId("YOUR_APP_ID")
        .customController(new WMCustomController() {
            @Override public boolean isCanUseLocation() { return allowLocation; }
            @Override public Location getLocation() { return userProvidedLocation; }
            @Override public boolean isCanUseAndroidId() { return allowAndroidId; }
            @Override public String getAndroidId() { return userProvidedAndroidId; }
            @Override public boolean isCanUseOaid() { return allowOaid; }
            @Override public String getDevOaid() { return userProvidedOaid; }
            @Override public boolean isCanUseAppList() { return allowInstalledApps; }
            @Override public List<PackageInfo> getInstalledPackages() { return userProvidedPackages; }
            @Override public boolean isCanUseWriteExternal() { return allowExternalStorage; }
            @Override public boolean isCanUsePermissionRecordAudio() { return allowRecordAudio; }
            @Override public boolean isCanUseSpaceSize() { return allowSpaceInfo; }
            @Override public boolean isCanUseSensor() { return allowSensors; }
            @Override public boolean isCanUseSimOperator() { return allowSimOperator; }
            @Override public String getDevSimOperatorCode() { return userProvidedOperatorCode; }
            @Override public String getDevSimOperatorName() { return userProvidedOperatorName; }
        })
        .build();

ads.init(context.getApplicationContext(), config);
ads.start(startListener);
```

上例中的 allow...、userProvided... 和 startListener 是宿主应用自己的变量。若不提供某项设备信息，返回 null；若禁止 SDK 主动采集，应覆写对应许可方法返回 false。设备信息自定义控制器属于 WMAdConfig，应在初始化前配置完整。

## 个性化与程序化推荐

```java
ads.setPersonalizedAdvertisingOn(personalizedAllowed);
ads.setProgrammaticRecommendOn(programmaticAllowed);
```

- setPersonalizedAdvertisingOn(boolean)：设置个性化广告/推荐许可。官方隐私说明称该设置在 App 单次运行生命周期内有效。
- setProgrammaticRecommendOn(boolean)：设置是否允许程序化广告推荐。master 文档说明默认值为 true，SDK 初始化后、请求广告前设置即可；设置后即时生效，无需重新初始化，并会通知已集成渠道更新推荐策略。
- 两者是不同控制项，应分别映射到宿主应用中对应的用户选择，不要互相替代。

## 成年状态与年龄相关状态

```java
ads.setAdult(userIsAdult); // 是否成年
ads.setUserAge(userAge);   // 如业务拥有且需要提供年龄信息
```

setAdult(boolean) 用于同步是否成年。涉及儿童隐私或年龄限制要求时，还应按适用规则设置 setIsAgeRestrictedUser(WindMillUserAgeStatus...)；枚举含 WindAgeRestrictedStatusYES、NO、Unknown 等状态。只传真实且有依据的状态，未知时不要擅自标成成年或不受限制。

GDPR 适用时，通过 setUserGDPRConsentStatus(WindMillConsentStatus.ACCEPT / DENIED / UNKNOWN) 提供 GDPR 状态。setUserAge 是年龄信息，setAdult 是成年标记，setIsAgeRestrictedUser 是年龄限制状态，按业务和法规语义分别使用。

## 设备信息采集控制

WMCustomController 中各许可方法在 SDK 当前实现的默认值为 true，透传数据方法默认返回 null。需要关闭某项主动采集时覆写为 false；若用户已授权且宿主可以合法提供相应值，可在配对的数据方法返回宿主取得的信息。不要只覆写数据方法而漏掉许可开关。

| 信息类别 | 主动采集许可 | 宿主提供的数据 | 用途/注意 |
|---|---|---|---|
| 位置 | isCanUseLocation() | getLocation() | 禁止 SDK 主动获取时可按授权情况提供 Location |
| Android ID | isCanUseAndroidId() | getAndroidId() | 禁止 SDK 主动读取时，可按授权情况透传 |
| OAID | isCanUseOaid() | getDevOaid() | 可关闭 SDK 获取并由宿主透传 |
| 已安装应用列表 | isCanUseAppList() | getInstalledPackages() | 返回类型 List<PackageInfo> |
| 外部存储写入 | isCanUseWriteExternal() | — | 控制 SDK 是否使用 WRITE_EXTERNAL_STORAGE |
| 录音权限 | isCanUsePermissionRecordAudio() | — | 控制 SDK 在声明且授权情况下使用录音权限 |
| 存储空间 | isCanUseSpaceSize() | — | 总量与可用空间；官方说明支持 SDK 5.0.2 及以上 |
| 传感器 | isCanUseSensor() | — | 设备传感器信息；官方说明支持 SDK 5.0.2 及以上 |
| 运营商 | isCanUseSimOperator() | getDevSimOperatorCode() / getDevSimOperatorName() | 关闭主动查询时可按授权情况透传编码和名称 |

示例：关闭 OAID 和应用列表主动采集，其他许可也应按实际隐私选择设置：

```java
new WMCustomController() {
    @Override public boolean isCanUseOaid() { return false; }
    @Override public String getDevOaid() { return authorizedOaidFromHost; }
    @Override public boolean isCanUseAppList() { return false; }
    @Override public List<PackageInfo> getInstalledPackages() { return null; }
};
```

接口控制会将隐私配置透传给已集成渠道，但不保证所有渠道的每项采集都能仅靠聚合 SDK 关闭。若渠道仍采集对应信息，按该渠道最新合规文档或运营支持要求单独配置。

## 个人信息管理入口

SDK 启动成功后，可在应用设置或隐私页面提供个人信息查询/删除入口：

```java
WindMillAd.sharedAds().openPrivacyView(activity);
```

传入有效的 Activity Context。该页面用于用户查询、修改或删除 SDK 收集的个人信息。

## 易错点

- 不要在用户同意隐私授权前启动 SDK；init() 保存配置，start() 才启动。
- WMCustomController 要随 WMAdConfig 在 init() 前创建完成；启动中或启动成功后修改配置不会替换当前配置。
- 不要将个性化开关、程序化开关和成年状态合并成一个布尔值。
- WMCustomController 的默认许可为 true。合规要求关闭时必须明确覆写为 false，不能依赖默认值。
- 某渠道行为无法通过聚合层隐私接口关闭时，查渠道文档或联系渠道运营，不要宣称聚合层开关覆盖了所有渠道实现。

## 参考

- ToBid 官方文档入口：<https://doc.sigmob.com/>，导航至 Android「高级设置 → 隐私设置」及「初始化说明」。
- 核对基线：SDK 仓库 origin/master 的 v5.6.3 开发线、WMCustomController 与官方 demo-externally 初始化示例。
