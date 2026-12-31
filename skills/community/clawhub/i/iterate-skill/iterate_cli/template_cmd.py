"""Bundled template surfacing (``iterate template``).

The onboarding / refresh / decision-log templates have always lived inside the
package, consumed silently by the generator — a user who wanted to know *what
structure* ``iterate onboard`` produces, or to customise a copy of the
ITERATE.md skeleton for their own team, had to locate the file inside the
installed skill directory by hand. ``iterate template`` closes that gap: it
lists every bundled template, prints one verbatim, and can scaffold one into a
project (``apply``) so a ready-to-run CI workflow no longer has to be copied
out of the terminal by hand.

``list`` / ``show`` are read-only and side-effect free; ``apply`` writes
exactly one file (atomically, never clobbering a different existing file
without ``--force``) and supports ``--dry-run`` / ``--json``.

Templates are resolved from the **bundled package data** first
(``iterate_cli/data/``, shipped in the wheel via ``package-data``) and only
then from the repo-relative ``templates/`` directory. Preferring the repo copy
looked correct in a checkout but broke every ``pip install``: the wheel has no
``templates/`` dir, so all three templates were reported missing and ``show``
called a known template "unknown". Both locations ship byte-identical copies
(a regression test enforces that), so a source checkout and an installed
package behave the same.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from iterate_cli.tui import tui

#: Canonical template name -> (repo-relative path, one-line description).
#: The repo-relative ``templates/`` dir is what the package ships (and what the
#: generator falls back to when ``iterate_cli/data/`` is absent), so these are
#: the templates a user can actually reach after install.
TEMPLATE_REGISTRY: dict[str, tuple[str, str]] = {
    "ITERATE.template.md": (
        "templates/ITERATE.template.md",
        (
            "ITERATE.md skeleton: the project knowledge base structure that "
            "onboarding / refresh render (AI-maintained + user-owned sections)."
        ),
    ),
    "onboarding-playbook.md": (
        "templates/onboarding-playbook.md",
        (
            "AI onboarding reference: per-language dimension and "
            "validation-command suggestions the AI adapts, never copies "
            "mechanically."
        ),
    ),
    "iterate-decisions.template.md": (
        "templates/iterate-decisions.template.md",
        (
            "Decision-log structure: the per-round ``.iterate_decisions.md`` "
            "format the AI appends during ``/iterate`` sessions."
        ),
    ),
    "ci-workflow.yml": (
        "templates/ci-workflow.yml",
        (
            "GitHub Actions workflow template: a ready-to-paste "
            "``.github/workflows/iterate.yml`` that runs ``iterate report`` "
            "with inline annotations (--annotate) and the run summary "
            "(--github-summary), and uploads the JSON report as an artifact."
        ),
    ),
}

#: Default destination for ``iterate template apply <name>`` relative to the
#: project root. Only the CI workflow has an ecosystem-standard location
#: (``.github/workflows/iterate.yml``); reference templates land under
#: ``.iterate/templates/`` so they never collide with a real ``ITERATE.md`` or
#: decision log. ``--out PATH`` overrides any of these.
DEFAULT_TARGETS: dict[str, str] = {
    "ci-workflow.yml": ".github/workflows/iterate.yml",
    "ITERATE.template.md": ".iterate/templates/ITERATE.template.md",
    "onboarding-playbook.md": ".iterate/templates/onboarding-playbook.md",
    "iterate-decisions.template.md": ".iterate/templates/iterate-decisions.template.md",
}

#: Friendly aliases so ``iterate template show iterate`` is not forced to spell
#: the full filename.
_ALIASES: dict[str, str] = {
    "iterate": "ITERATE.template.md",
    "iteratemd": "ITERATE.template.md",
    "playbook": "onboarding-playbook.md",
    "onboarding-playbook": "onboarding-playbook.md",
    "decisions": "iterate-decisions.template.md",
    "decision-log": "iterate-decisions.template.md",
    "decisionlog": "iterate-decisions.template.md",
    "ci-workflow": "ci-workflow.yml",
    "ci": "ci-workflow.yml",
    "github-actions": "ci-workflow.yml",
}

#: Template search roots, in priority order:
#:
#: 1. ``iterate_cli/data/`` — the copy shipped in the wheel (``package-data``).
#: 2. ``templates/`` — the repo checkout, also what the generator falls back
#:    to when running from source.
#:
#: The bundled copy must come first: a ``pip install`` has no ``templates/``
#: directory at all, so a repo-first lookup reported every template as missing
#: even though the package data was present.
_PACKAGE_DATA_ROOT = Path(__file__).resolve().parent / "data"
_REPO_TEMPLATES_ROOT = Path(__file__).resolve().parent.parent / "templates"
_TEMPLATE_DIRS: tuple[Path, ...] = (_PACKAGE_DATA_ROOT, _REPO_TEMPLATES_ROOT)


def _template_path(name: str) -> Path | None:
    """Return the first existing path for ``name`` across the search roots."""
    for directory in _TEMPLATE_DIRS:
        candidate = directory / name
        if candidate.is_file():
            return candidate
    return None


def list_templates() -> list[dict[str, Any]]:
    """Return metadata for every bundled template.

    Returns:
        A list of ``{name, description, path, exists}`` dicts, ordered by the
        registry. ``exists`` is False when the file is missing from disk so a
        caller (and ``iterate template``) can still name it instead of silently
        dropping it — a missing bundled template is a packaging problem worth
        surfacing, not hiding.
    """
    items: list[dict[str, Any]] = []
    for name, (rel, description) in TEMPLATE_REGISTRY.items():
        # Report the copy actually in use. When neither root has it, report
        # the bundled-data path a reinstall would populate (not a repo path
        # that an installed package will never have).
        path = _template_path(Path(rel).name) or (
            _PACKAGE_DATA_ROOT / Path(rel).name
        )
        items.append(
            {
                "name": name,
                "description": description,
                "path": str(path),
                "exists": path.is_file(),
                "default_target": DEFAULT_TARGETS[name],
            }
        )
    return items


def resolve_template(name: str) -> str | None:
    """Resolve a template name or alias to its canonical registry name.

    Args:
        name: A canonical filename or a friendly alias (``iterate``,
            ``playbook``, ``decisions``).

    Returns:
        The canonical template name, or None when unknown.
    """
    if name in TEMPLATE_REGISTRY:
        return name
    return _ALIASES.get(name)


def read_template(name: str) -> tuple[str, str, str] | None:
    """Read a template's content.

    Args:
        name: A canonical filename or friendly alias.

    Returns:
        ``(canonical_name, content, path)`` on success, or None when the name
        is unknown or the file is missing/unreadable.
    """
    canonical = resolve_template(name)
    if canonical is None:
        return None
    rel, _ = TEMPLATE_REGISTRY[canonical]
    path = _template_path(Path(rel).name)
    if path is None:
        return None
    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        return None
    return canonical, content, str(path)


def _emit_apply_error(
    *,
    message: str,
    hint: str,
    json_output: bool,
    canonical: str | None = None,
    path: str | None = None,
    code: int = 1,
) -> int:
    """Report an ``apply`` failure on both output surfaces and return ``code``.

    Under ``--json`` stdout carries exactly one JSON document; the human TUI
    messages go to stderr/stdout as usual so a terminal user still sees them.
    """
    payload: dict[str, Any] = {"ok": False, "action": "apply", "error": message}
    if canonical is not None:
        payload["template"] = canonical
    if path is not None:
        payload["path"] = path
    payload["hint"] = hint
    if json_output:
        import json

        print(json.dumps(payload, ensure_ascii=False))
    else:
        tui.error(message)
        tui.hint(hint, indent=2)
    return code


def _apply_template(
    name: str,
    *,
    project_root: Path,
    out: str | None,
    force: bool,
    dry_run: bool,
    json_output: bool,
) -> int:
    """Scaffold a bundled template into a project (one file, atomically)."""
    import json

    from iterate_cli.generator import atomic_write

    canonical = resolve_template(name)
    if canonical is None:
        message = f"unknown template: {name}"
        hint = "run `iterate template list`"
        if json_output:
            print(
                json.dumps(
                    {"ok": False, "action": "apply", "error": message, "hint": hint},
                    ensure_ascii=False,
                )
            )
        else:
            tui.error(message)
            tui.hint("Run `iterate template list` for the available names.", indent=2)
        return 2

    result = read_template(canonical)
    if result is None:
        message = (
            f"template {canonical} is missing from this installation "
            "(the bundled package data is incomplete)"
        )
        hint = (
            "Reinstall the skill (`npx iterate-skill-installer` or "
            "`pip install --force-reinstall iterate-skill`), or run "
            "`iterate update`."
        )
        if json_output:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "action": "apply",
                        "template": canonical,
                        "error": message,
                        "hint": hint,
                    },
                    ensure_ascii=False,
                )
            )
        else:
            tui.error(message)
            tui.hint(hint, indent=2)
        return 1
    canonical, content, _source = result

    if out is not None:
        cleaned = out.strip()
        if not cleaned or cleaned == "-":
            return _emit_apply_error(
                message="`--out` requires a file path (use `iterate template show` to print to stdout)",
                hint=(
                    f"omit --out to use the default target ({DEFAULT_TARGETS[canonical]}); "
                    "use `iterate template show <name>` to print to stdout"
                ),
                json_output=json_output,
                canonical=canonical,
                code=2,
            )
        destination = Path(cleaned).expanduser()
        if not destination.is_absolute():
            destination = project_root / destination
    else:
        destination = project_root / DEFAULT_TARGETS[canonical]
    destination = destination.resolve()

    data = content.encode("utf-8")
    exists = destination.exists()
    if exists and destination.is_dir():
        return _emit_apply_error(
            message=f"cannot apply {canonical}: {destination} is a directory",
            hint="pass `--out PATH` naming a file",
            json_output=json_output,
            canonical=canonical,
            path=str(destination),
        )

    same_content = False
    if exists:
        try:
            same_content = destination.read_bytes() == data
        except OSError as exc:
            return _emit_apply_error(
                message=f"cannot read existing file {destination}: {exc}",
                hint="fix its permissions or pass `--out PATH` to write elsewhere",
                json_output=json_output,
                canonical=canonical,
                path=str(destination),
            )

    if same_content:
        status = "unchanged"
        code = 0
    elif exists and not force:
        return _emit_apply_error(
            message=f"{destination} already exists with different content; refusing to overwrite",
            hint="pass `--force` to replace it or `--out PATH` to write somewhere else",
            json_output=json_output,
            canonical=canonical,
            path=str(destination),
        )
    elif dry_run:
        status = "would_overwrite" if exists else "would_write"
        code = 0
    else:
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(destination, content)
        except OSError as exc:
            return _emit_apply_error(
                message=f"cannot write {destination}: {exc}",
                hint="check directory permissions or pass a writable `--out PATH`",
                json_output=json_output,
                canonical=canonical,
                path=str(destination),
            )
        status = "overwritten" if exists else "written"
        code = 0

    if json_output:
        print(
            json.dumps(
                {
                    "ok": True,
                    "action": "apply",
                    "template": canonical,
                    "path": str(destination),
                    "status": status,
                    "bytes": len(data),
                    "dry_run": bool(dry_run),
                },
                ensure_ascii=False,
            )
        )
        return code

    if status == "unchanged":
        tui.info(f"{canonical} is already up to date at {destination}")
    elif status == "would_write":
        tui.info(f"Dry run: would write {canonical} -> {destination}")
    elif status == "would_overwrite":
        tui.info(f"Dry run: would overwrite {destination} with {canonical}")
    elif status == "overwritten":
        tui.success(f"Applied {canonical} -> {destination} (overwrote existing file)")
    else:
        tui.success(f"Applied {canonical} -> {destination}")
    return code


def run_template(
    action: str | None,
    name: str | None,
    json_output: bool = False,
    *,
    project_root: Path | None = None,
    out: str | None = None,
    force: bool = False,
    dry_run: bool = False,
) -> int:
    """Handle the ``iterate template`` subcommand.

    Args:
        action: ``list`` (default when omitted), ``show`` or ``apply``.
        name: Template name/alias (required for ``show`` and ``apply``).
        json_output: When True, emit structured JSON instead of TUI lines.
        project_root: Project root used as the base for ``apply`` targets.
        out: With ``apply``: destination path (relative to ``project_root``
            unless absolute). Defaults to :data:`DEFAULT_TARGETS`.
        force: With ``apply``: replace an existing file whose content differs.
        dry_run: With ``apply``: report what would happen without writing.

    Returns:
        Exit code: 0 on success, 2 on usage error (unknown template name),
        1 when a known template file is missing/unreadable or an existing file
        would be overwritten without ``--force``.
    """
    if action in (None, "list"):
        if name is not None:
            message = (
                f"unexpected argument {name!r}: 'list' takes no template name. "
                "Use `iterate template show <name>` to print one template."
            )
            if json_output:
                import json

                print(json.dumps({"error": message}, ensure_ascii=False))
            else:
                tui.error(message)
            return 2
        items = list_templates()
        if json_output:
            import json

            print(
                json.dumps(
                    {"templates": items},
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                )
            )
            return 0
        tui.intro("Iterate Skill — Templates")
        for item in items:
            tui.key_value(
                item["name"],
                "missing" if not item["exists"] else "",
                indent=2,
            )
            tui.hint(item["description"], indent=4)
            tui.hint(f"apply target: {item['default_target']}", indent=4)
            tui.empty_line()
        tui.hint(
            "Show one with `iterate template show <name>`; scaffold one into the "
            "project with `iterate template apply <name>`."
        )
        return 0

    if action == "show":
        if not name:
            if json_output:
                import json

                print(
                    json.dumps(
                        {"error": "template show requires a name"},
                        ensure_ascii=False,
                    )
                )
            else:
                tui.error("`iterate template show` requires a template name.")
                tui.hint("List them with `iterate template list`.", indent=2)
            return 2
        canonical = resolve_template(name)
        if canonical is None:
            if json_output:
                import json

                print(
                    json.dumps(
                        {
                            "error": f"unknown template: {name}",
                            "hint": "run `iterate template list`",
                        },
                        ensure_ascii=False,
                    )
                )
            else:
                tui.error(f"Unknown template: {name}")
                tui.hint("Run `iterate template list` for the available names.", indent=2)
            return 2
        result = read_template(canonical)
        if result is None:
            # A KNOWN template whose file is missing is a broken/incomplete
            # installation (exit 1), not a usage error (exit 2). Reporting it
            # as "unknown" sent the user looking for a typo while the real fix
            # was a reinstall.
            message = (
                f"template {canonical} is missing from this installation "
                "(the bundled package data is incomplete)"
            )
            hint = (
                "Reinstall the skill (`npx iterate-skill-installer` or "
                "`pip install --force-reinstall iterate-skill`), or run "
                "`iterate update`."
            )
            if json_output:
                import json

                print(
                    json.dumps(
                        {"error": message, "hint": hint, "template": canonical},
                        ensure_ascii=False,
                    )
                )
            else:
                tui.error(message)
                tui.hint(hint, indent=2)
            return 1
        canonical, content, path = result
        if json_output:
            import json

            print(
                json.dumps(
                    {
                        "name": canonical,
                        "path": path,
                        "content": content,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0
        print(content, end="" if content.endswith("\n") else "\n")
        return 0

    if action == "apply":
        if not name:
            message = "`iterate template apply` requires a template name"
            hint = "run `iterate template list` for the available names"
            if json_output:
                import json

                print(
                    json.dumps(
                        {"ok": False, "action": "apply", "error": message, "hint": hint},
                        ensure_ascii=False,
                    )
                )
            else:
                tui.error(message)
                tui.hint("List them with `iterate template list`.", indent=2)
            return 2
        root = project_root if project_root is not None else Path.cwd()
        if not root.is_dir():
            return _emit_apply_error(
                message=f"project directory not found: {root}",
                hint="pass an existing directory with `-p/--project`",
                json_output=json_output,
                code=1,
            )
        return _apply_template(
            name,
            project_root=root,
            out=out,
            force=force,
            dry_run=dry_run,
            json_output=json_output,
        )

    # Unknown action.
    if json_output:
        import json

        print(
            json.dumps(
                {
                    "error": f"unknown template action: {action}",
                    "hint": "use 'list', 'show' or 'apply'",
                },
                ensure_ascii=False,
            )
        )
    else:
        tui.error(f"Unknown template action: {action}")
        tui.hint("Use `list`, `show` or `apply`.", indent=2)
    return 2
