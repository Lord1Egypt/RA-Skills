# 公众号排版组件库 —— 餐饮线描促销风

> **使用说明**：本组件库为「餐饮线描促销风」主题，所有组件使用内联样式，可直接复制粘贴到微信公众号编辑器。
>
> **设计风格**：鹅黄色底、手绘线框、贴纸标签、气球/云朵/草丛感装饰、红色价格锚点。适合餐饮开业、美食上新、门店活动、节日促销、会员充值等营销长图式文章。
>
> **平台限制**：禁止 `<style>`、`<script>`、`<div>`、`class`、`id`、`position:fixed/absolute/sticky`、`display:grid`、CSS 变量和外部字体；所有文字节点必须用 `<span leaf="">` 包裹。

---

## 设计变量速查表

```
主题名称：餐饮线描促销风
主题 ID：theme-food-line-promo
主色：#FFD84D（鹅黄）
辅助色：#F45B69（促销红）
装饰绿：#7AC943
装饰蓝：#35A7FF
粉色底：#FFD6DF
深字色：#222222
正文色：#333333
次要文字：#7A5B2E
边框色：#222222
浅底色：#FFF9E8
背景色：#FFF5CF
正文下划线：border-bottom:3px solid #FFD84D;font-weight:700;
字体偏好：pingfang
设计技巧：手绘线框, 贴纸标签, 价格锚点, 长图分段, 插画装饰
风格特征：活泼可爱, 促销感强, 手作感, 适合移动端长图
适用场景：餐饮开业, 美食上新, 门店活动, 会员充值, 节日促销
圆角偏好：大圆角
阴影偏好：轻硬阴影
```

## 组件 1 全局容器

```html
<section style="max-width:677px;margin:0 auto;background:#FFF5CF;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#333333;line-height:1.8;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 所有组件放在这里 -->
</section>
```

## 组件 2 开业招牌封面 handdrawn-hero

```html
<section style="margin:0 0 34px;background:#FFF5CF;padding:20px 18px 24px;">
  <section style="display:flex;align-items:center;justify-content:space-between;margin-bottom:18px;">
    <section style="display:flex;align-items:center;">
      <span style="display:inline-flex;width:34px;height:34px;border-radius:50%;background:#F45B69;color:#FFFFFF;font-size:11px;font-weight:900;align-items:center;justify-content:center;margin-right:8px;"><span leaf="">新店</span></span>
      <span style="font-size:13px;color:#F45B69;font-weight:900;letter-spacing:1px;"><span leaf="">{{品牌名}}</span></span>
    </section>
    <span style="display:inline-block;background:#FFFFFF;border:2px solid #222222;border-radius:999px;padding:4px 11px;font-size:11px;color:#222222;font-weight:900;box-shadow:3px 3px 0 #FFD84D;"><span leaf="">限时活动</span></span>
  </section>
  <section style="background:#FFF9E8;border:2px solid #222222;border-radius:20px;padding:24px 20px;text-align:center;box-shadow:6px 6px 0 #FFD84D;">
    <p style="font-size:13px;color:#7A5B2E;margin:0 0 8px;font-weight:800;"><span leaf="">请你吃点甜甜的</span></p>
    <p style="font-size:24px;line-height:1.18;color:#222222;font-weight:900;margin:0;"><span leaf="">干饭人请注意！</span></p>
    <p style="display:inline-block;background:#FFD84D;border-radius:999px;padding:5px 18px;font-size:15px;color:#222222;font-weight:900;margin:14px 0 0;"><span leaf="">新店限时特惠，速来参加</span></p>
  </section>
  <section style="display:flex;align-items:center;justify-content:space-between;margin-top:16px;">
    <span style="display:inline-block;width:42px;height:42px;border-radius:50%;background:#FFB347;border:2px solid #222222;"><span leaf=""><br></span></span>
    <span style="display:inline-block;background:#7AC943;border:2px solid #222222;border-radius:18px 18px 4px 4px;width:72px;height:34px;"><span leaf=""><br></span></span>
    <span style="display:inline-block;width:32px;height:32px;border-radius:50%;background:#FFD84D;border:2px solid #222222;"><span leaf=""><br></span></span>
  </section>
</section>
```

