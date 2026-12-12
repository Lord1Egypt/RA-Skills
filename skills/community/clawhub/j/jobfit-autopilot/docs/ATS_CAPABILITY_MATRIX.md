# ATS Capability Matrix

状态以可重复代码测试为准；`Ready / gated` 表示实现了 Gate、显式授权与成功验证路径，不代表已经对真实岗位提交。

| Capability | Feishu | Beisen V0.1 | Moka |
| --- | --- | --- | --- |
| Detect | ✅ URL/source | ✅ URL/source（含北方华创样本） | Planned |
| Discover jobs | ✅ 浏览器响应捕获 | ✅ 公开列表捕获 | Planned |
| Parse JD | ✅ | ✅ 详情页 `GetJobAdInfo` | Planned |
| Fill basic profile | Ready / gated | Not implemented | Planned |
| Education | Ready / gated | Not implemented | Planned |
| Project repeater | Ready / gated | Not implemented | Planned |
| Resume upload | Ready / gated（仅 manifest 显式文件） | Not implemented | Planned |
| Required-field audit | ✅ Gate + 登录后字段审计接口 | Partial（只读结构检查） | Planned |
| Dry run | ✅ | ✅ | Planned |
| Auto submit | Ready / gated，默认关闭 | ❌ | ❌ |

## Gate 规则

飞书真实提交只能在 `dry_run: false`、`auto_submit: true`、岗位策略合格、文件版本/hash 合格、必填项完成、无校验错误、无敏感/声明/验证码阻塞，且 ATS 成功信号已验证的前提下发生。任何一项失败均为 `BLOCKED`；验证码、登录和需要确认的字段为 `paused_need_user`。