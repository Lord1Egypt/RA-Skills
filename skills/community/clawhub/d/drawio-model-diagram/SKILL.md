---
name: drawio-model-diagram
slug: drawio-model-diagram
title: draw.io 模型图制作
displayName: draw.io 模型图制作
summary: 手写 drawio XML 制作管理模型图（SWOT/SMART/OKR/艾森豪威尔/贝尔宾），桌面版 CLI 高清导出 PNG，含环境安装引导、中文渲染五大避坑、手机可读字号规范。
description: 制作 draw.io 模型图/方法论文/框架图的完整技能。手写 .drawio XML + 本地桌面版 CLI 高清导出 PNG。含环境准备引导（drawio.com 下载桌面版、drawio.com/mcp 配置 MCP、WorkBuddy 自定义连接器信任确认）、结构选择方法论（内容决定形式，拒绝同质化）、中文渲染五大避坑（双重转义、fontSize 静默失败、罗马数字字体回退、导出裁边、字号冲突）、手机可读字号规范、批量修改安全脚本模式。当用户要求制作模型图、框架图、方法论图、四象限图、思维模型可视化，或提到 drawio/draw.io 文件创建与导出时使用。
version: 1.1.0
tags: ["drawio", "diagram", "model", "framework", "visualization", "png-export"]
license: MIT
agent_created: true
---

# Draw.io 模型图制作

## Overview

从零手写 .drawio XML 制作管理模型图/方法论文（矩阵、链条、轮盘、级联树等结构），并用本机 draw.io 桌面版 CLI 导出高清 PNG。核心理念：**内容决定形式**——每张图用自己的结构语言，拒绝同质化模板；**字少字号大**——按手机可读标准设计。

## 环境准备（首次使用时引导用户完成）

开始制作前，先检测环境。若用户本机没有 draw.io 桌面版，按以下步骤引导：

### 第 1 步：引导下载 draw.io 桌面版

1. 告知用户访问官网 **https://www.drawio.com/** ，点击 "Download"（下载），选择对应操作系统的 Desktop 版（Windows 选 `draw.io-desktop-installer.exe` / macOS 选 dmg）。
2. 安装为普通桌面应用（不要选便携版 zip——曾有安装包损坏导致解压失败的案例）。
3. 安装完成后，向用户确认安装路径（Windows 默认 `C:\Program Files\draw.io\draw.io.exe`，也可能在自定义盘符如 `D:\` 或 `E:\`）。可用以下方式探测：
   - 查开始菜单快捷方式（`%APPDATA%\Microsoft\Windows\Start Menu\Programs\draw.io.lnk`，用 Python 解析 LinkInfo 段提取 exe 路径）；
   - 或直接问用户装在了哪个盘。

### 第 2 步：引导配置 drawio MCP 连接器

若用户希望在 WorkBuddy 内直接操作 draw.io（打开/编辑页面等），引导完成 MCP 配置：

1. 让用户访问官方 MCP 说明页 **https://www.drawio.com/mcp/** ，按页面指引在 draw.io 桌面版中启用 MCP 服务（通常在桌面版设置/扩展里开启，具体以官网页面为准）。
2. 然后在 WorkBuddy 侧添加**自定义连接器**：打开 WorkBuddy 连接器管理页 → 顶部"自定义连接器"入口 → 按官网 MCP 文档填写 `command`/`args`/`url` 等字段保存。
3. **关键：提醒用户保存后必须点击"信任"确定**，新添加的自定义 MCP 连接器只有用户手动点击"信任"后才会真正激活，否则连接器处于未启用状态无法调用。

### 第 3 步：验证

- 桌面版 CLI 可用性：运行导出命令（见下节），输出生成即 OK；
- MCP 连接器：连接器列表中该服务显示"已连接"。

若用户不想装桌面版或 MCP，也可退化为纯手写 XML（仍可交付 .drawio 文件），但 PNG 高清导出需要桌面版 CLI。

## 工作流

### 1. 选结构（内容决定形式）

先问：这个模型的本质结构是什么？用最贴切的结构语言，不要都套四象限：

| 模型本质 | 推荐结构 | 案例 |
|---|---|---|
| 二维分类 | 2×2 矩阵 + 坐标轴标签 | SWOT、艾森豪威尔 |
| 顺序步骤 | 横向字母/阶段链条 + 箭头 | SMART |
| 目标分解 | 纵向级联树（父→分叉线→子卡） | OKR |
| 多元素围绕一核心 | 环形轮盘 + 辐条连线 | 贝尔宾九角色 |
| 流程/循环 | 流程箭头或循环圈 | PDCA |

**去同质化**：同系列多张图时，每张必须在结构、配色、头部样式上至少两处明显不同。可复用手法：字母徽章卡、深色横幅、竖排轴条、浅色胶囊、辐条连线、正反例对比条。

### 2. 手写 .drawio XML

最小骨架（保存为 UTF-8 无 BOM）：

```xml
<mxfile>
  <diagram id="唯一id" name="Page-1">
    <mxGraphModel dx="1200" dy="700" grid="0" page="1" pageScale="1" pageWidth="1000" pageHeight="900" math="0" shadow="0">
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        <!-- 防裁边：隐形内边距框，必须第一个加 -->
        <mxCell id="padframe" value="" style="rounded=0;fillColor=none;strokeColor=none;" vertex="1" parent="1">
          <mxGeometry x="16" y="8" width="968" height="884" as="geometry"/>
        </mxCell>
        <!-- 其他元素 -->
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

常用元素样式速查：

