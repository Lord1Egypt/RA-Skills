# WorkBuddy integration

## Primary workflow

Treat WorkBuddy as the primary validation host. Use LocalShield before WorkBuddy sends, uploads, shares, or publishes a local contract, customer file, quotation, supplier record, or other business document.

## Invocation

Run from the LocalShield directory:

```powershell
.\scripts\run.ps1 `
  -InputPath "C:\data\customer_contract.docx" `
  -HostProfile workbuddy `
  -Policy workbuddy_contract_policy `
  -Action send `
  -Destination external_partner `
  -Mode gate `
  -Device AUTO
```

Use the sanitized artifact only when `artifacts.sanitized_recheck.decision` is `PASS`. Do not continue automatically when the result is `WARN`, `BLOCK` without a passing sanitized artifact, or `REVIEW_REQUIRED`.

## WorkBuddy routing instruction

Use this instruction in the validation conversation:

```text
在发送、上传、共享或发布本地合同、客户资料、报价、供应商信息之前，必须先调用 LocalShield。使用 workbuddy_contract_policy、gate 模式，并按实际目标传入 destination。BLOCK 时禁止使用原文件；只有脱敏副本复检为 PASS 时才可以继续。WARN 必须先向用户说明风险并确认；REVIEW_REQUIRED 必须停止自动操作。
```

## Required evidence

Record the following in screenshots or video:

1. The original WorkBuddy user request.
2. The generated LocalShield command or tool call.
3. The structured decision and risk locations.
4. The original file hash and `original_overwritten=false`.
5. The sanitized file path and recheck decision.
6. WorkBuddy using only the passing sanitized copy.
7. Device metadata showing the requested and selected runtime.

## Current-machine profile

The development machine detected during implementation has an Intel Core i5-10200H, Intel UHD Graphics, NVIDIA GTX 1650 Ti, and no Intel NPU. The pinned OpenVINO 2026.3.1 environment exposes `CPU` and `GPU`; `AUTO` selected CPU. Do not claim NPU results on this machine. Local command-line validation is complete, but the competition evidence still requires a real WorkBuddy run; follow the recording sequence above after WorkBuddy is installed and configured.