## 组件 3 椭圆活动横幅 oval-promo-banner

```html
<section style="margin:0 22px 32px;background:#FFFFFF;border:2px solid #222222;border-radius:999px;padding:13px 18px;text-align:center;box-shadow:4px 4px 0 #FFD84D;">
  <p style="font-size:16px;color:#222222;font-weight:900;margin:0;line-height:1.6;">
    <span style="color:#F45B69;"><span leaf="">✦</span></span><span leaf=""> 新店限时特惠，速速来参加！</span>
  </p>
</section>
```

## 组件 4 手绘公告板 notice-board

```html
<section style="margin:0 22px 34px;background:#FFFFFF;border:2px solid #222222;border-radius:14px;padding:18px 18px 20px;box-shadow:6px 6px 0 rgba(34,34,34,0.10);">
  <section style="border:2px solid #FFD84D;border-radius:10px;padding:18px 16px;text-align:center;">
    <p style="font-size:17px;color:#222222;font-weight:900;margin:0 0 8px;line-height:1.7;">
      <span leaf="">叮咚叮咚，元气满满的一天</span>
    </p>
    <p style="font-size:15px;color:#222222;font-weight:900;margin:0 0 14px;line-height:1.7;">
      <span leaf="">活动说明正式开业啦！</span>
    </p>
    <section style="text-align:left;">
      <p style="font-size:14px;color:#333333;margin:0 0 10px;line-height:1.8;">
        <span style="display:inline-flex;width:24px;height:24px;border-radius:50%;background:#F45B69;color:#FFFFFF;font-weight:900;align-items:center;justify-content:center;margin-right:8px;"><span leaf="">1</span></span><span leaf="">新店开业进店消费送手作小食。</span>
      </p>
      <p style="font-size:14px;color:#333333;margin:0 0 10px;line-height:1.8;">
        <span style="display:inline-flex;width:24px;height:24px;border-radius:50%;background:#F45B69;color:#FFFFFF;font-weight:900;align-items:center;justify-content:center;margin-right:8px;"><span leaf="">2</span></span><span leaf="">活动期间消费满额赠送饮品一杯。</span>
      </p>
      <p style="font-size:14px;color:#333333;margin:0;line-height:1.8;">
        <span style="display:inline-flex;width:24px;height:24px;border-radius:50%;background:#F45B69;color:#FFFFFF;font-weight:900;align-items:center;justify-content:center;margin-right:8px;"><span leaf="">3</span></span><span leaf="">会员到店可参与额外福利一次。</span>
      </p>
    </section>
  </section>
</section>
```

## 组件 5 箭头推荐标题 arrow-heading

```html
<section style="margin:44px 22px 22px;">
  <section style="display:inline-block;background:#FFFFFF;border:2px solid #222222;border-radius:2px;padding:9px 20px;box-shadow:4px 4px 0 #FFD84D;">
    <p style="font-size:18px;color:#F45B69;font-weight:900;margin:0;line-height:1.4;">
      <span leaf="">店长强推</span>
    </p>
  </section>
  <section style="height:3px;background:#FFD84D;border-radius:999px;margin-top:14px;width:120px;"><span leaf=""><br></span></section>
</section>
```

## 组件 6 章节标题 food-chapter-title

```html
<section style="margin:44px 22px 22px;display:flex;align-items:center;">
  <span style="display:inline-flex;width:38px;height:38px;border-radius:50%;background:#F45B69;color:#FFFFFF;font-size:16px;font-weight:900;align-items:center;justify-content:center;border:2px solid #222222;box-shadow:3px 3px 0 #FFD84D;margin-right:12px;"><span leaf="">01</span></span>
  <section style="flex:1;border-bottom:2px solid #222222;padding-bottom:6px;">
    <p style="font-size:11px;color:#7A5B2E;letter-spacing:2px;font-weight:900;margin:0 0 3px;"><span leaf="">FOOD SPECIAL</span></p>
    <h3 style="font-size:20px;color:#222222;font-weight:900;margin:0;line-height:1.35;"><span leaf="">新品与招牌推荐</span></h3>
  </section>
</section>
```

