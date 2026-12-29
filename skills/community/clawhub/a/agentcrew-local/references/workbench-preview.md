# 工作台搭建器 · 0.6.0 预览接口（离线）

用户可以把项目需求交给自己的主管 Agent，让主管提议一份 **JSON 工作台配置**。预览入口仅检查草案。确认创建时，在同一账本原子添加新的命名空间成员和待办，不覆盖旧成员；派工、执行和验收仍走原有流程。无论预览或创建，都不会自动安装 Skill、启动模型或变更现有预算。

```powershell
python -X utf8 -I -B agent-crew/scripts/agentcrew.py --home ./my-ledger workbench-preview path/to/manifest.json
```

JSON 结构版本为 1。示例：

```json
{
  "version": 1,
  "name": "graphic-design",
  "roles": [
    {"id":"lead","responsibility":"策划与文案","tool":"mock","model":"design-brief","skills":["visual-style"]},
    {"id":"artist","responsibility":"布局与可编辑源稿","tool":"mock","model":"design-lead","skills":["layout"]},
    {"id":"critic","responsibility":"审稿","tool":"mock","model":"design-critic","skills":["layout"]}
  ],
  "steps": [
    {"id":"brief","role":"lead","goal":"确认活动海报要求","after":[],"acceptance":["明确尺寸、文案、风格"]},
    {"id":"make","role":"artist","goal":"制作版式","after":["brief"],"acceptance":["可编辑源文件","尺寸正确"]},
    {"id":"review","role":"critic","goal":"审稿","after":["make"],"acceptance":["字体和安全区合格","修改项已记录"]}
  ]
}
```

视频版本可以使用导演、视觉动效、审片三个角色，输入素材和脚本、动效设计、粗剪与审片作为任意长度的依赖图；不要把任何工具或模型写死成唯一主管。真实模型只能使用已注册映射，未核实模型列为待处理。缺失和重名 Skill、无效角色、循环依赖和缺少验收规则等均会被提示或拒绝。现有技能索引尚未扫描的项目会显示缺失，不会自行下载。

`ready_to_create` 只表示草案通过结构和已登记能力检查；`live_ready` 始终为 false，模型可用性、权限、额度和付费状态必须独立验证。预览不会修改账本。确认当前预览无阻塞后，可将返回的 confirmation 值交给下面的显式创建命令。


## 显式创建（只入队）

```powershell
python -X utf8 -I -B agent-crew/scripts/agentcrew.py --home ./my-ledger workbench-create path/to/manifest.json --confirm <当前预览返回的confirmation>
```

确认指纹绑定准确草案、角色/任务命名空间和本地 Skill 当前内容。草案修改、技能版本变化、冲突、重名或重复创建，必须重新预览并处理，不会覆盖旧成员或任务。创建在同一个 SQLite 账本的单一事务中完成，任一步失败全部回滚。验收规则随任务保存，但不会自动审批；所有任务保持 queued，任何真实运行仍须另外确认额度与授权。

原统一看板「任务动态」中的「搭建工作台」区可以查看当前 Skill 名称、粘贴主管生成的草案或通用模拟示例、预览，然后显式二次确认创建。示例和预览不创建任务。暂不自动由本服务调用模型把自然语言转成 JSON；使用者可以选择自己的主管 Agent 来提出草案。

## 共享 Skill 索引

沿用用户登记的共享技能目录和 catalog.tsv，不复制、下载安装或运行任何技能。现有注册命令 `skills add-root`、`skills add-catalog`、`skills scan`、`skills list`、`skills assign` 可管理引用。重复的相同内容只计一个名称，不同版本保留路径/哈希并标注冲突；共享版本未明确时阻止分配，明确项目内覆盖保持现有行为。目录或catalog整体不可读时保留之前索引，不静默清空。

索引/分配并不表示第三方模型能够执行 Skill 所需的程序：仍需独立核实工具接口、文件权限及依赖；无自动安装或执行权限。现有 catalog 不会被改写。
