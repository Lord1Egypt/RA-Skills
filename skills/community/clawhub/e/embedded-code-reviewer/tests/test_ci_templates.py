# -*- coding: utf-8 -*-
"""CI 模板回归：文件存在、YAML 可解析、包含基线与 SARIF 用法。"""
import io
import os

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _read(name):
    p = os.path.join(ROOT, "templates", name)
    assert os.path.isfile(p), p
    return io.open(p, encoding="utf-8").read()


def test_ci_templates_parse_and_use_gate():
    for name in ("github-actions.yml", "gitlab-ci.yml"):
        text = _read(name)
        assert "ci_scan.py" in text, name
        assert "--baseline" in text, name
        assert "--sarif" in text, name
        data = yaml.safe_load(text)
        assert isinstance(data, (dict, list)), name


def test_ci_template_readme_documents_baseline_flow():
    text = _read("README.md")
    assert "--update-baseline" in text
    assert "--match file" in text
    assert "退出码" in text or "exit" in text.lower()
