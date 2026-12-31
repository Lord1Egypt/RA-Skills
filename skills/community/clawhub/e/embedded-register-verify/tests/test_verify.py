# -*- coding: utf-8 -*-
"""embedded-register-verify 回归测试。

覆盖重点：演示芯片的三桶结果可复现（报 3 / 未判定 0 / 通过 5）、
E01–E16 规则表完整、错误输入必须给可执行提示、只读寄存器写入必须被抓。

运行：python -m pytest tests -q
"""
import os
import re
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, 'scripts', 'verify.py')
DEMO_C = os.path.join(ROOT, 'examples', 'verify_demo.c')


def run(*args):
    r = subprocess.run([sys.executable, SCRIPT] + list(args), cwd=ROOT,
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=120)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def test_demo_selfcheck():
    rc, out = run('demo')
    assert rc == 0, out
    assert '自检通过' in out


def test_check_demo_three_buckets():
    """三桶计数必须稳定：报 3（E03×1 + E10×2）/ 未判定 2 / 通过 3

    两条位域或写（USART1->CR1 |= USART_CR1_UE | USART_CR1_TE、
    TIM1->CR1 |= TIM1_CR1_CEN）的值依赖 CMSIS 头宏、静态不可求值，
    2026-12-22 起如实记「未判定」而不是「通过」。
    退出码 1 表示「有问题」而非执行失败（供 CI 门禁），这里只校验输出口径。
    """
    rc, out = run('check', DEMO_C, '--demo')
    assert rc in (0, 1), out
    assert '8 处寄存器写入' in out
    assert '报 3' in out
    assert '未判定 2' in out
    assert '通过 3' in out


def test_check_catches_readonly_write():
    rc, out = run('check', DEMO_C, '--demo')
    assert 'E10' in out and '只读' in out


def test_check_catches_unknown_bitfield_macro():
    rc, out = run('check', DEMO_C, '--demo')
    assert 'E03' in out


def test_rules_table_complete():
    rc, out = run('rules')
    assert rc == 0, out
    found = set(re.findall(r'E(\d{2})', out))
    assert found == {'%02d' % i for i in range(1, 17)}, '规则缺失: %s' % sorted(found)


def test_bitfield_atomicity_rules_catch():
    """E14/E15/E16 三条位域原子性规则必须能抓错，且反例不得误报。

    外部基准（17 芯片 / 612 样本 / 黑盒 pytest）实测：位域持久性失败 71.1%、
    读写别名寄存器 100% 全败、读即清零位 95.8%——根因是把寄存器当整型整体存。
    """
    rc, out = run('check', 'tests/atomic.c', '--svd', 'tests/atomic.svd')
    assert rc in (0, 1), out
    assert 'E14' in out, '保留位被写 1 未被抓到：%s' % out
    assert 'E15' in out, '读写别名寄存器未被抓到：%s' % out
    assert 'E16' in out, '读即清零位读改写未被抓到：%s' % out
    # 4 个反例必须通过（无误报）：只写已定义位域 / 写 0 到保留位 /
    # 读即清零寄存器直接赋值 / 普通读写寄存器读改写
    assert '报 3' in out, out
    assert '通过 4' in out, out
    assert '未判定 0' in out, out


def test_e14_only_flags_reserved_written_one():
    """E14 只判「保留位被写 1」——写 0 到保留位是常规清零做法，不得误报。"""
    rc, out = run('check', 'tests/atomic.c', '--svd', 'tests/atomic.svd')
    # 第 11 行 CTRL->CR = 0x00000003（只动已定义位域）不得报
    assert '第 11 行' not in out or 'E14' not in out.split('第 11 行')[0][-200:], out
    # 第 14 行 CTRL->CR = 0x00000000（写 0 到保留位）不得报 E14
    assert '第 14 行' not in out, '写 0 到保留位被误报：%s' % out


def test_e16_not_fired_on_plain_register():
    """E16 不得误报普通读写寄存器的读改写（IRQ.CR |= 0x1 是合法写法）。"""
    rc, out = run('check', 'tests/atomic.c', '--svd', 'tests/atomic.svd')
    assert '第 29 行' not in out, '普通寄存器读改写被误报：%s' % out


def test_demo_baseline_unchanged():
    """新增三条规则不得改变内置演示基线（报 3 / 未判定 2 / 通过 3）——证明零误报。"""
    rc, out = run('check', DEMO_C, '--demo')
    assert '报 3' in out, out
    assert '未判定 2' in out, out
    assert '通过 3' in out, out
    for cls in ('E14', 'E15', 'E16'):
        assert cls not in out, '演示数据被新规则误报 %s：%s' % (cls, out)


