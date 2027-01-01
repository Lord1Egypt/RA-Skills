# scaffold-copy.md — brief → 内容模型 + 微文案规则(0.75)

> 何时读我:手里只有一段需求(brief),要一份能直接渲染的页面内容模型草稿时。
> 最短路径:brief 字段 → scaffold 结构 → 微文案四条 → 命令 → 边界。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## brief 字段

必填:`goal`(一句话目标)、`content`(内容类型数组)、`tone`(语气数组)。
可选:`headline`(主标,≤28 字)、`lead`(导语)、`cta`(按钮文案)、
`points`(段落素材数组)、`facts`(成对事实 `[标签, 值]`)、
`assets`(图版素材数组 `{src,title,meta,alt}`)、`price`(产品世界价格)、`density`、`hero`、`avoid`。

字段越具体,草稿越接近终稿;不填的字段由 scaffold 用确定性句子补齐,保证结构完整、能过 wow 四闸。

## scaffold 做什么

`engine/scaffold.py` 按世界把 brief 变成 `aesthete.doc/1`:

- 图版世界:hero 图 + 5 图 plates 墙 + 索引表 + 手记 + 预约表单;
- 目录世界:plates + 索引表 + 手记 + 方法;
- 产品:plates + 规格表 + 预约看样 + 底部购买条;
- 活动:倒计时 + 日程表 + 讲者 + 现场 + 预约;
- 数据台:KPI + 数据表 + 说明;
- 长文/品牌/文档:文字型结构(分栏 + 年表 / 标志 + 色板 + 字阶 + 用法 / 概览 + 接口 + 代码 + 提示)。

同一 brief + 同一世界 → 字节级同一输出。

## 微文案四条(engine/microcopy.py)

1. **placeholder**:lorem / ipsum / TBD / TODO / 占位 / 待定 / 示例文本 一律 P1 不合格;
2. **generic-cta**:Submit / OK / 提交 / 确定 / 点击这里 / Learn more 等无对象按钮一律 P1;
   正确写法是动词+对象(预约夜展、预约看样、查看文档、查看数据);
3. **apologetic**:错误与空状态不道歉——不写 Oops / Sorry / 抱歉 / 对不起,说清发生了什么、怎么改;
4. 其余(长短、节奏)留人工。

`suggest_cta(brief)` 会按内容关键词给动词式按钮;`copy_audit(doc)` 会遍历整份文档
(跳过 src/code/footer)做以上检查。

## 命令

```bash
python engine/cli.py scaffold --brief engine/examples/brief.json --world nocturne --out doc.json
python engine/cli.py scaffold --brief brief-full.json --world docs --out doc.json
```

退出码 0 需同时满足:render.validate 通过、wow.check PASS、无 P1 文案问题。

## 边界

- scaffold 给的是**草稿结构 + 基础文案**,不是帮你编事实;facts/points 请由你提供真实内容;
- 图像世界的 hero/plates 需要 brief 里带 `assets`(≥3),否则 wow 的主视觉闸不过——这是有意拦截;
- 输出除 footer 外应人工审一遍再发布;footer 的“草稿”字样可在定稿后改。