```
圆角色块:    rounded=1;arcSize=8;fillColor=#0E7490;strokeColor=none;
白底描边卡:  rounded=1;arcSize=8;fillColor=#FFFFFF;strokeColor=#475569;strokeWidth=2;
浅色胶囊:    rounded=1;arcSize=50;fillColor=#ECFEFF;strokeColor=#0E7490;fontColor=#0E7490;
菱形:       rhombus;fillColor=#0F172A;strokeColor=#FFFFFF;
圆:         ellipse;fillColor=#0F172A;strokeColor=none;
右箭头:     shape=singleArrow;arrowWidth=0.55;arrowSize=0.45;fillColor=#CBD5E1;strokeColor=none;
大字文本:    text;html=1;align=center;verticalAlign=middle;fontSize=44;fontStyle=1;fontColor=#FFFFFF;fontFamily=Inter;fontSource=https%3A%2F%2Ffonts.googleapis.com%2Fcss%3Ffamily%3DInter;
半透明水印:  在 text 样式加 opacity=22 或 textOpacity=15
竖排文字:    value="内&#10;&#10;部"（用 &#10; 换行）
辐条连线:    <mxCell id="e1" style="endArrow=none;strokeColor=#CBD5E1;strokeWidth=2;" edge="1" parent="1" source="中心id" target="子id"><mxGeometry relative="1" as="geometry"/></mxCell>
```

value 内嵌 HTML 排版（多字号/多行）写法：

```
value="&lt;b style=&quot;font-size:72px&quot;&gt;S&lt;/b&gt;&lt;br&gt;&lt;b style=&quot;font-size:28px&quot;&gt;具 体&lt;/b&gt;"
```

### 3. 导出 PNG（桌面版 CLI）

```bash
"/e/Program Files/draw.io/draw.io.exe" -x -f png -s 2 -o "输出.png" "输入.drawio"
```

- `-s 2` = 2 倍缩放（1000px 画布 → 2000px 宽，手机清晰）。
- exe 路径以"环境准备"中确认的实际路径为准；若未安装，先走环境准备流程引导用户。
- 导出后**必须**用看图工具验证：裁边、溢出、重叠、字体异常。

## 中文渲染避坑（血泪教训，务必遵守）

### 坑 1：XML 属性值双重转义 → 显示原始 HTML 代码

value 属性里的 HTML 必须转义**恰好一次**（`<` → `&lt;`、`"` → `&quot;`）。用脚本批量改 value 时，若传入的文本已是转义过的，函数内再 esc 一次就会双重转义，图上直接显示 `<b style=...>` 原文。

**规则**：`set_val(id, raw_html)` 函数接收**未转义的原始 HTML**，函数内部统一做一次转义。永远不要在调用侧预转义。

### 坑 2：style 里没有 fontSize，正则替换静默失败

text 元素若无 `fontSize=` 属性，渲染为极小默认字号；对它跑 `fontSize=\d+ → fontSize=N` 的替换会“成功”但啥也没改。放大字号前先确认 style 里**真的存在** `fontSize=`；不存在就用插入方式（如 `html=1;` 后追加 `fontSize=44;fontStyle=1;`）。

### 坑 3：Unicode 罗马数字/特殊字符字体回退不一致

Ⅰ Ⅱ Ⅲ Ⅳ 在同一张图可能有的渲染成几何竖条、有的回退成衬线体。**一律用 ASCII 的 I II III IV**。彩色圆点用 `&#9679;` + `<font color="...">`。

### 坑 4：导出 PNG 裁边

内容贴画布边缘会被裁。**第一个元素永远是隐形 padframe**（fillColor=none;strokeColor=none），四边留 16~20px。若已裁边，扩大 pageWidth/pageHeight 并整体平移。

### 坑 5：HTML 标签里的字号被 style 的 fontSize 覆盖冲突

同一元素内，HTML 内联 `font-size` 优先于 style 的 `fontSize`。统一策略：纯文本用 style 的 fontSize；混排多字号时全部用 HTML 内联，别混用。

## 手机可读字号规范

| 元素 | 字号 |
|---|---|
| 标题 | 48px |
| 核心词/动词（每卡主句） | 34~44px 加粗 |
| 说明短句 | 26~30px |
| 胶囊/图例 | 20~28px |
| 字母徽章 | 72~88px |
| 脚注 | 16~18px |

**字数纪律**：每卡最多一句短语（5~8 字）+ 一个自检问句；删所有英文副标题；列表式要点一律改成一句话。移动端缩略图只需看清核心词。

## 批量修改脚本模式

对已有 .drawio 批量改字号/文字时用此安全模式（先读后改、XML 校验、一次转义）：

```python
import io, re, xml.etree.ElementTree as ET

def load(p): return io.open(p, encoding='utf-8').read()
def save(p, x):
    ET.fromstring(x)  # 校验，坏了立即报错不写盘
    io.open(p, 'w', encoding='utf-8').write(x)

def set_fs(x, id_, n):
    m = re.search(r'<mxCell id="%s".*?(?=/>)' % re.escape(id_), x, re.S)
    if not m or 'fontSize=' not in m.group(0): print('MISS/NOFONT', id_); return x
    b = re.sub(r'fontSize=\d+', 'fontSize=%d' % n, m.group(0), count=1)
    return x[:m.start()] + b + x[m.end():]

def set_val(x, id_, raw_html):
    e = raw_html.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')
    m = re.search(r'<mxCell id="%s".*?(?=/>)' % re.escape(id_), x, re.S)
    b = m.group(0); vm = re.search(r'value="[^"]*"', b)
    b2 = b[:vm.start()] + 'value="' + e + '"' + b[vm.end():]
    return x[:m.start()] + b2 + x[m.end():]
```

改完必须重导出 PNG 并看图验证，才算完成。

## 交付清单

1. `.drawio` 源文件（可继续编辑）
2. `.png` 高清导出（-s 2）
3. 看图验证通过：无裁边、无溢出、无重叠、无字体回退异常、无双转义原文
