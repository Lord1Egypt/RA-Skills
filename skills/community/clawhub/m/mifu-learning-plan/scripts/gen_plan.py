# -*- coding: utf-8 -*-
"""米赋学习方案生成器：content.json -> HTML（含全部 CSS 与品牌骨架，{{LOGO1/2/3}} 占位符）
用法: python gen_plan.py content.json -o 输出.html
content.json 字段:
  student, subject, grade, school, date, period(默认"每课时60分钟"),
  lead(学情诊断引入句), diag[[k,v]], directions[[k,v]], impl[[k,v]],
  overview[[模块,课题,核心知识点]], details[[课题,核心知识,课堂安排]],
  title_suffix(默认"学习方案"，如需"15课时学习方案"可自定义)
"""
import json, sys, io, os

CSS = '''
  @page { size: A4; margin: 15mm 15mm; }
  * { box-sizing: border-box; }
  body { font-family: "Microsoft YaHei", "PingFang SC", sans-serif; color: #2b2f36; font-size: 10.5pt; line-height: 1.7; margin: 0; background: #fff; }
  .brand-bar { display: flex; align-items: center; justify-content: space-between; padding: 0 2px 9px; margin-bottom: 12px; border-bottom: 2px solid #60238a; }
  .brand-bar img.logo { height: 48px; display: block; }
  .brand-right { text-align: right; }
  .brand-right .slogan { font-size: 10.5pt; font-weight: 600; color: #60238a; letter-spacing: 2px; }
  .brand-right .slogan-en { font-size: 8.5pt; color: #9a8fa8; letter-spacing: 1px; margin-top: 2px; }
  .banner { background: linear-gradient(120deg, #60238a 0%, #7c3aed 62%, #4f46e5 100%); color: #fff; border-radius: 12px; padding: 20px 30px 17px; margin-bottom: 14px; position: relative; overflow: hidden; }
  .banner .wm { position: absolute; right: 14px; top: 50%; transform: translateY(-50%); height: 96px; opacity: .16; }
  .banner .report-tag { display: inline-block; font-size: 8.5pt; letter-spacing: 2px; color: #f3e8ff; border: 1px solid rgba(243,232,255,.6); border-radius: 3px; padding: 1px 10px; margin-bottom: 8px; }
  .banner h1 { margin: 0 0 6px; font-size: 19pt; letter-spacing: 1.5px; position: relative; }
  .banner .sub { font-size: 10pt; opacity: .88; position: relative; }
  table { width: 100%; border-collapse: collapse; margin: 10px 0 14px; font-size: 9.5pt; }
  th { background: #f5f1fa; color: #60238a; font-weight: 600; text-align: left; padding: 6px 9px; border: 1px solid #e2d5ee; }
  td { padding: 6px 9px; border: 1px solid #e4dcec; vertical-align: top; }
  tr:nth-child(even) td { background: #faf7fd; }
  h2 { font-size: 12.5pt; color: #60238a; margin: 22px 0 10px; display: flex; align-items: center; gap: 9px; }
  h2 .num { flex: none; width: 23px; height: 23px; line-height: 23px; text-align: center; background: linear-gradient(135deg, #7c3aed, #4f46e5); color: #fff; border-radius: 6px; font-size: 10.5pt; }
  h2::after { content: ""; flex: 1; height: 2px; background: linear-gradient(90deg, #e2d5ee, transparent); }
  h4 { font-size: 11pt; color: #60238a; margin: 12px 0 4px; }
  p.body { text-indent: 2em; margin: 6px 0; }
  table.klass td:first-child { width: 14%; background: #f5f1fa; color: #60238a; font-weight: 600; }
  tr:nth-child(even) table.klass td { background: inherit; }
  .doc-toc { border: 1px solid #e2d5ee; border-radius: 10px; padding: 14px 26px 14px 20px; margin: 6px 0 10px; background: #fdfbff; }
  .doc-toc .toc-title { font-size: 13pt; font-weight: 700; color: #60238a; letter-spacing: 6px; margin-bottom: 8px; }
  .doc-toc ul { margin: 0; padding-left: 0; list-style: none; }
  .doc-toc li { margin: 5px 0; font-size: 10.5pt; }
  .doc-toc a { color: #2b2f36; text-decoration: none; }
  .brand-footer { margin-top: 22px; background: linear-gradient(120deg, #4a1d6e, #60238a 70%, #6d28a8); color: #fff; border-radius: 10px; padding: 13px 22px; display: flex; align-items: center; justify-content: space-between; }
  .brand-footer .lf { display: flex; align-items: center; gap: 12px; }
  .brand-footer img.logo-w { height: 42px; display: block; }
  .brand-footer .bn { font-size: 10.5pt; font-weight: 700; letter-spacing: 1.5px; }
  .brand-footer .sl { font-size: 9pt; opacity: .85; letter-spacing: 1px; margin-top: 2px; }
  .brand-footer .rt { font-size: 8.5pt; opacity: .82; text-align: right; line-height: 1.6; }
'''

