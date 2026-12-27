# asset-pipeline.md — 素材管线(0.64)

> 何时读我:要给一个世界配真实图像、判断某张图能不能用、或裁切/取色/署名拿不准时。
> 最短路径:版权门 → 检索 → 裁切 → 取色 → 署名 → 校验。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 版权门

只收 **Public Domain / CC0**。`engine/assets.py` 的白名单:

```
public domain | pd | cc0 | cc0 1.0 | public-domain
```

CC BY / CC BY-SA / BY-NC / BY-ND / All rights reserved 一律拒绝——不是“不能看”,是
本 skill 的输出要能被任意使用,不引入额外义务。`--strict` 把缺许可也当错误;日常
仓库扫描缺许可只告警(历史素材由机构 Open Access 条款覆盖)。

每条素材必须能回答三件事:**谁做的、从哪来、什么许可**。答不出就不进页面。

## 检索

大都会 Open Access(无需 key,只返回 `isPublicDomain=true` 且有主图的对象):

```bash
python engine/assets.py --search "Hokusai" --limit 5
```

返回 JSON 行:`title / artist / date / medium / license=CC0 / source(objectURL)`。
下载图片是单独动作,不自动落盘;落盘时把 `file` 改成 `<objectID>.jpg`,并把
`credit`、`source`、`license` 写进该目录的 `meta.json`。

## 裁切

`crop_box(w, h, ratio, focus)` 是纯函数:给源尺寸、目标比例、焦点(0..1),返回
`(left, top, right, bottom)`。规则:

- **不放大**:裁切框永远落在源图内;
- **焦点**:0=左/上,1=右/下,0.5=居中;人像焦点常给 `(0.5, 0.35)`,器物给 `(0.5, 0.5)`;
- **取整**:小图允许 1px 级比例误差,验收容差 `0.02 + 1/min(边)`。

```bash
python engine/assets.py --crop 1000 800 --ratio 1.7778 --focus 0.5 0.35
```

页面里用 `object-fit:cover` + `object-position` 近似同一构图;需要精确文件时用
`apply_crop(src, dst, ratio, focus, width)`。

## 取色

`palette_from_image(path, n=5)`:

1. 缩到 160px 长边,消除分辨率对结果的影响;
2. 中位切分量化成 n 色,按像素频次排序 → `colors`;
3. 在 `L∈[0.28,0.84]` 的色里取 OKLCH 彩度最高者 → `accent`。

颜色只是**派生输入**:进页面仍走 palette 角色化与对比度闸;图片里出现高饱和色
不代表页面可以用它做大面积。

## 署名

`credit_line(asset)` 固定格式:

```
作者. 作品, 年代. 材质. 机构, 许可.
```

缺项跳过,不写 `None`/空括号。页面页脚保留机构级署名(如 “The Metropolitan
Museum of Art, Open Access(公有领域)”),manifest 里每张图另存逐图 `credit` 与
`license`。

## 校验

```bash
python engine/assets.py --verify docs/demo/assets          # 文件/尺寸/sha/许可
python engine/assets.py --verify docs/demo/assets --strict # 缺许可也算错
python engine/manifest.py --check                          # manifest 许可 + builder 复现
```

`meta.json` 单条字段:`file / title / artist / date / medium / credit / size /
license / source / sha256`。`size` 是 `[宽,高]`;`sha256` 可选,写了就必须匹配。

## 出处

- The Metropolitan Museum of Art Open Access(CC0):`collectionapi.metmuseum.org`。
- Wikimedia Commons:只取明确标注 Public Domain 的文件,并保留文件页 URL。
- 机构 API 的条款会变;上线前重读一次该机构的 Open Access 页面。
