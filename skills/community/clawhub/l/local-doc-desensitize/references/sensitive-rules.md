# 敏感信息识别规则与脱敏样式

本文档是 `local-doc-desensitize` skill 的规则参考：识别什么、怎么打码、角色替换用什么名称。

## 一、规则层识别（正则，自动处理）

| 类别 | 识别规则 | 示例命中 |
|------|----------|----------|
| 身份证号 | 18 位、有效出生日期并通过校验码 | 11010519491231002X |
| 手机号 | 1[3-9] 开头共 11 位 | 13812345678 |
| 银行卡号 | 16-19 位连续数字并通过 Luhn 校验 | 由测试数据生成 |
| 邮箱 | 标准邮箱格式 | zhangsan@example.com |
| 车牌号 | 省份汉字 + 字母 + 5-6 位 | 京A12345 |
| 固定电话 | 区号 0xx/0xxx + 7-8 位 | 010-65521234 |

**优先级**：区间重叠时按上表顺序取先声明者（身份证号优先于银行卡号，避免 18 位证件号被误判为银行卡）。

## 二、LLM 层识别（存疑项，需用户确认）

| 类别 | 说明 |
|------|------|
| 姓名 | 人名（含化名、客户名称） |
| 地址 | 住址、办公地址等可定位到个人的地址 |
| 机构名 | 公司、单位、部门名称（用户认为需要脱敏时） |
| 其他敏感 | 项目代号、内部编号、合同号等 |

LLM 输出统一为 JSON：`[{"category","value","reason"}]`。这些项一律进入 uncertain 清单，由用户逐项确认后才处理。

## 三、打码样式（--mode mask）

| 类别 | 样式 | 示例 |
|------|------|------|
| 姓名 | 保留首字 | 张三 → 张*；欧阳锋 → 欧** |
| 手机号 | 保留前 3 后 4 | 138****5678 |
| 身份证号 | 保留前 6 后 4 | 110101********1234 |
| 银行卡号 | 仅保留后 4 | ************3445 |
| 邮箱 | 本地部分仅留首字符 | z***@example.com |
| 车牌号 | 保留前 2 后 2 | 京A***45 |
| 固定电话 | 仅保留后 4 | *******1234 |
| 其他 | 保留首字符 | 项目α → 项** |

## 四、角色替换（--mode replace）

- 可替换类别：**姓名 / 机构名 / 地址 / 其他敏感**
- 手机号、身份证、银行卡等强格式信息在替换模式下**仍按打码处理**（替换会破坏位数特征，易被反推）
- 默认名称池：

| 类别 | 默认替换序列 |
|------|--------------|
| 姓名 | 甲某、乙某、丙某 …… 癸某（用尽后追加序号：甲某2） |
| 机构名 | 机构A、机构B …… 机构F |
| 地址 | 地点A、地点B …… 地点F |
| 其他敏感 | 实体A、实体B …… 实体F |

- **一致性**：映射表在脚本进程内存中维护，同一次运行内同一实体始终替换为同一名称；多文档一次传入时跨文件共享。映射表不落盘，进程结束即销毁。

### 自定义替换名称（--replace-config）

JSON 格式，键为类别，值为名称池数组（按序取用）：

```json
{
  "姓名": ["甲方", "乙方", "丙方"],
  "机构名": ["A公司", "B公司"]
}
```

## 五、图片层（本地 OCR）

识别范围：docx/pptx/pdf 的嵌入图片（docx 含页眉页脚图片；pptx 含组合形状内图片）。

**OCR 引擎降级链**（全部本地，不出网）：

1. `DESENSITIZE_OCR_URL` / `--ocr-url` 指定 localhost 端点 → Client/Server 模式
2. 维护中的统一 `rapidocr` 包 + OpenVINO 引擎（推荐）
3. 同一 `rapidocr` 包 + ONNX Runtime（纯 CPU 回退）
4. 兼容已有的 `rapidocr_openvino` / `rapidocr_onnxruntime` 环境
5. 均不可用 → 文本层照常，但图片覆盖标记为不完整

**Client/Server 协议**（`scripts/ocr_server.py` 实现同一协议，仅标准库）：

```
POST {url}   multipart/form-data，字段名 file（图片二进制）
响应：{"results": [{"text": "行文本", "box": [x0,y0,x1,y1], "score": 0.9}]}
GET  任意路径 → {"status": "ok"}（健康检查）
```

启动：`python <skill目录>/scripts/ocr_server.py --host 127.0.0.1 --port 8300`

**OCR 结果如何进入检测**：

- 每行 OCR 文本过规则层 → 命中项进 `high_confidence`，附加 `"source": "图片I1"` 与 `"image": {"img_id", "box_px"}`（box 为像素坐标）
- OCR 全文并入 LLM 层输入 → 存疑项若能回查到所在 OCR 行，同样附加 source/image 字段
- `context` 为 OCR 行文本（图片内容不在文档正文中，无法取前后文）

**图片处置**（apply 阶段，对带 image 字段的已确认项）：

| 格式 | 处置方式 | 说明 |
|------|----------|------|
| pdf | `add_redact_annot` 黑色涂黑 + `apply_redactions` | 按 OCR 框换算页面坐标，**真删除底层像素** |
| pptx | 整图源像素替换为黑色 | 不使用可移动的黑色形状覆盖层 |
| docx | 整图源像素替换为黑色 | 按 sha1 匹配图片部件，并保持源图片格式 |

Office 图片采用整图处置，安全优先于保留局部画面；PDF 采用定位框涂黑并完整重写、清理废弃对象。

## 六、detection.json 结构（中间文件）

```json
{
  "source": "文档绝对路径",
  "source_sha256": "源文档内容哈希，用于防止 detection 串文件",
  "format": "txt|docx|pptx|pdf",
  "encoding": "txt 的原始编码",
  "llm_used": true,
  "ocr_used": true,
  "ocr_engine": {"backend": "rapidocr-openvino", "openvino": true},
  "coverage_complete": true,
  "images": [
    {"img_id": "I1", "w": 800, "h": 600, "sha1": "...",
     "placements": [{"page": 0, "rect": [x0,y0,x1,y1]}],
     "slide": 0, "shape_id": 4, "left": 0, "top": 0, "width": 0, "height": 0,
     "partname": "/word/media/image1.png"}
  ],
  "images_dir": "<detection>_images 临时目录绝对路径（无图片时 null）",
  "high_confidence": [
    {"id": "H1", "category": "手机号", "value": "138...", "context": "前后文片段"},
    {"id": "H5", "category": "手机号", "value": "139...", "context": "OCR行文本",
     "source": "图片I1", "image": {"img_id": "I1", "box_px": [x0,y0,x1,y1]}}
  ],
  "uncertain": [
    {"id": "U1", "category": "姓名", "value": "张三", "reason": "判断理由", "context": "前后文片段"}
  ]
}
```

`images` 数组中各格式字段按需出现：pdf 用 `placements`；pptx 用 `slide/shape_id/left/top/width/height`；docx 用 `partname/sha1`。

**安全提示**：该文件与 `images_dir` 含敏感原文/原图，apply 成功后默认自动删除；使用 `--keep-detection` 保留时须妥善保管。

## 七、输出物

| 文件 | 内容 |
|------|------|
| `<原名>_脱敏.<扩展名>` | 脱敏后的文档 |
| `<原名>_脱敏报告.md` | 类别统计、存疑项处理情况、图片处置说明、脱敏后样式示例（不含敏感原文） |