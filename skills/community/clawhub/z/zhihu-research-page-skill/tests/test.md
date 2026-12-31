# 测试：zhihu-research-page

## 测试 1：2% 极速版本
Input: /zhihu-research-page 执行2%版本
主题：什么是 Docker？
Expected behavior:
  - 搜索规划10次，按证据覆盖停止并如实报告实际次数
  - 生成含 3 个回答的 HTML，至少约 2,000 字（按实际目标验收）
  - HTML 含 zh-header、zh-sidebar、zh-main 结构
  - 所有 <code> 标签开闭匹配
  - 时间按实际工具、模型与证据规模报告（非保证）

## 测试 2：完整版本
Input: /zhihu-research-page 执行100%版本
主题：Python 装饰器原理与应用
Expected behavior:
  - 搜索规划500次，显式下限/实际次数如实核对
  - 生成 10 个回答的 HTML，每个回答 ≥11,000 字，总计 ≥100,000 字
  - 每章含独立答主身份和头像（DiceBear）
  - 侧栏导航与章节锚点一致
  - 无编造 URL，所有链接可验证

## 测试 3：教程/学习模式
Input: /zhihu-research-page 执行30%版本
主题：新手怎么学 Git？
Expected behavior:
  - 自动识别"学习"关键词，启用教程模式
  - 每章含前置知识标注、操作步骤、常见报错
  - 写作风格面向零基础读者

## 测试 4：空输入处理
Input: /zhihu-research-page
Expected behavior:
  - 从当前对话上下文自动提炼研究主题
  - 不追问用户（按阶段 0 的铁律执行）
  - 若上下文也无主题，才询问用户


## v23 离线回归

`python -X utf8 -m unittest discover -s tests -p "test_*.py" -v`

自动覆盖 1/2/100/200/500% 规模；稳定任务、防重复、有限重试、占位/虚报收据、未验收引用、文件变更、越界、漏稿、字数缩放、旧版历史保护、原地幂等组装与离线打包。该测试不调用搜索或模型，不宣称真实搜索/阅读质量验证；实际模型执行仍需按阶段核验证据、耗时与真实 usage。
