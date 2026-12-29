# -*- coding: utf-8 -*-
"""hw-pcb-review 回归测试。

断言：13 大类 85 项清单完整、每项有严重级别与查法、进度可跨会话续查、
report 能出整改清单、K/L/M 三类不被板型裁剪漏掉。所有进度写到 tmp_path，不污染用户目录。

运行：python -m pytest tests -q
"""
import json
import os
import re
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, 'scripts', 'pcb_check.py')

EXPECTED_CLASSES = 13
EXPECTED_ITEMS = 85
# A–J 管布局对不对（55 项）；K 布线质量 6 / L 制板文件 10 / M 拼板可装配 8；A 补 3 / I 补 3
EXPECTED_PER_CLASS = {
    'A': 11, 'B': 5, 'C': 5, 'D': 7, 'E': 6, 'F': 4,
    'G': 4, 'H': 3, 'I': 10, 'J': 6, 'K': 6, 'L': 10, 'M': 8,
}
# K/L/M 与板型无关（DRC 查不出），任何档都必查
ALWAYS_CHECKED = 'KLM'


def run(*args, cwd=None):
    r = subprocess.run([sys.executable, SCRIPT] + list(args), cwd=cwd or ROOT,
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=60)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def test_list_counts():
    rc, out = run('list')
    assert rc == 0
    items = re.findall(r'^\s+([A-Z]\d+)\（(必改|待确认|提示)\）', out, re.M)
    assert len(items) == EXPECTED_ITEMS, '实际 %d 项' % len(items)
    classes = re.findall(r'^-- 类 ([A-Z]) --', out, re.M)
    assert len(classes) == EXPECTED_CLASSES, '实际 %d 类' % len(classes)


def test_per_class_counts():
    """每类项数固定——防止加项时漏同步 SKILL.md 与裁剪档。"""
    rc, out = run('list')
    assert rc == 0
    got = {}
    for m in re.finditer(r'^\s+([A-Z])\d+\（', out, re.M):
        got[m.group(1)] = got.get(m.group(1), 0) + 1
    assert got == EXPECTED_PER_CLASS, '各类项数不符：%s' % got


def test_every_item_has_level_and_text():
    rc, out = run('list')
    for line in out.splitlines():
        m = re.match(r'^\s+([A-Z]\d+)\（(必改|待确认|提示)\）(.+)$', line)
        if m:
            assert len(m.group(3).strip()) >= 8, '条目 %s 描述过短' % m.group(1)


def test_item_ids_unique():
    rc, out = run('list')
    ids = re.findall(r'^\s+([A-Z]\d+)\（', out, re.M)
    assert len(ids) == len(set(ids)), '条目 id 重复'


def test_run_creates_progress_file(tmp_path):
    """--board 允许中文板名；进度文件应落在当前目录的 .pcb_check/ 下（不再写用户 home）"""
    rc, out = run('run', '--board', '测试板A', '--answers', 'y,n', cwd=str(tmp_path))
    assert rc == 0, out
    files = list((tmp_path / '.pcb_check').glob('*.json'))
    assert files, '没生成进度文件：%s' % os.listdir(tmp_path)
    data = json.loads(files[0].read_text(encoding='utf-8'))
    assert data.get('A1', {}).get('result') == 'pass'
    assert data.get('A2', {}).get('result') == 'fail'


def test_answers_mode_is_noninteractive(tmp_path):
    """--answers 必须能整批跑完不阻塞（AI/CI 场景）；答案用尽只保存不报错"""
    rc, out = run('run', '--board', 'b1', '--answers', 'y', cwd=str(tmp_path))
    assert rc == 0, out
    assert '答案已用尽' in out


def test_run_is_resumable(tmp_path):
    """同一板名再跑一次，应该续查而不是从头覆盖丢失已勾项"""
    run('run', '--board', 'boardX', '--answers', 'y,y', cwd=str(tmp_path))
    rc, out = run('run', '--board', 'boardX', '--answers', 'na', cwd=str(tmp_path))
    assert rc == 0, out
    assert '已查 2/' in out, out


def test_store_override(tmp_path):
    """--store 覆盖存档目录"""
    d = tmp_path / 'custom_store'
    rc, out = run('--store', str(d), 'run', '--board', 'b2', '--answers', 'y', cwd=str(tmp_path))
    assert rc == 0, out
    assert (d / 'b2.json').is_file()


def test_report_after_run(tmp_path):
    run('run', '--board', 'boardY', cwd=str(tmp_path))
    rc, out = run('report', '--board', 'boardY', cwd=str(tmp_path))
    assert rc == 0, out
    assert len(out.strip()) > 40


def test_report_missing_board_errors(tmp_path):
    rc, out = run('report', '--board', 'never_checked', cwd=str(tmp_path))
    assert rc != 0 or '未' in out


def _state(tmp_path, board):
    p = tmp_path / '.pcb_check' / (board + '.json')
    return json.loads(p.read_text(encoding='utf-8'))


def test_profile_trims_out_of_scope(tmp_path):
    """板型裁剪：档外类别自动判 na 且留备注，档内项照常逐项问"""
    rc, out = run('run', '--board', 'mcu1', '--profile', 'mcu-low', '--answers', 'y',
                  cwd=str(tmp_path))
    assert rc == 0, out
    assert '裁剪档: mcu-low' in out
    d = _state(tmp_path, 'mcu1')
    assert d['__profile__'] == 'mcu-low'
    assert d['D1']['result'] == 'na' and 'profile 裁剪' in d['D1']['note']
    assert d['J1']['result'] == 'na'
    assert d['A1']['result'] == 'pass'


