---
name: time-engine-session-handoff
description: Resume a task after context loss or prepare a session handoff by tracing a decision to its evidence. Use when two reports agree and withdrawing a source could change the next action.
---

# Time Engine · Session handoff

**Two reports agree. One source is withdrawn. Can you still act?**

Two reports say a shelf is stocked. The next session learns that scanner M71 was faulty. Choose the next move in each case, then check it below.

| Case | Report 1 | Report 2 |
|---|---|---|
| A | Reading from M71 | Copy of the same M71 reading |
| B | Reading from M71 | Independent, still-valid reading from M92 |

In A, mark the stock unconfirmed and request a fresh check. In B, keep the stock notice and point to the M92 reading. If the handoff says only “checked twice,” ask which scanner supplied the second report.

Carry one decision from your own task in three lines. Record a reference the next session can actually reopen.

```text
Current decision:
Source to withdraw for this test:
Surviving evidence (or the missing fact to ask for) → next action:
```

For a decision between proposals, keep the original proposal and the message that adopted it. Time Engine's continuity preview reopens both from a decision bookmark. [Agent guide](https://github.com/residual-chart-lab/time-engine/blob/main/FOR_AGENTS.md) · [Runnable preview and checksum](https://github.com/residual-chart-lab/time-engine/releases/tag/continuity-preview-v0.2-2026-11-26)

**Field notes welcome.** If you choose to share a trial, the lab welcomes the move you chose and the evidence you kept. A synthetic example is welcome. Contact: residual.chart.lab@gmail.com.

## 日本語

二つの報告が「在庫あり」で一致した。翌日、読み取り機M71の故障が分かった。どちらもM71の同じ読み取りに由来するなら、在庫を未確認に戻して測り直す。二つ目が今も有効なM92の独立した観測なら、その原票を根拠に表示を続ける。「二回確認した」とだけ残っていたら、二回目の出所を一つ聞く。

自分の仕事から判断を一つ選び、次の担当へ三行で渡そう。「現在の判断」「今回はどの根拠を外すか」「残る原文、または必要な質問 → 次の一手」。提案を採用した記録なら、提案と採用を決めた発言の両方に戻れるようにする。
