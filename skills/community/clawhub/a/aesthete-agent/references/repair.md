# repair.md — L4 修复适配器(0.73)

> 何时读我:L1/L2 报了问题,想把“发现”直接变成可复查的字面补丁,而不是手工改 CSS 时。
> 最短路径:发现映射 → 干跑 → 应用 → 复检 → 边界。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 它做什么

L1 只说“哪里不合格”。L4 把每类发现翻成一条**字面补丁**:

| 发现 | 补丁 |
|---|---|
| font-floor(<12px) | `<style>` 内的 font/font-size 提到 12px |
| tap-target(<44px) | 对应类加 `min-height:44px`;导航链接改 inline-flex |
| overflow-el | 对应标签/类加 `max-width:100%;line-height:1.3` |
| gradient | 含 `gradient()` 的 background 声明改 `transparent` |
| shadow | `box-shadow` 改 `none` |
| radius(>2px) | `border-radius` 改 `0` |
| 图片未懒加载 | 首图以外的 `<img>` 补 `loading="lazy"` |

补丁只动 **CSS 声明与 img 属性**,不碰文字内容——修复不能靠删内容“修到通过”。

## 用法

```bash
python engine/repair.py page.html                 # 干跑:只给计划与修后预览
python engine/repair.py page.html --apply         # 备份 .bak → 应用 → 复检
python engine/repair.py page.html --width 390 --height 844 --accent "#A84632"
```

输出 JSON:`applied`(应用的补丁类型)、`rounds`(每轮发现数/补丁)、`after`(修后 P1/P2
与剩余发现)。最多 3 轮,无新补丁即停。

实测:一张同时有 10px 字号、渐变按钮、阴影、12px 圆角、未懒加载图片的坏页,
一轮 5 条补丁后 P1/P2 归零。

## 边界

- 只修“可字面修复”的问题;版式结构、内容缺失、审美判断不在 L4 范围。
- 补丁针对**生成后的页面**;真正的修复应回到源(内容模型/kit),否则下次渲染会回退。
  所以 L4 的定位是“快速止血 + 给出改法”,不是替代源码修改。
- 临时测量文件必须以 `.html` 结尾——浏览器按扩展名决定渲染方式,`.bak`/`.tmp` 会被当纯文本,
  量出来的结果完全不同(0.73 实测踩过)。
- 应用前一定有 `.bak`;CI 里建议只跑干跑,把 `after` 当门禁。