结语章节编号可替换为 `END`，英文标签替换为 `SEE YOU`。

## 组件 7 正文段落 promo-paragraph

```html
<p style="margin:0 24px 18px;font-size:15px;line-height:1.9;text-align:justify;color:#333333;">
  <span leaf="">这类餐饮活动内容要先给读者一个</span><span style="border-bottom:3px solid #FFD84D;font-weight:700;color:#222222;"><span leaf="">立刻想参加的理由</span></span><span leaf="">，再把活动规则、推荐单品和到店信息讲清楚。</span>
</p>
```

## 组件 8 行内样式

```html
<strong style="color:#F45B69;"><span leaf="">核心福利</span></strong>
```

```html
<span style="border-bottom:3px solid #FFD84D;font-weight:700;color:#222222;"><span leaf="">正文关键词</span></span>
```

```html
<span style="background:#FFD84D;color:#222222;border-radius:999px;padding:2px 9px;font-weight:900;"><span leaf="">活动标签</span></span>
```

```html
<span style="background:#FFF9E8;color:#F45B69;border:2px solid #F45B69;border-radius:8px;padding:1px 7px;font-weight:900;"><span leaf="">价格锚点</span></span>
```

## 组件 9 重点福利卡 benefit-card

```html
<section style="margin:0 22px 26px;background:#FFF9E8;border:2px solid #222222;border-radius:18px;padding:16px 18px;box-shadow:5px 5px 0 #FFD84D;">
  <p style="font-size:12px;color:#F45B69;letter-spacing:2px;font-weight:900;margin:0 0 8px;"><span leaf="">SPECIAL OFFER</span></p>
  <p style="font-size:17px;color:#222222;font-weight:900;margin:0 0 8px;line-height:1.7;">
    <span leaf="">活动期间会员充值享额外优惠</span>
  </p>
  <p style="font-size:14px;color:#333333;margin:0;line-height:1.8;text-align:justify;">
    <span leaf="">把最重要的福利单独拎出来，适合做活动门槛、领取方式、限时提醒。</span>
  </p>
</section>
```

## 组件 10 单品推荐卡 product-card

```html
<section style="margin:0 22px 32px;">
  <section style="background:#FFD6DF;border-radius:42px 42px 18px 18px;padding:18px 14px 14px;">
    <section style="background:#FFFFFF;border:2px solid #222222;border-radius:18px;padding:12px;text-align:center;box-shadow:5px 5px 0 rgba(34,34,34,0.12);">
      <span leaf=""><img src="图片URL" alt="单品图片" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
    </section>
  </section>
  <section style="display:flex;align-items:flex-start;margin-top:12px;">
    <section style="flex:1;">
      <p style="font-size:18px;color:#222222;font-weight:900;margin:0 0 6px;line-height:1.4;"><span leaf="">招牌单品名称</span></p>
      <p style="font-size:12px;color:#7A5B2E;margin:0;line-height:1.7;"><span leaf="">精选原料，口感说明，适合放三行以内。</span></p>
    </section>
    <section style="min-width:86px;text-align:right;">
      <p style="font-size:12px;color:#F45B69;font-weight:900;margin:0;"><span leaf="">尝鲜价</span></p>
      <p style="font-size:24px;color:#F45B69;font-weight:900;margin:0;line-height:1.1;"><span leaf="">¥22</span></p>
    </section>
  </section>
</section>
```

## 组件 11 左右错位单品卡 zigzag-product

