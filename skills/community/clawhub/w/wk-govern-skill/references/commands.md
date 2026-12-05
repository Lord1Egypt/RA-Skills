# 操作接口

命令在 govern 目录执行，python 为已确认的 Python 3.10+。脚本返回结构化 JSON；agent 按偏好语言组织用户报告，不直接倾倒 JSON。

## 初始化与配置

```powershell
python scripts/govern.py status
# 先询问语言并说明用途，确认后记录；不会扫描技能。
python scripts/govern.py setup --language zh-CN --description-language follow
# 可选 en、ja 等目标语言或 original。指定根时只登记所列端：
python scripts/govern.py setup --language en --description-language original --source 'D:\Skills' --agent 'codex=C:\Users\Example\.codex\skills'
# 已有配置时无需重复 setup；写入审阅材料前先准备工具自身目录：
python scripts/govern.py prepare
```

默认登记当前用户已存在的已知 agent 根，不创建目录。全局参数 `--root <govern目录>` 放子命令前，正常使用无需指定，测试可设隔离目录。根路径须绝对且不重叠。

prepare 要求已有有效配置，幂等创建本目录 reports，并返回 `prepared`、`reports` 与 `active_files_touched=false`；不扫描、不改配置、不创建 agent 根。只使用返回的 reports 路径保存审阅材料。路径已被文件或链接占用、不可写时明确失败，不覆盖已有内容，不自动提权。

将以下规则合入已有配置，不覆盖语言与 roots：

```json
{
  "ecosystems": {"example": {"prefixes": ["example-"], "members": ["other-name"]}},
  "skills": {
    "example-tool": {
      "aliases": ["market-example-tool"], "ecosystem": "example",
      "category": "engineering", "deploy_to": ["codex"]
    }
  }
}
```

skills 还可记录 exclusive_to、naming_exception、independent_paths 和已核实的 source。source.kind=ecosystem 可提供 update_entry，仅作待读入口，不能自动执行。规则须有明确依据或用户选择。

运行 prepare 后，将审阅好的完整配置存在返回的 reports 目录，再 `configure --file <配置文件>`，由脚本校验后保存。setup 修改语言时应保留已配置根；明确重新提供根名单时才替换。

## 盘点、检查与索引

```powershell
python scripts/govern.py scan --skill example-tool
python scripts/govern.py check --skill example-tool --skill another-tool
python scripts/govern.py scan --ecosystem example
python scripts/govern.py scan --ecosystem prefix:example-
# 只有明确的全量需求才使用：
python scripts/govern.py scan --all
python scripts/govern.py index
python scripts/govern.py index --agent water
```

不提供范围会报错。`--agent` 可把本次处理限制在指定端；不传时覆盖所有已配置端。scan 只枚举各根一级目录名，无 `SKILL.md` 的分类目录继续下钻到技能目录（最多 4 层，跳过隐藏与缓存目录），不读无关技能正文。增量保留其他技能的历史记录和 checked_at，不声称它们本次已检查。index 只读记录，按物理实体去重，不重扫。

not_found、缺失根、未知别名、incomplete_read 要明确解释，不能声称已全覆盖。没有标签只列待分类，不强改源文件。

INDEX.md 的 `agents` 列记录上次观察到实体或链接的根：`global` 仅表示全局真源存在；其他端名表示对应根中观察到该技能。`index --agent` 只导出指定端的快照，并在 Scope 行注明；不传时导出全部已配置端。它们均不直接证明当前会话已注册、可调用或依赖已就绪。向 router 交接时保留这些观察值，当前可用性由会话清单和必要的定向核实确认。

## 更新