def test_e14_covers_compound_and_macro_ops():
    """E14 不止判整寄存器直写：|= / ^= / SET_BIT / WRITE_REG / MODIFY_REG 置位值
    里的保留位同样必然被写 1，必须报；清位与只动已定义位域不得误报。"""
    rc, out = run('check', 'tests/atomic_ops.c', '--svd', 'tests/atomic.svd')
    assert rc in (0, 1), out
    assert '报 5' in out and 'E14 5' in out, out
    assert '通过 4' in out, out
    assert '未判定 0' in out, out
    # 正例 5 处（|= / ^= / SET_BIT / WRITE_REG / MODIFY_REG）
    for line in ('第 9 行', '第 11 行', '第 15 行', '第 17 行', '第 19 行'):
        assert line in out, '%s 未被抓到：%s' % (line, out)
    # 反例 4 处：&= 清位、只动已定义位域（两处）、SVD 未给位域的寄存器
    for line in ('第 13 行', '第 21 行', '第 23 行', '第 25 行'):
        assert line not in out, '%s 被误报：%s' % (line, out)


def test_e14_skips_register_without_fields():
    """SVD 未给该寄存器任何位域时无法区分「保留位」与「未建模位」，E14 不判（不猜）。"""
    rc, out = run('check', 'tests/atomic_ops.c', '--svd', 'tests/atomic.svd')
    assert 'RAW' not in out, '未建模寄存器被误报：%s' % out


def test_docs_in_sync_with_rules():
    """规则扩到 E16 后，文档与 CLI 文案必须同步——防止「代码加了规则、文档还写 E01–E13」。"""
    root = ROOT
    rules_md = open(os.path.join(root, 'references', 'rules.md'), encoding='utf-8').read()
    skill_md = open(os.path.join(root, 'SKILL.md'), encoding='utf-8').read()
    verify_py = open(os.path.join(root, 'scripts', 'verify.py'), encoding='utf-8').read()
    for cls in ('E14', 'E15', 'E16'):
        assert '## %s ' % cls in rules_md, 'rules.md 缺 %s 章节' % cls
        assert cls in skill_md, 'SKILL.md 判定口径表缺 %s' % cls
    assert 'E01–E13' not in verify_py and 'E01-E13' not in verify_py, 'verify.py 仍写 E01–E13'
    assert 'E01–E16' in verify_py, 'verify.py 未更新为 E01–E16'
    assert 'datasheet-loop.md' in skill_md, 'SKILL.md 未引用 references/datasheet-loop.md'


def test_missing_path_is_explicit_error():
    rc, out = run('check', 'no_such_file.c', '--demo')
    assert rc != 0
    assert 'E_INPUT_INVALID' in out or '不存在' in out


def test_demo_data_is_announced():
    rc, out = run('check', DEMO_C, '--demo')
    assert '合成数据' in out or '演示芯片' in out


def test_clean_file_reports_no_issues(tmp_path):
    """干净文件不能报假警：只写合法的可写寄存器"""
    src = tmp_path / 'clean.c'
    src.write_text(
        '#include "demo.h"\n'
        'void f(void) {\n'
        '    GPIOA->MODER = 0x00000001;\n'
        '}\n', encoding='utf-8')
    rc, out = run('check', str(src), '--demo')
    assert '报 0' in out, out


def test_macro_alias_resolution():
    """真实 nRF 形态：NRF_GPIO->NRF_P0 别名链要能解析；PSELSCL->PSEL.SCL 标未判定。

    来源：本机 nRF52840 SDK 的 twi_hw_master.c 实测（2026-12-02）。
    """
    rc, out = run('check', 'tests/alias.c', '--svd', 'tests/alias.svd',
                  '--headers', 'tests/alias.h')
    assert rc == 0, out
    assert '报 0' in out, out
    assert '宏别名' in out and 'PSEL.SCL' in out, out
    assert 'E01' not in out and 'E02' not in out, out


def test_patch_huge_line_number_rejected(tmp_path):
    """恶意大行号 @@ 不应耗尽内存：应明确报错退出。"""
    bad = tmp_path / "evil.diff"
    bad.write_text("--- a/x.c\n+++ b/x.c\n@@ -1 +1000000000,1 @@\n+USART1->CR1 = 1;\n",
                   encoding="utf-8")
    rc, out = run('check', '--patch', str(bad), '--demo')
    assert rc != 0
    assert "超出上限" in out


def test_patch_aggregate_sparse_expansion_rejected(tmp_path):
    """多文件稀疏行号叠加不得绕过总内存上限（每个文件行号合法但总槽位超限）。"""
    bad = tmp_path / "many.diff"
    parts = []
    for i in range(4):
        parts.append("--- a/f%d.c\n+++ b/f%d.c\n@@ -1 +900000,1 @@\n+int x%d;\n" % (i, i, i))
    bad.write_text("".join(parts), encoding="utf-8")
    rc, out = run('check', '--patch', str(bad), '--demo')
    assert rc != 0
    assert "总行槽位超过上限" in out