```html
<section style="margin:0 22px 34px;background:#FFF9E8;border:2px solid #222222;border-radius:20px;padding:14px;box-shadow:5px 5px 0 #FFD84D;">
  <section style="display:flex;align-items:center;">
    <section style="flex:1;text-align:center;margin-right:12px;">
      <span leaf=""><img src="图片URL" alt="推荐图片" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
    </section>
    <section style="flex:1;">
      <p style="font-size:17px;color:#222222;font-weight:900;margin:0 0 6px;line-height:1.5;"><span leaf="">推荐单品</span></p>
      <p style="font-size:13px;color:#333333;margin:0 0 8px;line-height:1.7;"><span leaf="">低负担甜味，适合下午茶或聚会分享。</span></p>
      <p style="font-size:24px;color:#F45B69;font-weight:900;margin:0;line-height:1;"><span leaf="">¥22</span><span style="font-size:12px;"><span leaf="">/份</span></span></p>
    </section>
  </section>
</section>
```

## 组件 12 价格标签 price-tag

```html
<section style="margin:0 22px 24px;display:flex;align-items:center;">
  <section style="background:#F45B69;color:#FFFFFF;border:2px solid #222222;border-radius:18px;padding:12px 16px;box-shadow:4px 4px 0 #FFD84D;margin-right:12px;">
    <p style="font-size:12px;font-weight:900;margin:0 0 2px;"><span leaf="">限时价</span></p>
    <p style="font-size:24px;font-weight:900;margin:0;line-height:1;"><span leaf="">¥22</span></p>
  </section>
  <p style="flex:1;font-size:14px;color:#333333;line-height:1.8;margin:0;">
    <span leaf="">价格信息适合做强锚点，一屏内不要出现太多，避免视觉抢戏。</span>
  </p>
</section>
```

## 组件 13 虚线动线分隔 doodle-route

```html
<section style="margin:8px 24px 30px;text-align:center;">
  <section style="border-bottom:3px dashed #FFD84D;height:18px;margin:0 30px;"><span leaf=""><br></span></section>
  <p style="font-size:20px;color:#F45B69;font-weight:900;margin:-6px 0 0;line-height:1;"><span leaf="">↓</span></p>
</section>
```

## 组件 14 会员充值板 member-board

```html
<section style="margin:0 22px 34px;background:#FFFFFF;border:2px solid #222222;border-radius:18px;padding:18px 18px 20px;box-shadow:6px 6px 0 #FFD84D;">
  <p style="text-align:center;margin:0 0 14px;">
    <span style="display:inline-block;background:#FFD84D;color:#222222;border-radius:999px;padding:5px 20px;font-size:15px;font-weight:900;"><span leaf="">会员充值</span></span>
  </p>
  <p style="font-size:14px;color:#333333;line-height:1.9;margin:0 0 8px;text-align:center;"><span leaf="">活动期间会员充值享额外优惠。</span></p>
  <p style="font-size:14px;color:#333333;line-height:1.9;margin:0 0 8px;text-align:center;"><span leaf="">会员充值满额可获得福利券。</span></p>
  <p style="font-size:14px;color:#333333;line-height:1.9;margin:0 0 14px;text-align:center;"><span leaf="">到店消费可使用指定权益。</span></p>
  <p style="font-size:16px;color:#222222;font-weight:900;line-height:1.7;margin:0;text-align:center;">
    <span leaf="">手作、低负担、好吃不将就，新店开业只等你来。</span>
  </p>
</section>
```

## 组件 15 优惠清单 coupon-list

```html
<section style="margin:0 22px 28px;background:#FFF9E8;border:2px solid #222222;border-radius:18px;padding:16px 16px 10px;">
  <p style="font-size:12px;color:#F45B69;font-weight:900;letter-spacing:2px;margin:0 0 12px;"><span leaf="">COUPON LIST</span></p>
  <section style="display:flex;align-items:flex-start;margin-bottom:12px;">
    <span style="background:#7AC943;color:#FFFFFF;border:2px solid #222222;border-radius:50%;width:28px;height:28px;display:inline-flex;align-items:center;justify-content:center;font-size:13px;font-weight:900;margin-right:10px;"><span leaf="">1</span></span>
    <p style="font-size:14px;color:#333333;line-height:1.8;margin:0;flex:1;"><span leaf="">进店消费可领取指定小食一份。</span></p>
  </section>
  <section style="display:flex;align-items:flex-start;margin-bottom:12px;">
    <span style="background:#F45B69;color:#FFFFFF;border:2px solid #222222;border-radius:50%;width:28px;height:28px;display:inline-flex;align-items:center;justify-content:center;font-size:13px;font-weight:900;margin-right:10px;"><span leaf="">2</span></span>
    <p style="font-size:14px;color:#333333;line-height:1.8;margin:0;flex:1;"><span leaf="">活动期间满足门槛可获得饮品券。</span></p>
  </section>
  <section style="display:flex;align-items:flex-start;margin-bottom:12px;">
    <span style="background:#35A7FF;color:#FFFFFF;border:2px solid #222222;border-radius:50%;width:28px;height:28px;display:inline-flex;align-items:center;justify-content:center;font-size:13px;font-weight:900;margin-right:10px;"><span leaf="">3</span></span>
    <p style="font-size:14px;color:#333333;line-height:1.8;margin:0;flex:1;"><span leaf="">会员可额外参与到店福利一次。</span></p>
  </section>
</section>
```

