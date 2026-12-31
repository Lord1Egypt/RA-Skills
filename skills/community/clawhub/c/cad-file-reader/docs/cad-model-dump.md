# 结构化模型转储（cad-model/v1）

> 本文档由 SKILL.md 0.76.0 瘦身外移；SKILL.md 保留入口指针。

`python3 scripts/run_cad.py cad_model <图.dwg|图.dxf> --out model.json`

给需要"按块定义/实体坐标"消费的下游（BIM 建模的 refs/门窗实例等）一次拿全图纸事实，避免下游各自 `import ezdxf`：

- `modelspace`：模型空间 TEXT / MTEXT / INSERT / DIMENSION / LINE / LWPOLYLINE；
- `blocks`：全部非匿名块定义 + 从模型空间可达的 `*U` 动态块/匿名块，含 `base_point` 与实体；
  块内 INSERT 带局部仿射矩阵 `matrix:[a,b,c,d,e,f]`（x'=a·x+b·y+e, y'=c·x+d·y+f）与 `attribs:[{tag,text,layer,x,y}]`；
- `DIMENSION`：`p2`/`p3`（defpoint2/3）+ `measurement`（ezdxf 实测）+ 非 `<>` 的覆盖文字；
- 文字统一走 `cad_scan.normalize`（`\M+5XXXX` GBK MBCS 与 `\U+XXXX` 解码，MTEXT 取 plain_text）；
- `.dwg` 先用 `read_cad.convert_dwg_to_dxf(prefer_oda=True)` 转 DXF（临时目录用完即删）；
- 只输出图上事实（drawn），不做语义/构件/算量判定，`final_quantity=false`。
