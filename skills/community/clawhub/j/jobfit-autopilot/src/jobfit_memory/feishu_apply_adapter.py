"""Feishu ATSX adapter based on the existing workflow's verified selectors and safety model."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .apply_router import ApplyAdapter
from .ats_required_audit import audit_required_fields
from .browser_sessions import open_dedicated_session, validate_page_identity
from .legacy_feishu_filler import LegacyFeishuFormFiller
from .legacy_feishu_profile import audit_canonical_sections, build_canonical_form_profile
from .pre_submit_gate import run_pre_submit_gate


ATSX_INDICATORS = (".atsx-form-item", ".atsx-select", ".atsx-date-picker", ".atsx-checkbox-wrapper", ".atsx-radio-wrapper", ".atsx-input")
ATSX_CONTAINER = ".atsx-form-item,[class*='atsx-form-item']"
ATSX_LABEL = ".customResumeForm-fieldName,.atsx-form-item-label label,label,[class*='fieldName']"
SENSITIVE_WORDS = ("身份证", "护照", "银行卡", "政治面貌", "婚姻", "健康", "户口", "家庭", "紧急联系人")
DECLARATION_WORDS = ("声明", "背调", "合规", "承诺", "利益冲突", "授权")
CAPTCHA_WORDS = ("验证码", "扫码", "滑块", "captcha", "verification code")


def _checkpoint(text: str) -> str | None:
    lowered = text.lower()
    if any(word.lower() in lowered for word in CAPTCHA_WORDS):
        return "captcha_or_qr"
    if any(word in text for word in SENSITIVE_WORDS):
        return "sensitive_field"
    if any(word in text for word in DECLARATION_WORDS):
        return "declaration_field"
    return None


class FeishuApplyAdapter(ApplyAdapter):
    name = "feishu"

    def can_handle(self, manifest: dict[str, Any]) -> bool:
        url = str(manifest.get("official_url", ""))
        return manifest.get("source") == "feishu" or "feishu" in url or "sensetime.com" in url

    def verify_runtime_page(self, page: Any, manifest: dict[str, Any]) -> dict[str, Any]:
        """Trust the Runtime-owned Playwright Page, never a desktop screenshot.

        This guard is intentionally called before form inspection, filling,
        upload, or submit.  It allows the known Feishu detail/apply URL change
        while requiring the same HTTPS host and source position id.
        """
        job_id = str(manifest.get("source_job_id") or manifest.get("job_id") or "")
        if not job_id:
            return {"status": "BLOCKED", "reason": "manifest_job_id_missing"}
        return validate_page_identity(str(page.url), str(manifest.get("official_url") or ""), job_id)

    def check_login_session_on_page(self, page: Any, manifest: dict[str, Any]) -> dict[str, Any]:
        """Check whether the stored browser profile is authenticated.

        This deliberately inspects neither Cookie values nor tokens.  A redirect
        to the known login form proves the session is absent/expired; reaching
        the verified target form proves it is usable for the next Runtime step.
        """
        identity = self.verify_runtime_page(page, manifest)
        if identity.get("status") != "verified":
            return {"status": "BLOCKED", "reason": "runtime_page_identity_mismatch", "page_identity": identity}
        path = str(page.url).split("?", 1)[0].rstrip("/")
        if path.endswith("/login"):
            return {"status": "NEED_USER_LOGIN", "reason": "login_redirect", "page_identity": identity}
        try:
            text = page.locator("body").inner_text(timeout=5_000)
        except Exception as exc:
            return {"status": "BLOCKED", "reason": "login_state_read_failed", "detail": str(exc)[:240]}
        if "获取验证码" in text and "登录" in text:
            return {"status": "NEED_USER_LOGIN", "reason": "login_form_visible", "page_identity": identity}
        return {"status": "VALID", "page_identity": identity}

    def launch_runtime_session(self, manifest: dict[str, Any], analysis_id: int) -> dict[str, Any]:
        """Create the Adapter-owned Playwright session and verify ``page.url``.

        WorkBuddy receives only the serialisable result; it never receives a
        Page object or needs to know Feishu DOM selectors.
        """
        session = open_dedicated_session(
            analysis_id, str(manifest.get("official_url") or ""),
            job_id=str(manifest.get("source_job_id") or manifest.get("job_id") or ""),
            company=str((manifest.get("job") or {}).get("company") or ""), adapter=self.name,
        )
        identity = dict(session.get("page_identity") or {})
        if identity.get("status") != "verified":
            raise ValueError("Refusing to start an unverified Feishu ATS session.")
        return session

    def open_job(self, manifest: dict[str, Any]) -> dict[str, Any]:
        url = str(manifest.get("official_url", ""))
        if not url.startswith("https://"):
            return {"step": "open_job", "status": "blocked", "reason": "official_url_missing"}
        result = {"step": "open_job", "status": "planned", "url": url,
                  "evidence": "复用旧工作流的飞书 ATS 详情页 URL 结构；使用独立本地浏览器档案。"}
        if not manifest.get("browser_probe", False):
            return result
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel="chrome", headless=True)
                page = browser.new_page()
                page.goto(url, wait_until="domcontentloaded", timeout=45_000)
                page.wait_for_timeout(1_000)
                body = page.locator("body").inner_text(timeout=5_000)
                indicator_count = sum(page.locator(selector).count() for selector in ATSX_INDICATORS)
                checkpoint = _checkpoint(body)
                page_title = page.title()
                browser.close()
            return {**result, "status": "opened", "atsx_indicator_count": indicator_count,
                    "checkpoint_detected": checkpoint, "page_title": page_title}
        except Exception as exc:
            return {**result, "status": "blocked", "reason": "browser_probe_failed", "detail": str(exc)[:240]}

    def ensure_login(self, manifest: dict[str, Any]) -> dict[str, Any]:
        return {"step": "ensure_login", "status": "requires_user", "reason": "login_state_must_be_confirmed_in_dedicated_browser_profile",
                "safety": "不读取旧 Chrome Profile；扫码、短信或验证码只能由用户完成。"}

    def inspect_form(self, manifest: dict[str, Any]) -> dict[str, Any]:
        if not manifest.get("browser_probe", False):
            return {"step": "inspect_form", "status": "planned", "scope": "login后的 ATSX 表单仅检查结构，不读取或写入字段值"}
        # Public job detail normally has no ATSX controls until the user starts applying.
        opened = self.open_job({**manifest, "browser_probe": True})
        if opened.get("status") != "opened":
            return {"step": "inspect_form", "status": "BLOCKED", "reason": "job_page_not_open"}
        return {"step": "inspect_form", "status": "inspected", "atsx_indicator_count": opened.get("atsx_indicator_count", 0),
                "scope": "公开详情页；登录后的字段审计将在专用浏览器会话继续。"}

    def fill_profile(self, manifest: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
        fields = ["education", "skills", "projects"]
        return {"step": "fill_profile", "status": "planned", "fields_from_profile": fields,
                "selectors": {"container": ATSX_CONTAINER, "label": ATSX_LABEL, "indicators": list(ATSX_INDICATORS)},
                "safety": "只允许标准字段；敏感字段、声明、文件及提交控件不自动处理。"}

    def audit_form_on_page(self, page: Any) -> dict[str, Any]:
        """Read labels/required state only. All ATSX DOM knowledge remains inside this adapter."""
        try:
            fields = page.locator(ATSX_CONTAINER).evaluate_all("""items => items.map(item => {
                const label = item.querySelector('.customResumeForm-fieldName,.atsx-form-item-label label,label,[class*=fieldName]');
                const control = item.querySelector('input,textarea,[role=combobox],select');
                const text = (label?.innerText || '').trim();
                return {label:text, required:/\\*/.test(text) || Boolean(control?.required), value:control?.value || '', type:control?.type || ''};
            })""")
            required = [item["label"] for item in fields if item.get("required") and item.get("label")]
            completed = [item["label"] for item in fields if item.get("label") and str(item.get("value", "")).strip()]
            sensitive = [item["label"] for item in fields if _checkpoint(str(item.get("label", ""))) == "sensitive_field"]
            declarations = [item["label"] for item in fields if _checkpoint(str(item.get("label", ""))) == "declaration_field"]
            return {"status": "inspected", "field_count": len(fields), "required_fields": required, "completed_fields": completed,
                    "unresolved_sensitive_fields": sensitive, "unconfirmed_declarations": declarations}
        except Exception as exc:
            return {"status": "BLOCKED", "reason": "atsx_form_audit_failed", "detail": str(exc)[:240]}

    def canonical_form_profile(self, profile: dict[str, Any], resume_version: str,
                               temporary_fields: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return the ResumeBridge A/B profile as Feishu's only fact source.

        ATS resume parsing is intentionally absent from this function.  In
        particular, there is no classification path that could turn content
        creation (or any other free text) into an internship record.
        """
        return build_canonical_form_profile(profile, resume_version, temporary_fields=temporary_fields)

    def canonical_normalize_on_page(self, page: Any, profile: dict[str, Any], resume_version: str,
                                    temporary_fields: dict[str, Any] | None = None) -> dict[str, Any]:
        canonical = self.canonical_form_profile(profile, resume_version, temporary_fields)
        filler = LegacyFeishuFormFiller(page, canonical)
        stable = filler.wait_for_ats_prefill_stable()
        if stable.get("status") == "BLOCKED":
            return {"step": "canonical_normalize", "status": "BLOCKED", "wait": stable, "canonical": canonical}
        normalized = filler.normalize()
        return {**normalized, "wait": stable, "canonical": canonical}

    def semantic_audit_on_page(self, page: Any, canonical: dict[str, Any]) -> dict[str, Any]:
        """Compare DOM values with canonical profile values; non-empty extras block."""
        try:
            actual = LegacyFeishuFormFiller(page, canonical).snapshot()
            audit = audit_canonical_sections(canonical, actual)
            return {**audit, "expected_source": "private_A_B_profile_then_candidate_then_user_confirmation",
                    "actual_source": "runtime_owned_atsx_dom", "actual_sections": actual}
        except Exception as exc:
            return {"status": "BLOCKED_MISMATCH", "rows": [], "blocked_fields": ["semantic_audit_failed"],
                    "reason": "semantic_audit_failed", "detail": str(exc)[:240]}

    def ats_required_field_audit_on_page(self, page: Any, canonical: dict[str, Any]) -> dict[str, Any]:
        """Audit every ATS-required / invalid DOM field before semantic checks.

        This intentionally does not filter by the canonical Profile.  An ATS
        field remains an audited required field even where the Profile has no
        corresponding fact; that case is reported as ``NEED_USER_INPUT``.
        """
        try:
            raw_fields = page.locator(ATSX_CONTAINER).evaluate_all("""items => {
                const clean = value => String(value || '').replace(/\\s+/g, ' ').trim();
                const sectionNames = {education:'教育', internship:'实习', work:'工作', project:'项目', language:'语言', computer:'计算机技能', awards:'获奖'};
                const context = node => {
                    const identifiers = [node, ...node.querySelectorAll('[data-cy],[id]')]
                      .map(element => element.getAttribute?.('data-cy') || element.id || '').join(' ');
                    const match = identifiers.match(/(education|internship|work|project|language|computer|awards)\\[(\\d+)]/i);
                    return match ? {section: match[1].toLowerCase(), index: Number(match[2])} : {};
                };
                const valueOf = control => {
                    if (!control) return '';
                    const year = control.querySelector?.("span[data-cy='year']")?.textContent;
                    const month = control.querySelector?.("span[data-cy='month']")?.textContent;
                    if (/^\\d{4}$/.test(clean(year)) && /^\\d{1,2}$/.test(clean(month))) return `${clean(year)}-${clean(month).padStart(2, '0')}`;
                    if ('value' in control && clean(control.value)) return clean(control.value);
                    const child = control.querySelector?.('input,textarea,select');
                    if (child && clean(child.value)) return clean(child.value);
                    return clean(control.getAttribute?.('aria-label') || control.textContent);
                };
                const output = [];
                for (const item of items) {
                    const labelNode = item.querySelector('.customResumeForm-fieldName,.atsx-form-item-label label,label,[class*=fieldName]');
                    const baseLabel = clean(labelNode?.innerText).replace(/\\*/g, '').trim();
                    const contextValue = context(item);
                    const classText = `${item.className || ''} ${item.innerText || ''}`;
                    const required = /\\*/.test(clean(labelNode?.innerText)) || Boolean(item.querySelector('.atsx-form-item-required,[data-required="true"],[required],[aria-required="true"]')) || /(?:^|[-_ ])required(?:$|[-_ ])/i.test(classText);
                    const errorText = clean(item.querySelector('.atsx-form-item-explain-error,.atsx-form-item-error,[class*=error],[class*=invalid]')?.innerText);
                    const validation = Boolean(errorText) || /请填写|请选择|必填/.test(classText);
                    const periods = item.querySelectorAll("[data-cy$='periodInputBegin'],[data-cy$='periodInputEnd']");
                    if (periods.length) {
                        for (const period of periods) {
                            const end = String(period.getAttribute('data-cy') || '').endsWith('periodInputEnd');
                            const label = end ? '结束时间' : '开始时间';
                            const prefix = contextValue.section ? `${sectionNames[contextValue.section] || contextValue.section}${contextValue.index + 1}·` : '';
                            output.push({label, display: `${prefix}${label}`, actual: valueOf(period), required, validation_error: validation, ...contextValue});
                        }
                        continue;
                    }
                    const control = item.querySelector('textarea,input:not([type=file]),select,[role=combobox]');
                    if (!baseLabel && !required && !validation) continue;
                    const prefix = contextValue.section ? `${sectionNames[contextValue.section] || contextValue.section}${contextValue.index + 1}·` : '';
                    output.push({label: baseLabel, display: `${prefix}${baseLabel}`, actual: valueOf(control), required, validation_error: validation, ...contextValue});
                }
                return output;
            }""")
            return {**audit_required_fields(canonical, raw_fields), "raw_field_count": len(raw_fields),
                    "audit_scope": "asterisk|required|validation_error|red_or_invalid_control|请填写|请选择"}
        except Exception as exc:
            return {"status": "BLOCKED_MISMATCH", "rows": [], "needs_user_input": [], "mismatches": ["ats_required_audit_failed"],
                    "blocked_fields": ["ats_required_audit_failed"], "reason": "ats_required_audit_failed", "detail": str(exc)[:240]}

    def fill_profile_on_page(self, page: Any, profile: dict[str, Any], resume_version: str = "A") -> dict[str, Any]:
        """Compatibility entry point, now backed by the legacy canonical filler."""
        return self.canonical_normalize_on_page(page, profile, resume_version)

    def upload_resume(self, manifest: dict[str, Any], resume_path: str | None = None) -> dict[str, Any]:
        artifact = manifest.get("resume_artifact") or {}
        artifact_path = Path(str(artifact.get("path") or ""))
        if resume_path and Path(resume_path).resolve() != artifact_path.resolve():
            return {"step": "upload_resume", "status": "BLOCKED", "reason": "resume_path_not_from_manifest"}
        if not artifact_path.is_file():
            return {"step": "upload_resume", "status": "BLOCKED", "reason": "manifest_resume_file_missing"}
        if not artifact.get("uploadable"):
            return {"step": "upload_resume", "status": "BLOCKED", "reason": "manifest_resume_format_not_uploadable"}
        return {"step": "upload_resume", "status": "READY_FOR_UPLOAD", "path": str(artifact_path),
                "resume_version": artifact.get("resume_version"), "safety": "只接受 application_manifest.json 指定且经 hash 校验的文件。"}

    def upload_resume_to_page(self, page: Any, manifest: dict[str, Any]) -> dict[str, Any]:
        """Live primitive: use only after Gate READY; verifies the selected filename is rendered."""
        prepared = self.upload_resume(manifest)
        if prepared.get("status") != "READY_FOR_UPLOAD":
            return prepared
        path = prepared["path"]
        try:
            inputs = page.locator("input[type='file']")
            if inputs.count() < 1:
                return {"step": "upload_resume", "status": "BLOCKED", "reason": "resume_file_input_not_found"}
            inputs.first.set_input_files(path)
            filename = Path(path).name
            page.wait_for_timeout(500)
            body = page.locator("body").inner_text(timeout=5_000)
            if filename not in body:
                return {"step": "upload_resume", "status": "BLOCKED", "reason": "upload_success_not_visible"}
            return {"step": "upload_resume", "status": "completed", "filename": filename}
        except Exception as exc:
            return {"step": "upload_resume", "status": "BLOCKED", "reason": "upload_failed", "detail": str(exc)[:240]}

    def begin_application_on_page(self, page: Any) -> dict[str, Any]:
        """Enter the application form only; this is never a final submission."""
        try:
            for label in ("立即申请", "马上投递", "投递简历", "投递职位", "申请职位", "申请该职位", "申请"):
                control = page.get_by_role("button", name=label, exact=False)
                if control.count() < 1:
                    control = page.get_by_text(label, exact=False)
                if control.count() > 0:
                    control.first.click()
                    page.wait_for_timeout(1_000)
                    return {"step": "begin_application", "status": "completed", "control": label}
            return {"step": "begin_application", "status": "BLOCKED", "reason": "application_start_control_not_found"}
        except Exception as exc:
            return {"step": "begin_application", "status": "BLOCKED", "reason": "application_start_failed", "detail": str(exc)[:240]}

    def fill_extra_fields(self, manifest: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
        return {"step": "fill_extra_fields", "status": "planned", "field_policy": "inspect_each_label_then_fill_standard_only",
                "pause_on": ["sensitive_field", "declaration_field", "unknown_required_field", "captcha_or_qr"]}

    def pre_submit_check(self, manifest: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        return run_pre_submit_gate(manifest, context)

    def submit(self, manifest: dict[str, Any]) -> dict[str, Any]:
        if manifest.get("dry_run", True):
            return {"step": "submit", "status": "paused", "reason": "dry_run_stops_before_submit"}
        if not manifest.get("auto_submit_authorized", False):
            return {"step": "submit", "status": "paused", "reason": "policy_does_not_authorize_auto_submit"}
        return {"step": "submit", "status": "planned", "reason": "requires_live_browser_execution_and_final_field_safety_check"}

    def submit_page(self, page: Any, manifest: dict[str, Any], gate: dict[str, Any]) -> dict[str, Any]:
        """Actual click primitive, deliberately impossible unless policy and Gate both allow it."""
        if gate.get("status") != "READY":
            return {"step": "submit", "status": "BLOCKED", "reason": "pre_submit_gate_not_ready"}
        if manifest.get("dry_run", True) or not manifest.get("auto_submit_authorized", False):
            return {"step": "submit", "status": "BLOCKED", "reason": "auto_submit_not_explicitly_authorized"}
        try:
            button = page.get_by_role("button", name="提交申请", exact=False)
            if button.count() < 1:
                button = page.get_by_text("提交", exact=True)
            if button.count() < 1:
                return {"step": "submit", "status": "BLOCKED", "reason": "submit_control_not_found"}
            button.first.click()
            return {"step": "submit", "status": "clicked", "note": "must call verify_result_before_memory_write"}
        except Exception as exc:
            return {"step": "submit", "status": "BLOCKED", "reason": "submit_click_failed", "detail": str(exc)[:240]}

    def submit_first_live_test_page(self, page: Any, manifest: dict[str, Any], gate: dict[str, Any], confirmation: str) -> dict[str, Any]:
        """One-shot manual-confirmation path for the first live test only.

        This bypasses neither field checks nor human confirmation, and is separate
        from policy-authorized batch auto-submit.
        """
        if confirmation.strip() != "确认提交":
            return {"step": "submit", "status": "BLOCKED", "reason": "exact_user_confirmation_required"}
        if gate.get("status") != "READY" or not gate.get("manual_confirmation_required"):
            return {"step": "submit", "status": "BLOCKED", "reason": "manual_pre_submit_gate_not_ready"}
        try:
            button = page.get_by_role("button", name="提交申请", exact=False)
            if button.count() < 1:
                button = page.get_by_text("提交", exact=True)
            if button.count() < 1:
                return {"step": "submit", "status": "BLOCKED", "reason": "submit_control_not_found"}
            button.first.click()
            return {"step": "submit", "status": "clicked", "note": "first_live_test_user_confirmed"}
        except Exception as exc:
            return {"step": "submit", "status": "BLOCKED", "reason": "submit_click_failed", "detail": str(exc)[:240]}

    def verify_result(self, manifest: dict[str, Any]) -> dict[str, Any]:
        if manifest.get("dry_run", True):
            return {"step": "verify_result", "status": "not_applicable", "reason": "not_submitted"}
        return {"step": "verify_result", "status": "planned", "evidence": "look for ATS success state; never infer success from a click alone."}

    def verify_result_on_page(self, page: Any) -> dict[str, Any]:
        try:
            page.wait_for_timeout(600)
            text = page.locator("body").inner_text(timeout=5_000)
            signals = [value for value in ("申请成功", "投递成功", "已申请", "已投递") if value in text]
            return {"step": "verify_result", "status": "verified" if signals else "BLOCKED",
                    "signals": signals, "reason": "no_reliable_success_signal" if not signals else ""}
        except Exception as exc:
            return {"step": "verify_result", "status": "BLOCKED", "reason": "verify_failed", "detail": str(exc)[:240]}
