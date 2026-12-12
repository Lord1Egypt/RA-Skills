"""Feishu ATSX filler using the legacy ResumeBridge profile vocabulary.

This is intentionally a narrow adapter.  It consumes the exact V2 profiles
already used by ``apply-workflow`` and never treats parsed-resume DOM content
as a source of candidate facts.  Its most important safety rule is that a
zero-entry canonical section never receives an ``add`` action.
"""

from __future__ import annotations

import re
from typing import Any

from .legacy_feishu_profile import FORM_SECTION_KEYS, REPEAT_CONFIGS, REVERSE_LABEL_ALIASES, _clean, form_label_for, normalize_value


ATSX_CONTAINER = ".atsx-form-item,[class*='atsx-form-item']"
ATSX_LABEL = ".customResumeForm-fieldName,.atsx-form-item-label label,label,[class*='fieldName']"
SECTION_SELECTOR = ".createFormSection-text,.createFormSection-title,[class*='section-text'],[class*='section-title'],h2,h3,h4"
REPEAT_ITEM_SELECTOR = ".resumeEditForm-item,[class*='resumeEditForm-'],[class*='careerItem'],[class*='record-item']"


def build_fill_plan(canonical: dict[str, Any]) -> list[dict[str, Any]]:
    """Build a deterministic fill plan without looking at ATS parser values."""
    plan: list[dict[str, Any]] = []
    for key in FORM_SECTION_KEYS:
        entries = canonical.get("sections", {}).get(key, {}).get("entries", [])
        plan.append({"section": key, "expected_count": len(entries), "allow_add": bool(entries), "entries": entries})
    for key in ("basic", "self"):
        values = canonical.get("sections", {}).get(key, {}).get("values", {})
        plan.append({"section": key, "expected_count": 1 if values else 0, "allow_add": False, "values": values})
    return plan