```powershell
# 只检查本地状态，不能据此回答是否已有上游新版：
python scripts/govern.py updates --skill example-tool
# 有明确远端检查需求时；Git 可自动查远端 revision：
python scripts/govern.py updates --skill example-tool --remote
python scripts/govern.py stage-git --path <实体目录> --revision <目录指纹>
# 市场或生态：按已核实流程获取到暂存目录，再接入：
python scripts/govern.py stage-copy --path <实体目录> --revision <目录指纹> --from <新版技能目录> --upstream-revision <已核实版本>
# 读返回 stage 内的 payload/SKILL.md，按新版内容拟定简介。
python scripts/govern.py apply-update --stage <返回的stage目录> --text <新版目标语言简介>
python scripts/govern.py apply-update --stage <返回的stage目录> --text <新版目标语言简介> --apply
```

updates 默认仅查本地状态，不声称检查了远端或发现新版。市场/生态远端检查由 agent 沿已核实入口完成，不猜命令。任一项失败即停止批次。

需要核实 Git 上游版本且已有相应授权时使用 `--remote`；以返回的 `remote_checked` 和远端结果说明实际覆盖范围。`ready_for_staging` 表示满足本地暂存条件，不表示“发现新版”或“已是最新版”。`remote_checked=false` 可能是未请求远端检查，也可能是检查未完成，须结合本次参数和错误说明原因。

`seal-stage` 与 `apply-update` 的 `--stage` 都接收返回 JSON 中 `stage` 字段的目录路径，例如 `<外置工作目录>/staging/<id>`，不能只传 `id`、指纹或 `payload`/`editable` 子目录。路径含空格时加引号；封存后改用本次返回的新 `stage` 路径。

revision 使用 scan 的实体 fingerprint；apply-update 同时验证安装和暂存的指纹及 Git HEAD。目标语言 original 可省略 text，其他目标须提供审阅后的简介。入口改名先拒绝再讨论。有本地改动、未推送提交、分叉历史或复制安装基线未知时，先审阅并讨论处理方案；确定接受替换后用 --allow-local-changes 重新暂存，日志保留这项决定。未知基线允许先暂存供审阅，不允许直接替换。

### 保留本地定制的 Git 更新

先检查目标与新版差异，和用户确定哪些本地内容保留、哪些采用新版；已确认的方案不重复询问。由 agent 编辑内容，工具管理仓库元数据和文件替换。不要对活跃目录执行 pull 或直接合并。

```powershell
# revision 取本次检查的活跃目录 fingerprint；仅在保留方案已确定后加 allow-local-changes。
python scripts/govern.py stage-git --path <实体目录> --revision <目录指纹> --allow-local-changes --editable
# 只编辑返回的 editable_path，将确定保留的正文和脚本改动合入新版。
# payload 是原始候选，含工具保留的 .git，不可手工修改。
python scripts/govern.py seal-stage --stage <原stage目录> --revision <original_candidate_revision>
# 使用封存返回的 stage，按合并后的能力拟定简介；先预览再应用。
python scripts/govern.py apply-update --stage <封存返回stage> --text <新版目标语言简介>
python scripts/govern.py apply-update --stage <封存返回stage> --text <同一简介> --apply
python scripts/govern.py check --skill example-tool
```

`editable_path` 固定为原 stage 内的 editable，不含 .git；seal-stage 不接收外部来源路径。`original_candidate_revision` 是原候选内容指纹，不能用编辑后的指纹代替。工具验证活跃目标、原候选内容及 Git HEAD 后，将编辑结果与保留的仓库元数据形成新 stage，并记录 parent_stage/parent_candidate_revision。原 stage 保留；无内容变化返回原 stage 和 reused=true。封存不修改活跃文件，也不替代 apply-update 的再次校验或用户授权。

复核活跃目录的保留内容、新版能力、简介和 Git HEAD，保留返回的 backup 与操作报告。未运行候选任务时，不能把内容检查写成功能实测。干净更新继续使用原 stage-git；市场、生态取件和 stage-copy 接口不变。

暂存或封存出错时停止本批，活跃技能未被这些命令写入，证据在返回的外置 staging 中；没有 manifest 的部分目录不可用于 apply-update。按错误处理：