def test_profile_rf_keeps_antenna_items(tmp_path):
    """rf 档必须把 J 类（射频与天线）留在必查范围内——这正是它存在的理由"""
    rc, out = run('run', '--board', 'rf1', '--profile', 'rf', '--answers', 'y',
                  cwd=str(tmp_path))
    assert rc == 0, out
    d = _state(tmp_path, 'rf1')
    assert d.get('J1', {}).get('result') != 'na', 'rf 档不该把 J 类裁掉'
    assert d.get('D1', {}).get('result') != 'na', 'rf 档带天线通常也走 50Ω 走线，D 类不该被裁'


def test_profile_all_has_no_trimming(tmp_path):
    rc, out = run('run', '--board', 'p3', '--answers', 'y', cwd=str(tmp_path))
    assert rc == 0, out
    assert '裁剪档' not in out
    d = _state(tmp_path, 'p3')
    assert '__profile__' not in d
    assert d['A1']['result'] == 'pass'


def test_trim_does_not_override_manual_verdicts(tmp_path):
    """先按 power 档判过的 C1=na，再用 all 档跑，不能被裁剪逻辑或重跑改写"""
    run('run', '--board', 'p4', '--profile', 'power', cwd=str(tmp_path))
    d1 = _state(tmp_path, 'p4')
    assert d1['C1']['result'] == 'na'
    run('run', '--board', 'p4', '--profile', 'all', cwd=str(tmp_path))
    d2 = _state(tmp_path, 'p4')
    assert d2['C1']['result'] == 'na', '手工/裁剪判定被后续运行覆盖了'


def test_profiles_lists_every_profile():
    rc, out = run('profiles')
    assert rc == 0, out
    for name in ('all', 'mcu-low', 'mcu-mixed', 'highspeed', 'rf', 'power'):
        assert name in out, '缺档 %s' % name


def test_bad_profile_rejected(tmp_path):
    rc, out = run('run', '--board', 'x', '--profile', 'nope', cwd=str(tmp_path))
    assert rc != 0, '非法档名应被 argparse 拒绝'


def test_klm_never_trimmed_by_profile(tmp_path):
    """K/L/M 三类与板型无关（DRC 查不出），任何裁剪档都不得把它们判成 na。

    这是本轮改造的核心断言：板型裁剪只该省掉 D/J 这类真不适用项，
    不能顺手把布线质量、制板文件、拼板可装配性一起省掉。
    """
    for prof in ('mcu-low', 'mcu-mixed', 'highspeed', 'power', 'rf'):
        board = 'klm_%s' % prof.replace('-', '_')
        rc, out = run('run', '--board', board, '--profile', prof, '--answers', 'y',
                      cwd=str(tmp_path))
        assert rc == 0, out
        d = _state(tmp_path, board)
        for cid in ('K1', 'L1', 'M1'):
            assert d.get(cid, {}).get('result') != 'na', \
                '%s 档把 %s 裁掉了（K/L/M 必须全档必查）' % (prof, cid)
            assert 'profile 裁剪' not in d.get(cid, {}).get('note', ''), \
                '%s 档给 %s 打了裁剪备注' % (prof, cid)


def test_klm_still_trims_dj_for_low_speed(tmp_path):
    """反向确认：裁剪逻辑没被改坏——mcu-low 仍应裁掉 D/J。"""
    rc, out = run('run', '--board', 'klm_neg', '--profile', 'mcu-low', '--answers', 'y',
                  cwd=str(tmp_path))
    assert rc == 0, out
    d = _state(tmp_path, 'klm_neg')
    assert d['D1']['result'] == 'na', 'mcu-low 应裁掉 D 类'
    assert d['J1']['result'] == 'na', 'mcu-low 应裁掉 J 类'


def test_klm_items_have_severity_and_story():
    """K/L/M 每项必须有级别与判据——这类是 DRC 盲区，判据空了就等于没查。"""
    rc, out = run('list')
    assert rc == 0
    for cid in ('K1', 'K4', 'K6', 'L1', 'L10', 'M1', 'M7'):
        m = re.search(r'^\s+%s\（(必改|待确认|提示)\）(.+)$' % cid, out, re.M)
        assert m, '%s 未出现在清单里' % cid
        assert len(m.group(2).strip()) >= 20, '%s 判据过短' % cid


def test_klm_must_fix_items_present():
    """K/L/M 的必改项必须存在——本轮新增的判据里，最致命的几条不能只写成提示。"""
    rc, out = run('list')
    must = {'K1': '必改', 'K2': '必改', 'K4': '必改', 'K6': '必改',
            'L1': '必改', 'L3': '必改', 'L4': '必改', 'L5': '必改',
            'L7': '必改', 'L8': '必改', 'L9': '必改', 'L10': '必改',
            'M1': '必改', 'M2': '必改', 'M6': '必改', 'M7': '必改', 'M8': '必改'}
    for cid, sev in must.items():
        m = re.search(r'^\s+%s\（(必改|待确认|提示)\）' % cid, out, re.M)
        assert m, '%s 缺失' % cid
        assert m.group(1) == sev, '%s 级别应为 %s，实际 %s' % (cid, sev, m.group(1))


def test_new_supplements_in_a_and_i():
    """A 类补 3 项（静态偏置电流/续航反算/阻抗四件套）、I 类补 3 项（钢网/面积比/过孔开窗）。"""
    rc, out = run('list')
    for cid in ('A9', 'A10', 'A11', 'I8', 'I9', 'I10'):
        assert re.search(r'^\s+%s\（' % cid, out, re.M), '%s 缺失' % cid