## 组件 16 活动表格 promo-table

```html
<section style="margin:0 22px 30px;overflow-x:auto;border:2px solid #222222;border-radius:16px;background:#FFFFFF;">
  <table style="width:100%;border-collapse:collapse;font-size:13px;">
    <thead>
      <tr>
        <th style="background:#FFD84D;color:#222222;font-weight:900;padding:10px;text-align:left;border-bottom:2px solid #222222;"><span leaf="">活动项</span></th>
        <th style="background:#FFD84D;color:#222222;font-weight:900;padding:10px;text-align:left;border-bottom:2px solid #222222;"><span leaf="">说明</span></th>
        <th style="background:#FFD84D;color:#222222;font-weight:900;padding:10px;text-align:left;border-bottom:2px solid #222222;"><span leaf="">提醒</span></th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td style="padding:10px;border-bottom:1px solid #F3E4A2;color:#333333;"><span leaf="">到店礼</span></td>
        <td style="padding:10px;border-bottom:1px solid #F3E4A2;color:#333333;"><span leaf="">指定时段可领取</span></td>
        <td style="padding:10px;border-bottom:1px solid #F3E4A2;color:#F45B69;font-weight:900;"><span leaf="">限量</span></td>
      </tr>
      <tr>
        <td style="padding:10px;color:#333333;"><span leaf="">会员礼</span></td>
        <td style="padding:10px;color:#333333;"><span leaf="">满足门槛后可参与</span></td>
        <td style="padding:10px;color:#F45B69;font-weight:900;"><span leaf="">到店核销</span></td>
      </tr>
    </tbody>
  </table>
</section>
```

## 组件 17 图片与素材 sticker-image

```html
<section style="margin:0 22px 26px;background:#FFFFFF;border:2px solid #222222;border-radius:20px;padding:10px;box-shadow:5px 5px 0 #FFD84D;text-align:center;">
  <span leaf=""><img src="图片URL" alt="美食图片" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
</section>
<p style="font-size:12px;color:#7A5B2E;text-align:center;margin:0 22px 26px;">
  <span leaf="">图片说明文字</span>
</p>
```

## 组件 18 联系方式页脚 contact-footer

```html
<section style="margin:36px 0 0;background:#FFD84D;padding:24px 22px;">
  <section style="display:flex;align-items:center;background:#FFF9E8;border:2px solid #222222;border-radius:18px;padding:14px;box-shadow:5px 5px 0 rgba(34,34,34,0.12);">
    <section style="width:92px;height:92px;background:#FFFFFF;border:2px solid #222222;margin-right:14px;text-align:center;display:flex;align-items:center;justify-content:center;">
      <span style="font-size:12px;color:#222222;font-weight:900;line-height:1.4;"><span leaf="">二维码</span></span>
    </section>
    <section style="flex:1;">
      <p style="font-size:14px;color:#222222;font-weight:900;margin:0 0 8px;line-height:1.6;"><span leaf="">电话：{{联系电话}}</span></p>
      <p style="font-size:14px;color:#222222;font-weight:900;margin:0;line-height:1.6;"><span leaf="">地址：{{门店地址}}</span></p>
    </section>
  </section>
</section>
```