class LegacyFeishuFormFiller:
    """Port of the verified ResumeBridge ATSX section and label conventions.

    The old extension's selectors are retained verbatim where Playwright has a
    matching primitive.  We deliberately stop rather than guessing when a
    select/date/repeater control cannot be located.
    """

    def __init__(self, page: Any, canonical: dict[str, Any]) -> None:
        self.page = page
        self.canonical = canonical

    def wait_for_ats_prefill_stable(self) -> dict[str, Any]:
        """Wait only; never press the ATS 'parse and overwrite' controls."""
        try:
            self.page.wait_for_timeout(1_000)
            return {"status": "completed", "action": "waited_for_ats_prefill", "parser_action": "not_clicked"}
        except Exception as exc:
            return {"status": "BLOCKED", "reason": "ats_prefill_wait_failed", "detail": str(exc)[:240]}

    @staticmethod
    def _normal_label(label: str) -> str:
        return "".join(_clean(label).split()).replace("*", "")

    def _section_root(self, key: str) -> Any | None:
        labels = REPEAT_CONFIGS.get(key, {}).get("section_labels", [])
        # The legacy extension searches section headings first; requiring an
        # exact known heading prevents project/work content crossing sections.
        # The container is the nearest ancestor whose class contains
        # ``resumeEditForm`` -- NOT a ``createFormSection-title`` heading layer
        # (which also contains the substring ``createFormSection``).
        for label in labels:
            heading = self.page.get_by_text(label, exact=True)
            if heading.count() > 0:
                return heading.first.locator("xpath=ancestor-or-self::*[contains(@class,'resumeEditForm')][1]")
        return None

    def _entry_roots(self, root: Any) -> Any:
        return root.locator(REPEAT_ITEM_SELECTOR)

    def _field(self, scope: Any, label: str) -> Any | None:
        expected = self._normal_label(form_label_for(label))
        fields = scope.locator(ATSX_CONTAINER)
        for index in range(fields.count()):
            field = fields.nth(index)
            actual = field.locator(ATSX_LABEL).first.inner_text(timeout=1_000) if field.locator(ATSX_LABEL).count() else ""
            if self._normal_label(actual) == expected:
                return field
        return None

    def _field_control(self, scope: Any, label: str) -> Any | None:
        field = self._field(scope, label)
        if field is None:
            return None
        control = field.locator("textarea,input:not([type=file]),[role=combobox],select").first
        return control if control.count() else None

    def _fill_period(self, scope: Any, value: str) -> bool:
        """Best-effort fill of an ATSX period (start/end) control.

        Canonical 开始时间/结束时间 are merged into one ``起止时间`` field.
        A native setter + input/change events is used on the model (hidden)
        inputs, which drives the rendered year/month labels.  An end value of
        ``至今`` additionally attempts the panel's exact-text 至今 option; if
        the ATS has none, the end stays empty and the audit reports it.
        """
        parts = [part.strip() for part in value.split("；") if part.strip()]
        if not parts:
            return False
        field = self._field(scope, "起止时间")
        if field is None:
            return False
        inputs = field.locator("input[class*='date-picker']")
        if inputs.count() < 1:
            return False
        hidden: list[Any] = []
        visible: list[Any] = []
        for index in range(inputs.count()):
            candidate = inputs.nth(index)
            try:
                if candidate.is_visible():
                    visible.append(candidate)
                else:
                    hidden.append(candidate)
            except Exception:
                hidden.append(candidate)
        for index, part in enumerate(parts[:2]):
            try:
                if index < len(hidden):
                    hidden[index].evaluate(
                        """(el, v) => {
                            const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                            setter.call(el, v);
                            el.dispatchEvent(new Event('input', {bubbles: true}));
                            el.dispatchEvent(new Event('change', {bubbles: true}));
                        }""", part)
                elif index < len(visible):
                    visible[index].click()
                    visible[index].fill(part)
            except Exception:
                pass
        self.page.wait_for_timeout(400)
        # For an end value of 至今, open the end picker and use an exact-text
        # option when the ATS exposes one.
        if len(parts) >= 2 and _clean(parts[1]) in ("至今", "现在", "目前"):
            try:
                end_label = field.locator("[data-cy$='periodInputEnd']")
                if end_label.count() > 0:
                    end_label.first.click()
                    self.page.wait_for_timeout(700)
                    option = self.page.get_by_text("至今", exact=True)
                    if option.count() > 0:
                        option.first.click()
                        self.page.wait_for_timeout(300)
                        return True
                    self.page.keyboard.press("Escape")
            except Exception:
                pass
        return True

    def _fill_value(self, scope: Any, label: str, value: str) -> bool:
        field = self._field(scope, label)
        if field is None:
            return False
        # Idempotency guard: never touch a field that already holds the
        # canonical value (normalized), protecting manual/user-set state.
        current = self._read_field_value(field)
        if current and normalize_value(current) == normalize_value(value):
            return True
        control = field.locator("textarea,input:not([type=file]),[role=combobox],select").first
        if control.count() < 1:
            return False
        try:
            cls = control.get_attribute("class") or ""
            if "date-picker" in cls:
                return self._fill_period(scope, value)
            # A native select is safe to use directly.  Custom ATSX selects
            # require a visible exact option; there is deliberately no fuzzy
            # mapping or text inference.
            tag = control.evaluate("element => element.tagName")
            if tag == "SELECT":
                control.select_option(label=value)
            elif control.get_attribute("role") == "combobox":
                control.click()
                self.page.wait_for_timeout(300)
                option = self.page.get_by_text(value, exact=True)
                if option.count() < 1:
                    return False
                option.first.click()
                self.page.wait_for_timeout(200)
            else:
                control.fill(value)
            return True
        except Exception:
            return False

    def _add_one(self, root: Any, key: str) -> bool:
        labels = REPEAT_CONFIGS.get(key, {}).get("action_labels", [])
        for label in labels:
            action = root.get_by_text(label, exact=True)
            if action.count() > 0:
                action.first.click()
                self.page.wait_for_timeout(150)
                return True
        # ResumeBridge permits a generic add action only after it has resolved
        # the exact parent section.  Keep the same narrow scope here; this is
        # never a global page-level "add" click.
        for label in ("添加", "新增", "继续添加"):
            action = root.get_by_text(label, exact=True)
            if action.count() > 0:
                action.first.click()
                self.page.wait_for_timeout(150)
                return True
        return False

    def _remove_unexpected(self, key: str) -> list[str]:
        """Delete parser-created records from sections that must stay empty.

        A record counts as unexpected only when it has a non-empty field value;
        empty templates are left untouched.  Uses the section's real remove
        control (``.formOperate-removeBtn``) observed on the live page.
        """
        removed: list[str] = []
        root = self._section_root(key)
        if not root or root.count() < 1:
            return removed
        items = self._entry_roots(root)
        for index in range(items.count()):
            item = items.nth(index)
            try:
                has_value = item.evaluate(
                    """el => {
                        const controls = el.querySelectorAll('input:not([type=file]),textarea');
                        for (const c of controls) { if (c.value && c.value.trim()) return true; }
                        return false;
                    }""")
            except Exception:
                has_value = False
            if not has_value:
                continue
            try:
                remove_control = item.locator(".formOperate-removeBtn")
                if remove_control.count() < 1:
                    continue
                remove_control.first.click()
                self.page.wait_for_timeout(300)
                removed.append(f"{key}[{index}]")
            except Exception:
                pass
        return removed

    def normalize(self) -> dict[str, Any]:
        """Fill only canonical values and report unresolved exact controls.

        Parser-created records in sections that must stay empty are deleted;
        any remaining unexpected content is surfaced by the semantic audit and
        blocks progression.
        """
        filled: list[str] = []
        unresolved: list[str] = []
        removed: list[str] = []
        for key in FORM_SECTION_KEYS:
            expected = self.canonical["sections"][key]["entries"]
            # Never create an empty internship/work/award/etc. section, and
            # remove anything the ATS parser may have created there.
            if not expected:
                removed.extend(self._remove_unexpected(key))
                continue
            root = self._section_root(key)
            if not root or root.count() < 1:
                unresolved.append(f"{key}:section_not_found")
                continue
            items = self._entry_roots(root)
            while items.count() < len(expected):
                if not self._add_one(root, key):
                    unresolved.append(f"{key}:add_control_not_found")
                    break
                items = self._entry_roots(root)
            for index, entry in enumerate(expected):
                if index >= items.count():
                    unresolved.append(f"{key}[{index}]:record_not_found")
                    continue
                # Several canonical labels may map to one real form label
                # (e.g. 项目内容 + 项目成果 -> 描述, 开始时间 + 结束时间 -> 起止时间).
                grouped: dict[str, list[str]] = {}
                for label, value in entry.items():
                    grouped.setdefault(form_label_for(label), []).append(str(value))
                for form_label, values in grouped.items():
                    merged = "；".join(value for value in values if _clean(value))
                    if self._fill_value(items.nth(index), form_label, merged):
                        filled.append(f"{key}[{index}].{form_label}")
                    else:
                        unresolved.append(f"{key}[{index}].{form_label}")
        for key in ("basic", "self"):
            values = self.canonical["sections"][key]["values"]
            for label, value in values.items():
                if self._fill_value(self.page, label, value):
                    filled.append(f"{key}.{label}")
                else:
                    unresolved.append(f"{key}.{label}")
        return {"step": "canonical_normalize", "status": "completed" if not unresolved else "partial", "filled": filled,
                "unresolved": unresolved, "removed_unexpected": removed,
                "source": "legacy_resume_bridge_profile", "ats_prefill": "untrusted"}

    def snapshot(self) -> dict[str, Any]:
        """Read exact section-labelled DOM values for the canonical audit.

        Values are stored under canonical labels (via the reverse alias map)
        so the audit can compare against canonical facts directly.  ``form_labels``
        records which real ATS labels exist so the audit can mark absent fields
        NOT_APPLICABLE instead of failing them.
        """
        result: dict[str, Any] = {key: {"entries": [], "form_labels": [], "required_form_labels": [], "section_present": False} for key in FORM_SECTION_KEYS}
        result.update({"basic": {"values": {}, "form_labels": []}, "self": {"values": {}, "form_labels": []}})
        for key in FORM_SECTION_KEYS:
            root = self._section_root(key)
            if not root or root.count() < 1:
                continue
            result[key]["section_present"] = True
            items = self._entry_roots(root)
            for index in range(items.count()):
                item = items.nth(index)
                values: dict[str, str] = {}
                fields = item.locator(ATSX_CONTAINER)
                for field_index in range(fields.count()):
                    field = fields.nth(field_index)
                    labels = field.locator(ATSX_LABEL)
                    if labels.count() < 1:
                        continue
                    dom_label = _clean(labels.first.inner_text(timeout=1_000)).replace("*", "")
                    if not dom_label:
                        continue
                    result[key]["form_labels"].append(dom_label)
                    if field.locator(".atsx-form-item-required").count() > 0:
                        result[key]["required_form_labels"].append(dom_label)
                    value = self._read_field_value(field)
                    if not value:
                        continue
                    canonical_label = REVERSE_LABEL_ALIASES.get(dom_label, dom_label)
                    if canonical_label == "开始时间" and "；" in value:
                        # Period control: split the two YYYY-MM tokens into
                        # the canonical start/end fields.
                        dates = [part for part in value.split("；") if part]
                        if len(dates) >= 2:
                            values["开始时间"] = dates[0]
                            values["结束时间"] = dates[1]
                        elif dates:
                            if dates[0] in ("至今", "现在", "目前"):
                                values["结束时间"] = dates[0]
                            else:
                                values["开始时间"] = dates[0]
                    else:
                        values[canonical_label] = value
                if values:
                    result[key]["entries"].append(values)
        # Basic and self fields must be read independently, not guessed from a
        # resume parser.  Restrict to the canonical field labels.
        for key in ("basic", "self"):
            for label in self.canonical["sections"][key]["values"]:
                field = self._field(self.page, label)
                if field is None:
                    continue
                dom_label = form_label_for(label)
                result[key]["form_labels"].append(dom_label)
                value = self._read_field_value(field)
                if value:
                    result[key]["values"][label] = value
        return result

    @staticmethod
    def _read_control_value(control: Any, field: Any, dom_label: str) -> str:
        """Read a control's value; comboboxes expose text, periods expose dates."""
        try:
            cls = control.get_attribute("class") or ""
            tag = control.evaluate("element => element.tagName")
            if tag == "DIV" or control.get_attribute("role") == "combobox":
                return _clean(control.inner_text(timeout=1_000))
            if "date-picker" in cls:
                # ATSX month-period picker: prefer the rendered year/month
                # label spans, fall back to the model input tokens.  Placeholder
                # tokens (YYYY-MM / 请选择…) are treated as empty values.
                rendered = field.evaluate("""el => {
                    const labels = el.querySelectorAll('.atsx-date-picker-period-month-label');
                    const out = [];
                    for (const lbl of labels) {
                        const years = lbl.querySelectorAll('[data-cy="year"]');
                        const months = lbl.querySelectorAll('[data-cy="month"]');
                        const y = years.length ? years[0].innerText.trim() : '';
                        const m = months.length ? months[0].innerText.trim() : '';
                        if (y && m) out.push(y + '-' + m);
                    }
                    return out;
                }""")
                tokens = [token for token in rendered if re.fullmatch(r"\d{4}-\d{2}|至今|现在|目前", token)]
                if tokens:
                    return "；".join(tokens)
                dates: list[str] = []
                inputs = field.locator("input[class*='date-picker']")
                for index in range(inputs.count()):
                    raw = _clean(inputs.nth(index).input_value(timeout=500))
                    found = re.findall(r"\d{4}-\d{2}", raw)
                    dates.extend(found)
                tokens = [token for token in dict.fromkeys(dates) if re.fullmatch(r"\d{4}-\d{2}", token)]
                return "；".join(tokens)
            return _clean(control.input_value(timeout=1_000))
        except Exception:
            return ""

    def _read_field_value(self, field: Any) -> str:
        """Read a field's value; handles display-only (no input) controls."""
        control = field.locator("textarea,input:not([type=file]),[role=combobox],select").first
        if control.count() > 0:
            return self._read_control_value(control, field, "")
        try:
            # Display-only fields (e.g. account phone) render text directly.
            children = field.locator(".atsx-form-item-children")
            if children.count() > 0:
                return _clean(children.first.inner_text(timeout=1_000))
        except Exception:
            pass
        return ""
