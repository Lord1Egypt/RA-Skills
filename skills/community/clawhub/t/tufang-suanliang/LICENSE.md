# Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)

The scripts and documentation in this Skill are licensed under the Creative Commons
Attribution-NonCommercial-ShareAlike 4.0 International License.

You are free to share and adapt this material for non-commercial purposes, provided you
give appropriate credit and distribute your contributions under the same license.

Full license: https://creativecommons.org/licenses/by-nc-sa/4.0/

## 适用范围与免责

本技能的产出是**工程量计算辅助结果**，不是结算依据。计量与计价须由具备相应资格的
造价人员复核，并按项目适用的清单规范、定额与合同约定执行。

几何算法在理想面上有解析解校验（见 `tests/selftest.py`），但真实地形、土层与施工
条件的离散性无法由算法消除。结果中的精度档位、`final_quantity` 标记与 `assumed`
标记必须随量一并传递，不得剥离后使用。

## 第三方组件

- 无强制第三方依赖，全部算法由标准库实现。
- `openpyxl` 为可选依赖，仅在导出 `.xlsx` 时使用，遵循其 MIT 许可。
- 识图与几何提取由底座 `cad-file-reader` 提供，本技能不内嵌任何 CAD 解析代码。