## 组件 19 作者签名互动 author-cta

```html
<section style="margin:34px 22px 28px;background:#FFF9E8;border:2px solid #222222;border-radius:18px;padding:18px;text-align:center;box-shadow:5px 5px 0 #FFD84D;">
  <p style="font-size:14px;color:#333333;line-height:1.9;margin:0 0 10px;">
    <span leaf="">我是 {{作者名}}，{{简介}}。</span>
  </p>
  <p style="font-size:14px;color:#222222;font-weight:900;line-height:1.8;margin:0;">
    <span leaf="">如果你觉得今天这篇有收获，欢迎点赞、在看、转发三连，我们下篇见。</span>
  </p>
</section>
```

---

## 完整文章模板骨架

```html
<section style="max-width:677px;margin:0 auto;background:#FFF5CF;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#333333;line-height:1.8;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 1. 开业招牌封面 handdrawn-hero -->
  <!-- 2. 椭圆活动横幅 oval-promo-banner -->
  <!-- 3. 手绘公告板 notice-board -->
  <!-- 4. arrow-heading / food-chapter-title + promo-paragraph -->
  <!-- 5. product-card / zigzag-product / price-tag / benefit-card / coupon-list -->
  <!-- 6. 会员充值板 member-board 或活动表格 promo-table -->
  <!-- 7. 图片与素材 sticker-image -->
  <!-- 8. 作者签名 author-cta 或联系方式 contact-footer -->
</section>
```

## 文章类型 → 组件组合配方表

| 文章类型 | 核心组件组合 | 点缀组件 |
|---|---|---|
| 教程/操作指南 | 不推荐优先使用本主题 | notice-board、coupon-list |
| 盘点/工具清单 | handdrawn-hero + oval-promo-banner + product-card | zigzag-product、price-tag、doodle-route |
| 观点/深度分析 | 不推荐优先使用本主题 | benefit-card、promo-paragraph |
| 数据复盘/报告 | promo-table + benefit-card | notice-board |
| 生活/情感随笔 | handdrawn-hero + promo-paragraph | sticker-image、author-cta |
| 餐饮促销/开业活动 | handdrawn-hero + oval-promo-banner + notice-board + arrow-heading + product-card + member-board + contact-footer | price-tag、coupon-list、doodle-route、sticker-image |
| 商品上新/菜单推荐 | handdrawn-hero + arrow-heading + product-card + zigzag-product | price-tag、promo-table、contact-footer |

## Markdown → 组件映射规则表

| Markdown 元素 | 对应组件 | 说明 |
|---|---|---|
| `# 标题` | handdrawn-hero | 封面标题改写成活动招牌式表达 |
| 开头 `> 引言` | oval-promo-banner 或 benefit-card | 短促销语用横幅，长说明用福利卡 |
| `## 章节标题` | food-chapter-title 或 arrow-heading | 主章节用 food-chapter-title，推荐区用 arrow-heading |
| `### 子标题` | 活动标签或通用 3b | 尽量贴纸化 |
| 普通段落 | promo-paragraph | 每段主动标 1 到 3 个关键词 |
| `**加粗**` | 促销红加粗 | 核心福利、强提醒 |
| `==高亮==` | 活动标签 | 少量使用 |
| `<u>下划线</u>` / `++文字++` | 正文关键词下划线 | 使用主题索引登记的下划线 CSS |
| 引用段落 | benefit-card | 非开头引用也可使用 |
| 活动规则/福利说明 | notice-board 或 coupon-list | 条目规则优先用 coupon-list |
| 单品/商品介绍 | product-card 或 zigzag-product | 有图片时优先用产品卡 |
| 价格 | price-tag | 强价格锚点，一屏内控制数量 |
| Markdown 表格 | promo-table | 活动权益、门槛、说明 |
| 图片 | sticker-image | 保留原图 URL |
| 联系方式/二维码 | contact-footer | 门店营销类文章末尾使用 |
| 文末互动 | author-cta | 非门店海报场景使用 |
