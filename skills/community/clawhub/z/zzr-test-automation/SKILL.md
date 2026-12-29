---
name: zzr测试自动化
description: 协调测试数据、zzrPostman调用和 zzrJumpServer，完成后端自测并列出结果。适用于“zzr测试自动化”“帮我自测”“开发完自测一下”“按需求跑一遍测试环境”。
---

# zzr测试自动化

这个技能负责自测编排。HTTP 登录和调用交给 `zzrPostman调用`，测试环境日志交给 `zzrJumpServer`，数据库查询交给 `test-mysql-db`。

## 开始前

```powershell
python "$HOME\.cursor\skills\zzr测试自动化\scripts\run_cases.py" check
```

- Postman 或 JumpServer 未配置时，让用户在本地配置文件中填写，不要在对话里索要密码。
- 登录会话已缓存时直接复用，不要每次先登录。
- OMS 需要动态验证码且没有可用会话、也没有 `totpSecret` 时，再向用户要当前六位验证码。

## 自测流程

1. 根据需求、设计文档或当前改动，确定要验证的 HTTP 接口、服务、泳道标签和预期结果。
2. 先查测试环境里最新可用数据。优先用只读 SQL；表不清楚时先看对应 Mapper 和实体。
3. 没有合适数据时：
   - 完全没有：告诉用户缺什么条件，请用户生成。
   - 有相近数据，只差少量字段：给出带主键条件的 SQL，请用户修改。
   - 只改备注、原因这类低影响字段：先询问用户，同意后再改，并保留改前数据和回滚 SQL。
4. 用 `zzrPostman调用` 发请求。会改业务数据的接口，必须是用户这次明确要测的操作。
5. 检查 HTTP 状态、业务码、关键响应字段。需要时再查数据库，确认落库结果。
6. 接口报错、业务码失败或结果和预期不符时，用响应里的 `traceId` 查对应环境、服务和标签的日志，定位原因。
7. 最后列出测试结果。

## 批量执行

用例已经明确时，写成计划文件再执行：

```json
{
  "gray": "zzr",
  "logEnv": "devd",
  "logTag": "zzr",
  "logService": "order",
  "cases": [
    {
      "name": "订单分页",
      "request": {
        "service": "order",
        "method": "POST",
        "path": "/order/pageData",
        "form": { "page.currentPage": 1, "page.pageSize": 10 }
      },
      "expect": { "http": 200, "code": 0 }
    }
  ]
}
```

```powershell
python "$HOME\.cursor\skills\zzr测试自动化\scripts\run_cases.py" run --plan plan.json --out result.json
```

脚本会调用 Postman 技能。失败用例如果有 `traceId` 和 `logEnv`，会继续查日志。数据库核对和数据准备仍按上面的流程单独做。

## 测试结果

每个用例至少写清：

| 用例 | 数据 | 请求 | 响应 | 数据库 | 日志 | 结论 |
| --- | --- | --- | --- | --- | --- | --- |
| 订单分页 | 使用的订单或查询条件 | 方法、路径、关键参数 | HTTP、业务码、关键字段 | 未查或核对结果 | 未查或失败原因 | 通过 / 失败 / 阻塞 |

阻塞包括：没有测试数据、账号未配置、需要用户生成数据、需要用户确认改数。