def build(c):
    student = c['student']; subject = c['subject']
    suffix = c.get('title_suffix', '学习方案')
    period = c.get('period', '每课时60分钟')
    date = c.get('date', ''); grade = c.get('grade', '高一'); school = c.get('school', '')
    basis = c.get('basis', '期中考试试卷')
    _cn = ['一', '二', '三', '四', '五']
    toc = ''.join(f'<li><a href="#sec{i}">{_cn[i-1]}、{t}</a></li>' for i, t in
                  enumerate(['学情诊断','加强方向','教学实施方式','学习方案总览','分模块详细计划'], 1))
    diag = ''.join(f'<tr><td>{k}</td><td>{v}</td></tr>' for k, v in c['diag'])
    dirs = ''.join(f'<tr><td>{k}</td><td>{v}</td></tr>' for k, v in c['directions'])
    impl = ''.join(f'<tr><td>{k}</td><td>{v}</td></tr>' for k, v in c['impl'])
    ov = ''.join(f'<tr><td>{m}</td><td>{t}</td><td>{k}</td></tr>' for m, t, k in c['overview'])
    det = ''.join(f'<h4>{h}</h4><table class="klass"><tr><td>核心知识</td><td>{core}</td></tr>'
                  f'<tr><td>课堂安排</td><td>{cls}</td></tr></table>' for h, core, cls in c['details'])
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>{student} · {subject}{suffix} · 米赋启学</title>
<style>{CSS}</style>
</head>
<body>

<div class="brand-bar">
  <img class="logo" src="{{{{LOGO1}}}}">
  <div class="brand-right">
    <div class="slogan">为不教而教，为自学而学</div>
    <div class="slogan-en">MI FU AI LEARNING</div>
  </div>
</div>

<div class="banner">
  <div class="report-tag">学习方案</div>
  <h1>{student}·{subject}{suffix}</h1>
  <div class="sub">{grade} · {subject} · {period}</div>
  <img class="wm" src="{{{{LOGO2}}}}">
</div>

<table>
<tr><td style="width:14%; background:#f5f1fa; color:#60238a; font-weight:600;">学生姓名</td><td style="width:36%">{student}</td><td style="width:14%; background:#f5f1fa; color:#60238a; font-weight:600;">科目</td><td style="width:36%">{subject}</td></tr>
<tr><td style="background:#f5f1fa; color:#60238a; font-weight:600;">年级</td><td>{grade}</td><td style="background:#f5f1fa; color:#60238a; font-weight:600;">学校</td><td>{school}</td></tr>
<tr><td style="background:#f5f1fa; color:#60238a; font-weight:600;">依据材料</td><td>{basis}</td><td style="background:#f5f1fa; color:#60238a; font-weight:600;">方案日期</td><td>{date}</td></tr>
</table>

<nav class="doc-toc"><div class="toc-title">目 录</div><ul>
{toc}
</ul></nav>

<h2 id="sec1"><span class="num">1</span>学情诊断</h2>
<p class="body">{c['lead']}</p>
<table>
<tr><th style="width:18%">维度</th><th style="width:82%">具体表现</th></tr>
{diag}
</table>

<h2 id="sec2"><span class="num">2</span>加强方向</h2>
<table>
<tr><th style="width:30%">加强方向</th><th style="width:70%">做法</th></tr>
{dirs}
</table>

<h2 id="sec3"><span class="num">3</span>教学实施方式</h2>
<table>
<tr><th style="width:18%">项目</th><th style="width:82%">安排</th></tr>
{impl}
</table>

<h2 id="sec4"><span class="num">4</span>学习方案总览</h2>
<table>
<tr><th style="width:26%">模块</th><th style="width:34%">课题</th><th style="width:40%">核心知识点</th></tr>
{ov}
</table>

<h2 id="sec5"><span class="num">5</span>分模块详细计划</h2>
{det}
<div class="brand-footer">
<div class="lf">
<img class="logo-w" src="{{{{LOGO3}}}}">
<div>
<div class="bn">米赋AI</div>
<div class="sl">赋能未来的自主学习型青少年</div>
</div>
</div>
<div class="rt">让每一节课都充满成就感<br>为不教而教，为自学而学</div>
</div>

</body>
</html>'''

def main():
    ap = sys.argv[1:]
    src = ap[0]; out = ap[ap.index('-o')+1] if '-o' in ap else os.path.splitext(src)[0] + '.html'
    c = json.load(io.open(src, encoding='utf-8'))
    io.open(out, 'w', encoding='utf-8').write(build(c))
    print('[gen_plan] ok ->', out)

if __name__ == '__main__':
    main()
