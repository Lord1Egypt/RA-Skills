# get_shop_advisor（查询专属开店顾问）

- 命令：`python3 {baseDir}/cli.py get_shop_advisor`
- 类型：**只读**
- 入参：无。身份由 skills-gateway 按商家 AK 自动注入（`__userId__`），禁止向商家索取或传入 `userId` / `merchantId`。
- 下游：源舟工具 `1688_free_workbench_get_shop_advisor`，版本 `1.0.0`（`/api/1688_free_workbench_get_shop_advisor/1.0.0`），HSF `com.alibaba.cbu.sellergrowth.work.WorkWidgetService:1.0.0_PmSellerGrowthService#execute(Long userId, Map params)`。

## 返回结构

`data` 直接平铺以下归一字段（已剥离 `icon` / `conType` / `memberType` / `class` 等内部字段）：

```
hasAdvisor        boolean，是否已分配专属顾问
advisorCount      int，已分配顾问条数
advisors[]        顾问列表：
  advisorType     顾问类型中文名（如 专属开店顾问 / 专属服务顾问）
  serviceScope    服务方向说明（可能缺失）
  nickName        小二花名（可能缺失）
  dingtalkId      钉钉号（可能缺失）
  wangwangId      旺旺号（可能缺失）
  weChatQrCodeUrl 企业微信二维码链接（可能缺失）
servicePhone      官方客服热线（默认兜底 400-800-1688）
dataStatus        仅 hasAdvisor=false 时存在，固定为 "NO_DATA"
```

## 展示与安全边界（强制）

1. **写死固定编排、原样输出**：命令返回的 `markdown` 已严格编排对外文案（固定**先 `1688 官方客服热线` 与工作台「在线客服」，后专属顾问称呼与下方按钮引导**），`success=true` 时直接原样采用该模板输出，仅可依据真实返回值转述，**严禁**编造未返回的手机号、工号、链接或处理时限。
2. **精简去重与禁提回电**：系统会在有可渲染顾问时自动于回复末尾下发原生联系卡片（旺旺 / 钉钉 / 企业微信，点击或悬停即唤起会话/扫码）。因此正文**严禁**再制表、**严禁**展示服务方向（`serviceScope`）、**严禁**输出钉钉号/旺旺号原文、**严禁**贴 `![...]` 企业微信二维码大图，且在本查询/转人工分流中**严禁主动提及或邀约「顾问回电 / 回复要回电」**。
3. **未分配处理**：`success=true` 且 `hasAdvisor=false` 时，先给 `400-800-1688` 与工作台右侧「在线客服」/页面右下角悬浮「客服」入口，再补充告知当前账号暂未分配专属顾问。
4. **查询失败处理**：`success=false`（退出码非 0）表示查询链路暂不可用，**严禁**说成「已核实没有专属顾问」，应按服务暂不可用降级引导拨打 `400-800-1688` 或前往工作台右侧「在线客服」或页面右下角悬浮「客服」入口。
5. **边界区分**：查到专属顾问联系方式 ≠ 已接通真人在线客服，本技能**不提供**「顾问电话回电预约 / 电销线索登记」能力，严禁声称「已为您转接」「已登记顾问回电」或「顾问将马上致电」；即使商家要求回电或电话联系，也只提供本查询返回的专属顾问联系方式与 1688 官方客服入口由商家自行联系。
6. **不露内部字段**：对外回复严禁出现 `hasAdvisor`、`advisorCount`、`dataStatus`、`weChatQrCodeUrl`、`dingtalkId`、`wangwangId`、`servicePhone`、`conType`、`memberType` 等内部字段名或英文枚举。