| 错误 | 下一步 |
| --- | --- |
| stage_must_be_inside_govern | 核对本次使用的 govern 根目录，将返回的 stage 目录路径原样传给 --stage；不要只传 id 或子目录，也不要把外部目录移进来绕过校验。 |
| local_changes_review | 先确定保留或替换方案，再用 allow-local-changes 重新暂存。 |
| revision_conflict、git_revision_conflict、candidate_git_revision_conflict、candidate_repository_conflict | 定向检查活跃目标与原候选，保留旧证据，按新检查结果重新暂存；不要改指纹或强行覆盖。 |
| editable_stage_required、fixed_editable_directory_required、linked_write_path | 使用 stage-git --editable 返回的原 stage 与固定真实编辑目录，不重定向到其他路径。 |
| candidate_entry_required、upstream_name_change_requires_discussion、candidate_description_required | 恢复合法 SKILL.md、原 name 和非空简介；改名需求另行讨论。 |
| editable_contains_git_metadata、incomplete_tree_or_internal_links、self_update_payload_contains_runtime_data | 从编辑目录移除误带的 Git 元数据、内部链接或本机运行数据，重新审阅后封存；不动活跃技能或原 payload。 |
| git_update_requires_repository_payload | Git 定制更新改用上述可编辑暂存路线，不把无 .git 的编辑副本直接交给 stage-copy。 |

应用失败查看报告中的 recovery_archive、backup、restored/restore_error：恢复成功仅代表当前项恢复，已成功项不回退；恢复失败保留现场和备份，说明活跃文件可能受影响，停止本批。不要自动重试或扩大权限。

## 描述与结构修复

```powershell
python scripts/govern.py description --path <实体目录>/SKILL.md --revision <入口revision> --text <简介>
python scripts/govern.py description --path <实体目录>/SKILL.md --revision <入口revision> --text <简介> --apply
# 存在受支持的 YAML 文件时，description 额外提供 --tree-revision <实体fingerprint>。
# 真源无需改写时，只同步已有端侧简介：
python scripts/govern.py sync-description --path <实体目录> --revision <实体fingerprint>
python scripts/govern.py sync-description --path <实体目录> --revision <实体fingerprint> --apply
# 先配置 deploy_to 并确定隔离或链接调整方案：
python scripts/govern.py repair --path <局部目标目录> --source <真源实体目录> --revision <目标状态> --source-revision <真源指纹>
python scripts/govern.py repair --path <局部目标目录> --source <真源实体目录> --revision <目标状态> --source-revision <真源指纹> --apply
```

description revision 是入口字节 SHA-256。允许任意目标语言，80 字仅提醒，默认预览。apply 不替代用户授权。

写入类命令（`description`、`sync-description`、`stage-*`、`apply-update`、`repair --source`）的目标必须是配置根内、路径无隐藏段、含 `SKILL.md` 的技能目录；分类子目录（多层结构）同样允许。`repair` 的局部目标仍必须是该端根的直接子目录。

存在 `agents/openai.yaml` 时，description 必须额外提供 scan 的实体 fingerprint 作为 `--tree-revision`，同时保护两份文件。同步仅替换已有 `interface.short_description` 的标量值，保留名称、策略、依赖及其他字节；不新增文件或字段。该字段存在时真源必须为 25–64 字符单行文本，不符合则返回 `metadata_description_needs_refinement`，先精炼真源再重试；不能丢失关键含义。`sync-description` 不改真源，不调用翻译服务。

scan/check 增加 host_metadata（字段值、文件 revision、名称、unsupported 及同步状态），并报告 metadata_mismatch、metadata_needs_refinement、metadata_invalid、metadata_unsupported。INDEX 的 metadata 列只代表上次文件检查结果，旧记录显示 not_checked，不代表界面实测。未知 YAML/YML 不修改、不声称已覆盖。

