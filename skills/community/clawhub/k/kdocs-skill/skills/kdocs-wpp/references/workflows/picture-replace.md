# 演示文稿图片替换

> 替换幻灯片中顶层已有图片的内容，并回填名称、位置尺寸、层级和简单动画

**适用场景**：用户要求替换演示文稿中某张已有图片，尽量保持现有版式

**触发词**：替换图片、换图、更换图片、替换幻灯片图片

- 目标是演示文稿中已有的顶层图片，不是插入一张独立图片
- 目标图片可用 shape_id 或唯一名称确定

**工具链**：`wpp.slide.items.list` → `wpp.shape.items.list`/`item` 定位顶层图片 → `wpp.slide.animations.effects` 记录动画 → `upload_attachment`/`download_attachment` → `wpp.shape.items.picture` 新增 → `geometry`/`name` 回填 → `wpp.shape.items.delete` 删旧 → `z_order`/`animations.*` 回填 → 回读

## 前置条件

- 目标必须是顶层图片；组合内子图片当前工具链不支持替换，直接告知不支持
- 新图片为服务端可访问的 HTTP(S) URL，或可上传的本地图片

## 涉及工具

| 工具 | 服务 | 用途 |
|------|------|------|
| `wpp.slide.items.list` | wpp | 解析目标页码为 slide_id |
| `wpp.shape.items.list` | wpp | 枚举顶层形状，按 shape_id 或唯一名称定位目标图片；仅命中组合内子图时判为不支持并停止 |
| `wpp.shape.items.item` | wpp | 记录旧图名称、可读的位置、尺寸、类型，以及它在顶层形状列表中的 old_z_index |
| `wpp.slide.animations.effects` | wpp | 筛选旧图动画；只接受至多一条、exit=false、effect_type=10、trigger=1、duration=1 的已验证入场动画，否则停止并清理新图，不删除旧图 |
| `upload_attachment` | drive | 本地图片时上传到同一 PPT 取 object_id；已有在线 URL 则跳过 |
| `download_attachment` | drive | 用 object_id 取可插入的 download_url；已有在线 URL 则跳过 |
| `wpp.shape.items.picture` | wpp | 按旧图 left/top/width/height 新增图片，取 new_shape_id |
| `wpp.shape.items.geometry` | wpp | 用旧图属性校正新图位置与尺寸 |
| `wpp.shape.items.name` | wpp | 将新图名称设为旧图名称 |
| `wpp.shape.items.delete` | wpp | 新图确认无误后删除旧顶层图片 |
| `wpp.shape.items.z_order` | wpp | 先用一次 BRING_FORWARD 将新图移到位置 1，再用 SEND_BACKWARD 逐次移到 old_z_index，每步回读 |
| `wpp.slide.animations.data` | wpp | 有旧图动画时，传 schema 必填的 effect_index，用 effect_id=旧 effect_type、effect_type=ENTRANCE 和原 trigger 插入，再查新节点 |
| `wpp.slide.animations.timing` | wpp | 设置已验证的 duration=1 和旧 delay；没有旧动画时跳过 |
| `wpp.slide.animations.trigger` | wpp | 按旧 trigger 设置新动画；没有旧动画时跳过 |
| `wpp.slide.animations.order` | wpp | 当前动画索引不等于旧 effect_index 时才调用 order 恢复顺序；没有旧动画时跳过 |

## 执行流程

本流程是已注册的 WPP 工具与云盘附件工具的编排，用“新增新图 + 回填支持属性 + 删除旧图”完成顶层图片替换。不保留原图片对象身份。

## 输入

- 文档：`file_id`、`link_id` 或 `url` 三选一。
- 目标页：优先 `slide_id`；只有页码时先调 `wpp.slide.items.list`，按 1-based `slide_index` 映射。
- 目标图片：顶层图片，用 `shape_id` 或唯一名称确定；不要猜测同名图片。
- 新图片：优先服务端可访问的 HTTP(S) URL；本地图片先上传并取得下载 URL。

## 执行顺序

### 1. 定位目标

1. 调 `wpp.slide.items.list` 确认目标 `slide_id` 存在。
2. 调 `wpp.shape.items.list` 枚举顶层形状，只把图片类型作为候选，按 `shape_id` 或唯一名称定位。
3. 若顶层未命中、目标只存在于组合内（可用 `wpp.shape.items.group_children` 确认），当前工具链没有组合子项删除工具，判为不支持并停止，不做删除新增。
4. 调 `wpp.shape.items.item` 记录旧图 `shape_id`、名称、类型、位置、尺寸；从顶层形状列表记录 `old_z_index`（1 起）。`item_data.position.left/top` 必须都是数值；缺失时停止替换并告知当前图片的位置不可读，不得用 `0` 或其他默认值猜测。
5. 调 `wpp.slide.animations.effects` 查询整页动画，筛选 `shape_id=旧图 ID`，按原 `effect_index` 记录 `effect_type`、`trigger`、`duration`、`delay`。旧图无动画时记录空列表并跳过后续动画写入。当前只支持至多一条 `exit=false`、`effect_type=10`、`trigger=1`、`duration=1` 的入场动画；发现多条动画、退出/强调/路径动画、其他触发方式、其他时长或无法判定的复杂动画时，停止替换并告知当前工具不支持，不删除旧图。若此时已新增图片，先按新 ID 清理新图。

### 2. 支持范围