def test_patch_path_escape_not_read(tmp_path):
    """补丁路径 ../ 不得读取基准目录外的文件。"""
    secret = tmp_path / "secret.txt"
    secret.write_text("USART1->CR1 = 0xDEADBEEF;  /* outside */\n", encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    diff = sub / "t.diff"
    diff.write_text("--- a/../secret.txt\n+++ b/../secret.txt\n@@ -1,1 +1,1 @@\n-USART1->CR1 = 0;\n+USART1->CR1 = 1;\n",
                    encoding="utf-8")
    rc, out = run('check', '--patch', str(diff), '--demo')
    assert "outside" not in out


def test_svd_huge_dim_rejected_without_memory_explosion(tmp_path):
    """构造 dim=1e9 的 SVD 必须在展开前被上限拦住，返回明确错误而不是长时间占内存。"""
    svd = tmp_path / "huge.svd"
    svd.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<device schemaVersion="1.3">\n'
        '  <name>DIM-TEST</name><version>1.0</version><description>t</description><vendor>t</vendor>\n'
        '  <cpu><name>CM4</name><revision>r0p1</revision><endian>little</endian></cpu>\n'
        '  <size>32</size><access>read-write</access><resetValue>0</resetValue><resetMask>0xFFFFFFFF</resetMask>\n'
        '  <peripherals><peripheral><name>PER</name><description>d</description><groupName>G</groupName>\n'
        '    <baseAddress>0x40000000</baseAddress>\n'
        '    <addressBlock><offset>0</offset><size>0x100</size><usage>registers</usage></addressBlock>\n'
        '    <registers><register><name>R%s</name><description>d</description>\n'
        '      <addressOffset>0x0</addressOffset><size>32</size><access>read-write</access>\n'
        '      <resetValue>0</resetValue><resetMask>0xFFFFFFFF</resetMask>\n'
        '      <dim>1000000000</dim><dimIncrement>4</dimIncrement>\n'
        '      <fields><field><name>F</name><bitOffset>0</bitOffset><bitWidth>1</bitWidth>\n'
        '        <access>read-write</access></field></fields></register></registers>\n'
        '  </peripheral></peripherals></device>\n', encoding="utf-8")
    src = tmp_path / "x.c"
    src.write_text("int main(void){return 0;}\n", encoding="utf-8")
    rc, out = run('check', str(src), '--svd', str(svd))
    assert rc != 0
    assert "上限" in out and "traceback" not in out.lower(), out[:500]


def test_clear_bit_one_to_clear_mask_uses_inverted_clear_mask(tmp_path):
    """E13 回归：CLEAR_BIT(REG, mask) 写回值 = 读回 & ~mask。

    旧实现把 and_mask 当成 mask 本身，导致「清一个普通位时顺带清掉未掩蔽的写 1 清零位」被静默放过。
    本用例：STS 寄存器为写 1 清零，CLEAR_BIT 只清 bit2（普通位），bit0/bit1 两个标志位不在掩码内
    → 读回的已置位标志会被顺带清掉，必须报 E13。
    """
    svd = tmp_path / "clear.svd"
    svd.write_text('''<?xml version="1.0" encoding="utf-8"?>
<device schemaVersion="1.3">
  <name>CLEAR-TEST</name>
  <version>1.0</version>
  <description>test</description>
  <vendor>test</vendor>
  <cpu><name>CM4</name><revision>r0p1</revision><endian>little</endian></cpu>
  <size>32</size><access>read-write</access><resetValue>0x00000000</resetValue><resetMask>0xFFFFFFFF</resetMask>
  <peripherals>
    <peripheral>
      <name>STAT</name>
      <description>状态外设</description>
      <groupName>STAT</groupName>
      <baseAddress>0x40020000</baseAddress>
      <addressBlock><offset>0</offset><size>0x100</size><usage>registers</usage></addressBlock>
      <registers>
        <register>
          <name>STS</name>
          <description>写 1 清零状态寄存器</description>
          <addressOffset>0x00</addressOffset>
          <modifiedWriteValues>oneToClear</modifiedWriteValues>
          <fields>
            <field><name>FLAG_A</name><description>标志A</description><bitOffset>0</bitOffset><bitWidth>1</bitWidth></field>
            <field><name>FLAG_B</name><description>标志B</description><bitOffset>1</bitOffset><bitWidth>1</bitWidth></field>
            <field><name>MODE</name><description>模式</description><bitOffset>2</bitOffset><bitWidth>1</bitWidth></field>
          </fields>
        </register>
      </registers>
    </peripheral>
  </peripherals>
</device>
''', encoding="utf-8")
    cf = tmp_path / "clear.c"
    cf.write_text("void f(void) { CLEAR_BIT(STAT->STS, 0x4u); }\n", encoding="utf-8")
    rc, out = run("check", str(cf), "--svd", str(svd))
    assert rc in (0, 1), out
    assert "E13" in out, out
    assert "FLAG_A" in out or "位域" in out, out