预览返回 changed_files、tree_revision、host_metadata；一致时 unchanged=true，不写文件、不生成备份。应用采用同一完整技能备份，在写入前再次核对目录指纹；两份文件任一失败均恢复本项已写入且未被外部改动的内容，保留外部并发修改并停止。更新应用自动同步审阅后的最终简介，预览返回 metadata_changed_files；已有 display_name 的变化或移除会被拒绝。revision 冲突重新检查，不自动覆盖。

repair 目标状态：实体用 fingerprint，不存在用 absent，链接用 operations.link_stamp(Path(...)) 返回的状态。仅允许配置中局部直接子目录和真源直接子目录。内容不同先讨论，明确后才加 allow-drift；独立同名技能不应替换。

repair 预览返回只读 `preflight`：工具是否存在、链接能力是否尚未确认；不创建测试链接，不能据此保证实际写入成功。Windows 通过 PowerShell New-Item 使用系统 junction 能力，不需要另装名为 junction 的包；能力还受目标文件系统、宿主权限和沙箱影响。

确认执行后，先在目标父目录创建本次 `.wk-govern-junction-<操作id>` 临时链接并核实目标，再复核源和原项 revision，随后隔离原实体到外置工作区或移除原链接点，将准备好的链接重命名为正式入口。结束定向复核；不会先移动原项再试探能否建链接。只清理本次可核实的临时链接点，不递归删除其目标；清理失败保留现场路径。

### 链接失败的状态与处理

| 返回状态 | 处理 |
| --- | --- |
| `status=completed`、`applied=true` | 本次修复完成，查看复核结果。 |
| `status=skipped`、`batch_action=continue_independent` | 已识别工具缺失、权限限制或不支持；原项未改，临时项已清理。该端链接修复未完成，只继续其他已授权且独立任务；暂停依赖该修复的操作。 |
| `status=failed` 或普通错误 | 未知原因、超时、版本冲突或已触及原项；恢复当前项并停止本批，保留已成功项。 |
| `restored=false` 或 `cleanup_succeeded=false` | 不声称已恢复；查看 restore_error/cleanup_error、quarantine 和 temporary_link，保留现场并停止。 |

skipped 仍返回 `ok=false` 和非零退出码，不可当作修复成功；调用方同时读取 status 和 batch_action，不能仅凭退出码决定是否停止其他独立任务。其他旧错误继续默认 stop。未触及活跃文件的普通材料准备错误可在原授权范围内修正明确原因；不反复重试，不把版本冲突当参数笔误覆盖，也不自动复制、提权或切换链接机制。

错误报告提供 `phase`、`diagnostics` 中的 reason/command/returncode/stdout/stderr；恢复错误另有 `restore_diagnostics`。仅按明确异常类型或 PowerShell 结构化字段归类，无法确定时 reason=unknown。`active_files_touched` 保守标记是否已尝试修改原项；`restored` 表示原项是否经复核回到原状态，`recovery_attempted` 才表示是否实际尝试恢复。环境跳过时即使 restored=true，也不能说执行了回滚。

普通用户只需看到“该端链接修复未完成，原项已保留”、可核实的原因及下一步。批次内汇总提醒一次，结尾列出未完成项；重复实体和可用端记录仍按实际状态报告，详细技术输出留在 reports。

## 合并与隔离

CLI 不提供独立隔离命令；隔离由归档 API 组合完成，顺序固定：

1. **备份**：`arc.archive_path(root, 'backups', target)` 取目标包路径。目标已存在时，先 `arc.create_archive(target, 同目录/<stem>.tmp.zip, root, target)`，再 `os.replace(tmp, dest)`。
2. **隔离**：同法成 `quarantine/<位置哈希>.tmp.zip` → `os.replace` 成正式包 → `arc.inspect_archive(dest)` 核对 target／scope／entries → `arc.remove_tree(target, <该端技能根>)`。
3. **合并**：保留方的正文由 agent 亲自写，工具不代写；前后各扫一次，核对条目数与问题数的变化。

