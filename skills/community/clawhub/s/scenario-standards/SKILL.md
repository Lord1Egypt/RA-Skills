---
name: scenario-standards
description: >-
  Development scenario routing and phase standards methodology. Triggers when user requests involve writing/modifying/designing/deploying code.
  Greenfield: 想做、从零、新项目、做一个、帮我搭个、写个App、创建服务、初始化、脚手架、new project、scaffold、greenfield、build from scratch.
  Feature: 加功能、新增、迭代、实现、添加、支持、接入、集成、add feature、implement、integrate、enhancement.
  Bug fix: 报错、bug、不工作、崩溃、异常、出错、失败、返回500、空指针、panic、error、crash、fix、hotfix、debug、troubleshoot.
  Refactor: 重构、优化、太慢、太乱、清理、改进、性能、拆分、refactor、optimize、perf、cleanup、restructure.
  Deploy: 部署、上线、发版、容器化、发布、deploy、release、CI/CD、Docker、K8s、helm、rollout、ship.
  Implicit triggers: pasting build errors, PRD → implementation, design DB/API, write tests.
  Explicit override: @phase:requirement|architecture|backend|frontend|devops
metadata:
  author: shipmate
  version: "1.2.1"
  openclaw:
    emoji: "📋"
    requires:
      bins:
        - python3
---

# scenario-standards

Match the task to a scenario and load only the relevant guidance. Under `workflow-orchestrator` schema v2, `execution_profile` sets mandatory steps/roles and `scenario` sets technical concerns; light/standard satisfy checks concisely without fabricating separate phase artifacts.

## Scenario Routing

| Scenario | Triggers | Reference |
|---|---|---|
| Greenfield | 从零、新项目、scaffold、greenfield | `references/scenarios.md` (Scenario 1) |
| Feature | 加功能、新增、implement、integrate | `references/scenarios.md` (Scenario 2) |
| Bug Fix | 报错、bug、crash、fix、debug | `references/scenarios.md` (Scenario 3), `references/bug-fix-modes.md`, `references/bug-fix-gotchas.md` |
| Refactor / Perf | 重构、优化、太慢、refactor、perf | `references/scenarios.md` (Scenario 4) |
| Deploy | 部署、上线、CI/CD、Docker、K8s | `references/scenarios.md` (Scenario 5) |

Phase checklists (`Requirement`, `Architecture`, `Backend`, `Frontend`, `DevOps`): load `references/checklists.md` as needed.

## Core Rules

1. Apply only phases relevant to the authorized task; record factual reasons for inapplicable ones.
2. Establish scope, acceptance, and impact before editing. Invoke `/coding-tactics` at implementation phases.
3. No drive-by refactoring, over-engineering, or hardcoded environment detection.
4. For bug fixes: read `references/bug-fix-gotchas.md` first, state a testable `file:line` hypothesis before editing, stop after 3 failed hypotheses, and complete the sibling blast sweep before claiming fixed.
5. Always end with concrete verification commands.

## Recording

Uses `scripts/shipmate_record.py` (joins `SHIPMATE_WORK_ITEM`/`--wi` or standalone log; exit 4 if data dir unwritable—report, do not redirect `XDG_DATA_HOME`).

```bash
python3 scripts/shipmate_record.py note scope --data '{"scenario":"bug-fix","phase":"backend","affected_files":["src/x.py"],"scope_boundary":["src/"],"acceptance_criteria":["..."],"non_goals":[]}'
python3 scripts/shipmate_record.py note hypothesis --data '{"status":"open|confirmed|ruled_out","location":"src/x.py:42","summary":"..."}'
python3 scripts/shipmate_record.py note fix-result --data '{"status":"resolved","root_cause":"...","sibling_checked":3,"sibling_fixed":1,"regression_guard":"tests/test_x.py::test_y"}'
python3 scripts/shipmate_record.py derive scope
```

## Output

- **Greenfield / Feature / Refactor / Deploy**: Change Summary, Verification Commands, Rollback Plan, Context Summary (complex tasks only).
- **Bug Fix**: use the structured `Status / Root cause / Fix / Sibling sweep / Confirmed / Regression guard / Verification` block in `references/scenarios.md`.
