# 图生图调用前结构校验

每张图必须以原爆款对应页面为主参考，实际 `images[0]` 为该图；展示食物时追加真实餐品次参考至 `images[1:]`。主图不能被食物照片替代，也不能只查看或记路径而未传入。

内部generation-plan.json结构：

```json
{
  "sources_path": "/本次目录/sources.json",
  "request": {
    "items": [{
      "images": ["实际上传的原爆款主图URL", "实际上传的真实餐品次图URL"],
      "prompt": "第一图是原爆款主参考，继承构图、版式、风格与文字层级；第二图仅用于替换目标店铺的真实食物，不照搬第二图构图……"
    }],
    "model": "gpt-image-2",
    "size": "1536x2048"
  },
  "items_meta": [{
    "case_id": "food-01",
    "requires_food_photo": true,
    "primary_reference_path": "assets/cases/food-01/page-01.webp",
    "food_targets": [{"shop_id": "shop-01", "dish": "sources.json中同名餐品"}],
    "reference_paths": ["assets/cases/food-01/page-01.webp", "/本次目录/food-01.jpg"],
    "upload_mappings": [
      {"path": "assets/cases/food-01/page-01.webp", "image_url": "实际上传的原爆款主图URL"},
      {"path": "/本次目录/food-01.jpg", "image_url": "实际上传的真实餐品次图URL"}
    ]
  }]
}
```

示意字符串不能用于真实请求。sources格式见[取证说明](real-food-sourcing.md)，也可内嵌sources对象。路径相对Skill根目录或用本机绝对路径；顺序与实际请求一致。primary_reference_path（旧名layout_reference_path）若记录，必须和实际第1张图一致。非食物页requires_food_photo=false，仍需第1张原案例图；含食物的攻略/地域页同样须追加真实食物图。

`python3 scripts/validate_generation_plan.py 本次目录/generation-plan.json`

校验会拒绝：只传食物图、食物图排第1而案例图排后、只记录案例路径却未传图、食物页只有案例图没有次图、缺店菜来源证据、空images、无文件、视频充图片、上传映射不符。实际调用只传request，不传辅助元数据。

该工具检查结构与来源记录，不能证明已上传、真实照片、视觉继承或模型权重。当前MCP没有参考图权重字段，第一张的地位须结合明确prompt与生成后目检落实，不伪造参数。若食物更像真但原爆款版式/风格丢失，同样失败。返修仍保留第一张原爆款主图，食物次图在后；最多两轮。