- `create_archive` 以 `'x'` 模式建包，目标已存在即 `FileExistsError`；tmp + `os.replace` 既绕开它，也满足“成功后才替换旧包、不留历史链”。
- `remove_tree` 的第二参数是删除边界，传错即 `cleanup_outside_workspace`；删前必须先 inspect，且原位置不能是 junction。
- 被隔离方的独有 `references/` 先复制进保留方目录再移除原位置；合并后重扫，条应减少且问题数仍为 0。

## 验证与打包

```powershell
python -m unittest discover -s tests -v
python scripts/govern.py package
```

package 无需初始化，不读取实库，生成 dist/wk-govern-skill.zip；排除配置、清单、索引、报告、备份、隔离、暂存、Git、dist 和 Python 缓存，不安装或上传。

Windows junction 测试需要链接创建权限，只用隔离库。结构、元数据与实际功能分别报告；revision 冲突重新读取，不反复加 apply。


## 归档与迁移

每个实际技能位置只保留一份 `backups/<位置标识>.zip`，更新和简介修改共用完整备份；每个原位置只保留一份 `quarantine/<位置标识>.zip`。位置标识为规范化绝对路径的 SHA-256，不同端实体不互相覆盖。ZIP 内 `entity/` 是内容，`manifest.json` 记录文件哈希、属性、目标、scope 与 archive_revision。

先在外置工作区生成并验证候选，再操作和复核活跃技能，成功后原子替换旧包。失败保留旧正式包和本次必要恢复现场，停止相关批次。`backup_format` / `quarantine_format` 为 zip，`*_replaced` 表示覆盖旧包；`backup_revision` / `quarantine_revision` 标识此次归档。历史报告不等于历史备份：使用前对照 ZIP 的 archive_revision；已被替代的旧版本不可恢复，不把稳定路径当前内容当成旧报告的备份。

外置工作目录为用户主目录下 `.agents/wk-govern-data/<govern实例路径SHA-256>/`，staging 与 transactions 均在其中。不得位于已配置技能根内或通过链接绕回技能目录。路径限制失败时停止，不改用库内暂存。原 stage 命令、封存和应用参数不变，始终传返回的完整 stage 路径。

```powershell
python scripts/govern.py migrate-archives
python scripts/govern.py migrate-archives --apply
```

先展示预览的来源、保留项及被替代项；明确选择治理旧归档后执行。迁移按原位置只保留最近一次有效记录，先校验 ZIP、写迁移记录，再清理已核实旧数据；归属不明、顺序有歧义或内容变化时停止相关项。迁移记录在 reports/archive-migration.json，保留旧路径映射；清理中断可重新运行。旧 staging 如存在则迁往外置工作区，更新固定编辑目录和父暂存引用；后续从迁移记录的新路径继续，不沿用旧库内路径。

旧简介备份原本只有 SKILL.md，迁移标为 `scope=entry_only`，只能恢复入口；不拼接当前资源冒充历史完整技能。新备份均为 `scope=full`。迁移预览不扫描或修改其他技能。

自动失败回滚优先读取本次 `recovery_archive`，验证后解压到外置事务目录并恢复当前项；`restored`、`restore_error` 和 `cleanup_error` 决定是否保留现场。普通用户仅需知道完成状态和未完成项。

需要手动恢复时，由 agent 使用 `archives.inspect_archive(Path(zip路径))` 核对目标、scope、archive_revision 与报告，使用 `archives.extract_archive(Path(zip路径), Path(外置工作目录)/"restore-唯一标识")` 安全解压，先比较差异并确认目标，随后沿用 synchronize 恢复完整技能、restore_attributes 恢复文件属性并复核；entry_only 只恢复 SKILL.md。不要用 ZIP 直接覆盖治理配置或把它展开到技能发现目录。损坏、越界或链接条目一律拒绝，保留原包，不自动重试。
