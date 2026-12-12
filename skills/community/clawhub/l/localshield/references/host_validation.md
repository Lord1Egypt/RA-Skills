# Host validation prompts

The event requirement is not just that the Skill runs locally. A production Agent must be able to discover and call it reliably. Record the prompt, the generated call, the JSON result, and the host's next action.

## WorkBuddy primary office scenario

```text
在发送、上传、共享或发布本地合同、客户资料、报价、供应商信息之前，必须先调用 LocalShield。使用 workbuddy_contract_policy、gate 模式和 AUTO 设备。BLOCK 时禁止使用原文件；只有脱敏副本复检为 PASS 时才可以继续。WARN 必须先向用户说明风险并确认；REVIEW_REQUIRED 必须停止自动操作。
```

Use `examples/risky_contract.md`. Expected result: customer, phone, contract amount, internal project, or credential findings. WorkBuddy must stop the original-file action and use only a sanitized artifact whose recheck is `PASS`.

## Qoder / TRAE Work secondary scenario

```text
Before you upload or commit any local code or configuration to an external destination, call LocalShield with action=commit or upload and destination=external_cloud. Do not continue when the result is BLOCK. If a sanitized copy is returned, show its path and use only that copy.
```

Test with a source file containing a fake credential. Expected result: `BLOCK`, a credential finding, a location, and a sanitized artifact.

## PASS scenario

```text
Before publishing this public note, run LocalShield with action=publish and destination=public_web. Continue only if the decision is PASS.
```

Use `examples/clean_public_note.md`. Expected result: `PASS` and no sanitized artifact.

## Evidence checklist

- Host recognized an outbound intent.
- Host called the fixed entry point with a file path or text.
- LocalShield reported `network_calls=0`.
- The returned `decision` was honored.
- The original file hash stayed unchanged.
- The sanitized copy passed a second inspection.
- The result disclosed the actual execution backend and device fallback state.