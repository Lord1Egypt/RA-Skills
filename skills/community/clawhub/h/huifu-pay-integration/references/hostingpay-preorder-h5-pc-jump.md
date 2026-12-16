# H5/PC 托管预下单的客户端跳转

已有 H5/PC 托管项目继续调用 `POST /v2/trade/hosting/payment/preorder`，使用 H5 Request 并保持 `pre_order_type="1"`。需要让客户端在同一笔预下单中选择支付宝或微信时，在请求 `data` 顶层加 `aggre_scene_type="aggr_pre_order"`，按场景提供 `app_data`、`miniapp_data`。[官方字段表](https://paas.huifu.com/partners/api/doc/cpjs/api_cpjs_hosting.md)

## 目录

- [按客户端入口选择跳转方式](#客户端入口)
- SDK 示例：[Java](#java)、[PHP](#php)、[Python](#python)

## 客户端入口

| 客户端入口 | 请求准备 | 同步预下单成功后使用的值 |
| --- | --- | --- |
| 普通 H5、PC、动态二维码 | 沿用现有 `hosting_data`，可省略三个聚合扩展字段 | `data.jump_url`，直接打开或生成二维码 |
| 客户端选择支付宝 | 聚合标记与适用的 `app_data`。返回 App 时传编码后的 `app_schema`，托管支付宝小程序时传其 `appid` | 解码 `aggr_pre_order_data` 后的 `alipay_jump_url` |
| 微信外部网页、短信、App 等经 Scheme 拉起小程序 | 聚合标记与 `miniapp_data.need_scheme="Y"`。使用自有渠道时填真实 `seq_id` | 外层集合中 `miniapp_data` 解码后的 `scheme_code` |
| 汇付微信插件 | 聚合标记与 `miniapp_data.need_scheme="N"`，省略 `seq_id` | `scheme_code` 为空是预期结果。保留 `pre_order_id` 及实际返回的 `gh_id`、`path` 等，按已接入插件的调用约定拉起 |

`trans_type` 指定托管收银台支持的交易类型；单值直达支付页，多个英文逗号分隔的值或未指定时进入收银台。传该字段时同时提供 `hosting_data.request_type`（H5 为 `M`，PC 为 `P`）。`multi_pay_way_flag` 控制已选择支付方式后能否切换。这两个开关都与取聚合跳转回参的标记分别配置。插件的具体调用签名未在本接口给出。

以下三个片段复用各自语言已初始化的 SDK、已校验的 H5 Request 或 PHP `params`。保留原请求的日期、流水、金额、项目号、回调与原有扩展。参数 `aggregate` 表示业务是否选择聚合跳转；两组可选对象来自上表的场景配置。H5 请求表明确 `app_data` 与 `miniapp_data` 均为 String(2000) 的 JSON 对象字符串。每个提供的对象在 SDK 边界序列化一次。字段条件见[请求原子页](hostingpay-preorder-h5-pc-request.md)，响应类型见[同步返回原子页](hostingpay-preorder-h5-pc-response.md)。

示例向前端返回 `jump_url`、`pre_order_id` 及可用的渠道入口。微信小程序仅返回实收到的 `gh_id`、`path`、`scheme_code`，插件模式保留空字符串。缺少所选渠道参数时可提示不可用，或提供通用收银台入口。不得用示例或拼接字符串替代返回链接。预下单受理、跳转或插件回调都不更新支付终态。

## Java

初始化及七个 H5 字段 setter 见[Java 适配层](hostingpay-java-adapter.md)和[H5/PC 总览](hostingpay-preorder-h5-pc.md)。`BasePayClient.request(request, false)` 返回业务数据 Map。以下片段使用项目已有的 Jackson `ObjectMapper`。

```java
static ObjectNode launchObject(JsonNode value, ObjectMapper mapper) throws IOException {
    JsonNode decoded = value.isTextual() ? mapper.readTree(value.textValue()) : value;
    if (decoded == null || !decoded.isObject()) {
        throw new IOException("跳转参数应为 JSON 对象");
    }
    return (ObjectNode) decoded;
}

static ObjectNode sendH5Preorder(V2TradeHostingPaymentPreorderH5Request request,
        boolean aggregate, Map<String, String> appData, Map<String, String> miniappData,
        ObjectMapper mapper) throws Exception {
    if (aggregate) {
        request.addExtendInfo("aggre_scene_type", "aggr_pre_order");
        if (appData != null) {
            request.addExtendInfo("app_data", mapper.writeValueAsString(appData));
        }
        if (miniappData != null) {
            String scheme = miniappData.get("need_scheme");
            if (!("Y".equals(scheme) || "N".equals(scheme)) ||
                    ("N".equals(scheme) && miniappData.containsKey("seq_id"))) {
                throw new IllegalArgumentException("请核对微信跳转方式及插件的 seq_id");
            }
            request.addExtendInfo("miniapp_data", mapper.writeValueAsString(miniappData));
        }
    }
    Map<String, Object> data = BasePayClient.request(request, false);
    if (data == null || !"00000000".equals(data.get("resp_code"))) {
        throw new IllegalStateException("预下单未受理");
    }
    ObjectNode business = mapper.valueToTree(data);
    if (!business.path("jump_url").isTextual() || !business.path("pre_order_id").isTextual()) {
        throw new IOException("缺少预下单标识或跳转链接");
    }
    ObjectNode targets = mapper.createObjectNode();
    targets.set("jump_url", business.get("jump_url"));
    targets.set("pre_order_id", business.get("pre_order_id"));
    if (aggregate && business.hasNonNull("aggr_pre_order_data")) {
        ObjectNode channels = launchObject(business.get("aggr_pre_order_data"), mapper);
        if (channels.hasNonNull("alipay_jump_url")) {
            targets.set("alipay_jump_url", channels.get("alipay_jump_url"));
        }
        if (channels.hasNonNull("miniapp_data")) {
            ObjectNode mini = launchObject(channels.get("miniapp_data"), mapper);
            targets.set("miniapp_data", mini.retain("gh_id", "path", "scheme_code"));
        }
    }
    return targets;
}
```

## PHP

采用[PHP 适配层](hostingpay-php-adapter.md)的 loader 完成初始化并加载 H5 Request。函数接收原请求的业务参数数组，SDK 对象从 `getRspDatas()['data']` 提供业务数据；代码先检查 SDK 错误和信封结构。

```php
use BsPaySdk\core\BsPayClient;
use BsPaySdk\request\V2TradeHostingPaymentPreorderH5Request;

function launchObject($value): stdClass {
    $decoded = is_string($value) ? json_decode($value, false, 512, JSON_THROW_ON_ERROR) : $value;
    if (!$decoded instanceof stdClass) {
        throw new UnexpectedValueException('跳转参数应为 JSON 对象');
    }
    return $decoded;
}

function sendH5Preorder(BsPayClient $client, array $params, bool $aggregate,
                        ?array $appData, ?array $miniappData): array {
    if ($aggregate) {
        $params['aggre_scene_type'] = 'aggr_pre_order';
        if ($appData !== null) {
            $params['app_data'] = json_encode($appData, JSON_THROW_ON_ERROR);
        }
        if ($miniappData !== null) {
            $scheme = $miniappData['need_scheme'] ?? null;
            if (!in_array($scheme, ['Y', 'N'], true) ||
                ($scheme === 'N' && array_key_exists('seq_id', $miniappData))) {
                throw new InvalidArgumentException('请核对微信跳转方式及插件的 seq_id');
            }
            $params['miniapp_data'] = json_encode($miniappData, JSON_THROW_ON_ERROR);
        }
    }
    $request = new V2TradeHostingPaymentPreorderH5Request();
    $result = $client->postRequest(['funcCode' => $request->getFunctionCode(), 'params' => $params]);
    if ($result === null || $result->isError()) {
        throw new RuntimeException('SDK 请求或响应验签失败');
    }
    $envelope = $result->getRspDatas();
    if (!is_array($envelope) || !is_array($envelope['data'] ?? null)) {
        throw new UnexpectedValueException('SDK 响应结构异常');
    }
    $data = $envelope['data'];
    if (($data['resp_code'] ?? null) !== '00000000' || !isset($data['jump_url'], $data['pre_order_id'])) {
        throw new UnexpectedValueException('无法取得已受理的预下单');
    }
    $targets = ['jump_url' => $data['jump_url'], 'pre_order_id' => $data['pre_order_id']];
    if ($aggregate && isset($data['aggr_pre_order_data'])) {
        $channels = launchObject($data['aggr_pre_order_data']);
        if (isset($channels->alipay_jump_url)) {
            $targets['alipay_jump_url'] = $channels->alipay_jump_url;
        }
        if (isset($channels->miniapp_data)) {
            $mini = get_object_vars(launchObject($channels->miniapp_data));
            $keys = array_flip(['gh_id', 'path', 'scheme_code']);
            $targets['miniapp_data'] = (object) array_intersect_key($mini, $keys);
        }
    }
    return $targets;
}
```

## Python

初始化及 H5 Request 的基础属性见[Python 适配层](hostingpay-python-adapter.md)和[普通预下单示例](hostingpay-python-scenarios.md)。`dg-sdk 2.0.28` 的 H5 Request 用 `.post(extend_infos)` 发送请求；按协议签名并验证通过的成功响应直接返回业务数据字典。SDK 在无签名、格式错误或 HTTP 异常时也可能返回其他形态，不能从这些返回中取出内层 `data` 继续跳转。

```python
import json


def launch_object(value):
    decoded = json.loads(value) if isinstance(value, str) else value
    if not isinstance(decoded, dict):
        raise ValueError("跳转参数应为 JSON 对象")
    return decoded


def send_h5_preorder(request, extensions, *, aggregate=False, app_data=None, miniapp_data=None):
    params = dict(extensions)
    if aggregate:
        params["aggre_scene_type"] = "aggr_pre_order"
        if app_data is not None:
            params["app_data"] = json.dumps(app_data, ensure_ascii=False)
        if miniapp_data is not None:
            scheme = miniapp_data.get("need_scheme")
            if scheme not in ("Y", "N") or (scheme == "N" and "seq_id" in miniapp_data):
                raise ValueError("请核对微信跳转方式及插件的 seq_id")
            params["miniapp_data"] = json.dumps(miniapp_data, ensure_ascii=False)
    data = request.post(params)
    if not isinstance(data, dict) or "data" in data or data.get("resp_code") != "00000000":
        raise ValueError("无法取得已受理的预下单")
    targets = {"jump_url": data["jump_url"], "pre_order_id": data["pre_order_id"]}
    if aggregate and data.get("aggr_pre_order_data") is not None:
        channels = launch_object(data["aggr_pre_order_data"])
        if channels.get("alipay_jump_url") is not None:
            targets["alipay_jump_url"] = channels["alipay_jump_url"]
        if channels.get("miniapp_data") is not None:
            mini = launch_object(channels["miniapp_data"])
            targets["miniapp_data"] = {key: mini[key] for key in ("gh_id", "path", "scheme_code") if key in mini}
    return targets
```

例如，现有 H5 Request 传 `aggregate=True, miniapp_data={"need_scheme": "N"}` 可请求微信插件参数；需要同时提供支付宝入口时再传适用的 `app_data`。接入外部网页的 Scheme 拉起时改用 `"Y"`；普通 H5 保留默认 `aggregate=False`。验签通知或查单确认终态的处理见[托管支付通知](hostingpay-async-webhook.md)与[托管交易查询](hostingpay-query-payment-status-query.md)。
