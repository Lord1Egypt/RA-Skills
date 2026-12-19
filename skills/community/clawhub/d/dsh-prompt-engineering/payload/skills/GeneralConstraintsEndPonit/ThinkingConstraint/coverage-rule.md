# coverage-rule — 覆盖度判定（v26，沙箱 51+20 实测）

> 由 `chain-exec.md` §7 引用。**硬约束：不得用「是 / 是什么 / ？」作判定信号**——它们是胶水词，只被剥除、不参与任何分支。问句 / 陈述 / 命令 / 碎片句走同一条判定。

## 判定（互斥，先命中先返回）

1. **剥空 → 覆盖**：剥离胶水词与技能自名后无主题词 → 用户问的就是「技能主题本身」，判**覆盖**（例：C# 是什么 → 剥空 → 覆盖 csharp）。
2. **拉丁 / 数字词**（MediatR / async / SSL / 502 / 413 / 137）：主题含拉丁词或 2+ 位数字标识时，任一在技能表面**零命中 → 不覆盖**；全命中 → 覆盖。
3. **纯中文主题词**：
   - 先查**阶段 1 已读的「何时用」列 + 阶段 2 的标题 / frontmatter 描述**（零额外 token）。
   - 零命中再查**中英同义扩展**（映射表见下）在正文的命中。
   - 仍零命中 → **不覆盖**（低置信，按 §7 声明后以通用知识作答，回执标注「低置信」）。

## 主题词提取

- 胶水词（剥除，不参与判定）：`是 / 是什么 / 什么是 / 什么 / ？ / 咋 / 怎么 / 如何 / 为什么 / 有什么 / 报错 / 错误 / 问题 / 排查 / 解决 / 配置 / 区别 / 一下 / 请 / 帮 / 坑 / 吗 / 呢 / 了 / 的 / 东西 / 软件 / 工具` 及人称、虚词。
- 保留状态码与数字标识（`502`、`413`、`137`）；只去真版本号（`v1.2`、`3.5`）。
- 剔除技能自名（slug 各段 + frontmatter `name` 各词）。

## 中英同义映射（一次性常量，约 900B，不按轮计费）

`重启→restart/exit code/crash　容器→container/docker　状态→state/reactiv/store　组件→component　丢了→lost/liability loss
体积→size/bundle　打包→build/bundle　慢→slow/performance/latency　索引→index　查询→query
缓存→cache　流水线→pipeline/workflow　磁盘→disk　满了→full　日志→log　证书→cert/ssl
依赖→depend　顺序→order/sequence　死锁→deadlock　执行计划→execution plan　备份→backup　恢复→restore
多阶段→multi-stage　反代→proxy　响应式→reactiv　绑定→binding　窗口→window　闪退→crash/exception
类型→type　泛型→generic　收窄→narrow　矩阵→matrix　需求文档→prd/requirement　触发→trigger
权限→permission　定时任务→cron　层缓存→layer cache/cache　最小化→minimi　界面→ui/binding`

## 回执格式

```
覆盖度：<技能路径> <字节>B 已读 <比例>%；判定：<覆盖|不覆盖>；依据=<剥空|拉丁命中 n/m|何时用 n|同义命中 n|低置信>
```
判「不覆盖」须紧随「以下内容取自通用知识」。

## 实测（同一真值集，51 训练 + 20 留出）

| 版本 | 训练 | 留出 | 备注 |
|---|---|---|---|
| v4（旧） | 51/51 | 17/20 | 靠「是什么」剥空，陈述句漏判（容器重启 / 组件状态） |
| **v26** | **51/51** | **19/20** | 胶水词剥离 + 同义扩展；唯一失败「打包体积太大」为**已知盲区**：中文零命中 + 同义命中太少（2/8），宁可少判一次覆盖 |