| 属性 | 支持情况 |
|---|---|
| 图片内容（顶层） | 支持 |
| 名称、顶层层级 | 支持回填 |
| 位置、尺寸 | 支持回填；位置字段必须可读，否则停止替换 |
| 原图至多一条已验证入场动画 | 支持 effect_type=10、trigger=1、duration=1 的淡入效果、顺序、触发和 delay 回填 |
| 组合内子图片 | 不支持（无组合子项删除工具） |
| 原 shape_id、组合关系、组内顺序 | 不支持 |
| 复杂动画及交互关系 | 当前工具不支持完整回填 |
| 非零旋转/裁剪、锁纵横比、复杂链接/动作 | 当前公开工具不支持 |

未列出的能力按不支持处理；不向用户主动展开内部属性清单，用户询问时回答“不支持”。

### 3. 准备新图片

- 已有 HTTP(S) URL：直接作为 `image_url`。
- 本地文件：`drive.upload_attachment(file_id=目标PPT, filename, content_base64, content_type)` 取 `object_id`；再 `drive.download_attachment(file_id=同一PPT, attachment_id=object_id)` 取 `download_url`。
- 上传或下载失败即停止；此时旧图尚未删除。

### 4. 新增并回填

1. 调 `wpp.shape.items.picture`，用旧图 `left/top/width/height` 创建新图，保存返回的 `new_shape_id`。
2. 调 `wpp.shape.items.geometry` 用旧图 `left/top/width/height` 校正新图位置与尺寸，并回读核对。
3. 调 `wpp.shape.items.name` 将新图名称设为旧图名称。
4. 不复制旧 `shape_id` 或组合关系。

### 5. 删除前保护

1. 调 `wpp.shape.items.item` 回读 `new_shape_id`，确认名称、`position.left/top`、`size.width/height` 均正确。
2. 若新增或回填失败：记录 `new_shape_id`，确认该 ID 对应本次新图后调 `wpp.shape.items.delete` 清理新图；不得删除旧图。

### 6. 删除旧图、回填并回读

1. 调 `wpp.shape.items.delete(file_id/slide_id/target_shape.shape_id)` 删除旧顶层图片。
2. 调一次 `wpp.shape.items.z_order(shape_id=new_shape_id, z_order=BRING_FORWARD)` 将新图移到位置 1。若 `old_z_index > 1`，再调用 `old_z_index - 1` 次 `SEND_BACKWARD`，每次后回读层级。`BRING_FORWARD` 实测是移到位置 1，`SEND_BACKWARD` 才是逐次后移一层，不可按“相对旧图前后位置”推断方向。
3. 对每条旧图动画，调 `wpp.slide.animations.data(verb=insert, shape_id=new_shape_id, effect_id=旧 effect_type, effect_type=ENTRANCE, trigger=旧 trigger, effect_index=0)`。`effect_index` 是 schema 必填但插入处理器不使用，传 0 仅占位。插入后重新查询动画，按 `shape_id=new_shape_id` 找到本次新节点，不得把旧 `effect_index` 当成新节点索引。
4. 调 `wpp.slide.animations.timing` 设置 `duration=1` 和旧 `delay`，调 `wpp.slide.animations.trigger` 回填触发方式。当前新动画索引不等于旧 `effect_index` 时，才调 `wpp.slide.animations.order(to_pos=旧 effect_index)` 恢复顺序；避免把目标位置的无关动画当作待移动节点。回读确认没有移动到其他形状的动画。
5. 调 `wpp.slide.animations.effects`、`wpp.shape.items.list` 和 `wpp.shape.items.item(new_shape_id)`，核对动画、层级、名称和几何；任何一项与记录不一致都不得返回成功。

### 7. 完成判定

以第 6 步的工具回读结果判定完成：`wpp.shape.items.list` 中旧图 ID 已不存在、新图位于原层级，`wpp.shape.items.item` 中新图名称与几何符合记录，有旧图动画时 `wpp.slide.animations.effects` 中新图效果、顺序、触发和时序符合记录。

写入已返回成功但回读尚未一致时，每隔 5 秒重查上述结果，最多 12 轮；期间只查询，避免重复新增或删除。全部符合后返回成功。达到上限或查询报错时停止，返回“图片替换结果未确认”及新旧 shape_id，保留当前结果供后续核查。工具回读验证当前文档状态；文件下载及重新打开验证不属于本流程的完成判据。

## 失败语义

- 删除旧图之前失败：旧图应仍在；按 ID 守卫清理本次新增图后停止。
- 删除旧图之前发现不支持的动画：停止并清理本次新增图，不删除旧图，不改变原动画。
- `wpp.shape.items.delete` 结果不明确：先回读旧/新 ID 与形状数量，勿盲目重试，避免短暂并存两张图。
- 删除旧图之后失败：无跨工具原子回滚；保留现有结果并给出恢复建议。
- 非幂等插入/上传失败：先查实际结果，禁止重复调用制造多张新图或多个附件。
- 用户回复只说明替换成功或失败，不主动展开属性支持矩阵。

## 返回格式

```text
图片替换成功
slide_id：<slide_id>
shape_id：<shape_id>
```

执行前先获取参数与约束：

`kdocs-cli help drive.upload_attachment drive.download_attachment wpp.slide.items.list wpp.shape.items.list wpp.shape.items.group_children wpp.shape.items.item wpp.shape.items.picture wpp.shape.items.geometry wpp.shape.items.name wpp.shape.items.delete wpp.shape.items.z_order wpp.slide.animations.effects wpp.slide.animations.data wpp.slide.animations.timing wpp.slide.animations.trigger wpp.slide.animations.order`
