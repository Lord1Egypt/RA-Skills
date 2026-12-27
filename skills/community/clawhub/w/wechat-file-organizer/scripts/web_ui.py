# -*- coding: utf-8 -*-
"""Web 管理器前端模板（HTML/CSS/JS），与后端逻辑解耦。"""

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title data-i18n="web.title">文档管理</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#fff;color:#111;font:14px/1.6 "Microsoft YaHei","Segoe UI",sans-serif;display:flex;min-height:100vh}
.symbol{width:33%;max-width:430px;flex:none;background:#e60012;color:#fff;padding:36px 34px;display:flex;flex-direction:column;position:sticky;top:0;height:100vh}
.sym-top{font:700 12px "Microsoft YaHei",sans-serif;letter-spacing:.3em}
.giant{font:900 clamp(100px,14vw,180px)/.82 Arial,"Microsoft YaHei",sans-serif;letter-spacing:-.05em;margin:auto 0 0}
.giant-lbl{font:700 20px "Microsoft YaHei",sans-serif;border-top:4px solid #fff;padding-top:16px;margin-top:18px}
.giant-lbl small{display:block;font:12px "Microsoft YaHei",sans-serif;opacity:.85;margin-top:6px;font-weight:400;word-break:break-all}
.quad{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-top:30px}
.qbox{aspect-ratio:1;background:#fff;color:#e60012;display:flex;flex-direction:column;align-items:center;justify-content:center;font:700 12px "Microsoft YaHei",sans-serif;cursor:pointer;border:0;white-space:nowrap;padding:2px}
.qbox:nth-child(2){background:#111;color:#fff}
.qbox:nth-child(3){background:#1a5fd6;color:#fff}
.qbox:nth-child(4){background:#fff;color:#111}
.qbox b{font:900 24px Arial,sans-serif;line-height:1}
.qbox:hover{outline:3px solid #111;outline-offset:2px}
.qbox.active{outline:3px solid #111;outline-offset:2px}
.sym-foot{margin-top:auto;font-size:11px;opacity:.9;letter-spacing:.08em}
/* 左侧红色区块折叠（大屏） */
.sym-toggle{position:absolute;top:14px;right:14px;width:26px;height:26px;border:1px solid rgba(255,255,255,.7);background:rgba(255,255,255,.12);color:#fff;border-radius:5px;cursor:pointer;font:700 15px/1 Arial,sans-serif;display:flex;align-items:center;justify-content:center;z-index:2}
.sym-expand{display:none;background:#e60012;color:#fff;border:0;cursor:pointer;writing-mode:vertical-rl;text-orientation:mixed;font:700 13px "Microsoft YaHei",sans-serif;letter-spacing:.25em;padding:16px 0;width:100%;height:100%;align-items:center;justify-content:flex-start}
body.aside-collapsed .symbol{width:46px;max-width:48px;padding:0;align-items:center;justify-content:flex-start}
body.aside-collapsed .symbol>*:not(.sym-expand){display:none}
body.aside-collapsed .sym-expand{display:flex}
body.aside-collapsed main{padding-left:26px}
main{flex:1;min-width:0;padding:30px 36px 60px}
.top{display:flex;align-items:flex-start;justify-content:space-between;gap:20px}
h1{font:900 26px "Microsoft YaHei",sans-serif;margin:0}
.sub{color:#767676;font-size:12px;margin-top:4px;word-break:break-all}
.swatches{display:flex;gap:4px;flex:none}.swatches i{display:block;width:16px;height:16px;border:1px solid #ddd}
.toplinks{display:flex;align-items:center;gap:14px;flex:none}
.langbox{display:flex;align-items:center;gap:6px;flex:none;font-size:12px;color:#767676;white-space:nowrap}
.langbox select{min-width:auto;max-width:none;width:auto;padding:4px 6px;font-size:12px;cursor:pointer}
.tabs{display:flex;gap:24px;border-bottom:2px solid #111;margin:20px 0 14px}
.tab{padding:9px 0;color:#999;cursor:pointer;border-bottom:3px solid transparent;margin-bottom:-2px;font-weight:700}
.tab.on{color:#111;border-bottom-color:#e60012}
.badge{font:11px Arial;background:#eee;color:#111;padding:1px 7px;margin-left:4px}
.pane{display:none}.pane.on{display:block}
.tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:12px}
.mr-wrap{position:relative;display:inline-block}
.mr-trigger{min-width:118px;max-width:none;text-align:left;display:inline-flex;align-items:center;gap:8px;white-space:nowrap;padding:6px 9px;font-size:11px;line-height:1.2}
.mr-caret{margin-left:auto;color:#999;font-size:10px}
.mr-pop{display:none;position:absolute;z-index:50;top:calc(100% + 4px);left:0;width:342px;background:#fff;border:1px solid #ddd;box-shadow:0 8px 24px rgba(0,0,0,.16);padding:12px;font-size:11px}
.mr-pop.open{display:block}
.mr-quick{display:flex;flex-wrap:wrap;gap:5px;margin-bottom:10px}
.mr-quick button{padding:5px 8px;font-size:11px}
.mr-quick button.on{background:#e60012;color:#fff;border-color:#e60012}
.mr-sep{border-top:1px solid #eee;margin:4px 0 10px;padding-top:9px;color:#999}
.mr-row{display:flex;align-items:center;gap:6px;margin:6px 0}
.mr-row>span{width:20px;flex:none;color:#666}
.mr-row select{min-width:0;max-width:none;flex:1;padding:5px 6px;font-size:11px}
.mr-foot{display:flex;justify-content:flex-end;gap:6px;margin-top:10px}
.mr-foot button{padding:5px 12px;font-size:11px}
.mr-err{color:#c00;min-height:14px;margin-top:6px}
input,select,button{font:inherit;padding:8px 11px;border:1px solid #ddd;background:#fff;color:#111;border-radius:0}
input{min-width:200px;max-width:320px}
#qa{min-width:280px;max-width:460px;flex:0 1 360px}
button{cursor:pointer;font-weight:700;font-size:11px}
button:not(.qbox):hover:not(:disabled){background:#f5f5f5}
button.primary{background:#e60012;color:#fff;border-color:#e60012}
button.primary:hover:not(:disabled){background:#c50010}
button:disabled{opacity:.4;cursor:not-allowed}
.count{margin-left:auto;color:#767676;font-size:12px}
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;padding:9px;border-bottom:2px solid #111;font-size:11px;letter-spacing:.05em;position:sticky;top:0;background:#fff;white-space:nowrap}
th.sortable{cursor:pointer;user-select:none}th.sorted{background:#fff5f5}
.arrow{font-size:10px}
td{padding:7px 9px;border-bottom:1px solid #eaeaea;vertical-align:middle}
tr:hover td{background:#fff8f8}
.cbox{width:30px}.name{max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}
.num{font-variant-numeric:tabular-nums;white-space:nowrap}.mut{color:#767676;white-space:nowrap}
.tag{font-size:11px;padding:2px 9px;font-weight:700;display:inline-block;white-space:nowrap;min-width:48px;text-align:center}
.tag.t-documents{background:#e60012;color:#fff}.tag.t-audio{background:#1a5fd6;color:#fff}.tag.t-archives{background:#111;color:#fff}.tag.t-images{background:#1a5fd6;color:#fff}.tag.t-videos{background:#e60012;color:#fff}.tag.t-others{background:#999;color:#fff}
.act{white-space:nowrap}.act button{padding:2px 4px;font-size:10px;margin-right:2px;background:none;border-color:#ddd}
#pa th:nth-child(2){width:240px}#pa td.name{max-width:240px}
#pa th:nth-child(6),#pa td:nth-child(6){min-width:200px}
.tools button{padding:7px 9px;font-size:11px}
th:nth-child(3),td:nth-child(3){min-width:62px}th:nth-child(4),td:nth-child(4){min-width:74px}th:nth-child(5),td:nth-child(5){min-width:92px}
.pager{display:flex;gap:8px;align-items:center;justify-content:center;padding:14px;font-size:12px;color:#767676;flex-wrap:wrap}
.pager button{padding:3px 9px;font-size:11px}
.pager select{font-size:12px;padding:3px 6px;min-width:auto;max-width:none;width:auto;flex:none}
.pinfo{min-width:150px;text-align:center}
.msg{background:#fff5f5;border-left:4px solid #e60012;padding:10px 14px;margin-bottom:14px;font-size:13px;display:none}
.nosrc{background:#fffbe6;border-left:4px solid #e6a700;padding:12px 14px;margin-bottom:14px;font-size:13px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.nosrc button{cursor:pointer;border:1px solid #e6a700;background:#fff;color:#8a5d00;padding:5px 12px;border-radius:6px;font-size:11px}
.lv{display:inline-block;padding:1px 7px;border-radius:10px;font-size:11px;white-space:nowrap}
.lv-safe{background:#e7f5ec;color:#1a7a3a}
.lv-risk{background:#fdeaea;color:#b3261e}
.lv-normal{background:#eef0f2;color:#555}
.star-cell{font-size:17px;line-height:1;user-select:none}
.star-cell:hover{transform:scale(1.15)}
#fstar.on{background:#e6a700;color:#fff;border-color:#e6a700}
.tags-cell,.sender-cell{max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tags-edit,.export-row{align-items:center}
.stats-cards .card .v{font-size:18px}
.sech.mt2{margin-top:22px}
.chk{display:inline-flex;align-items:center;gap:5px;white-space:nowrap;font-size:12px;color:#555;font-weight:700}
.chk input{min-width:auto;max-width:none;width:auto}
.snippet{max-width:360px;color:#444;font-size:12px;word-break:break-all}
.snippet mark{background:#ffe08a;padding:0 2px}
#tc .tag{font-size:10px;min-width:38px}
.empty{text-align:center;color:#999;padding:40px 0;border:1px dashed #ddd}
#toast{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#111;color:#fff;padding:10px 20px;font-size:13px;opacity:0;transition:opacity .2s;pointer-events:none;z-index:99}
#toast.show{opacity:1}
.sub.pathbtn{cursor:pointer;text-decoration:underline dotted;text-underline-offset:3px;display:inline-block}
.sub.pathbtn:hover{color:#e60012}
.mask{position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:80;display:none;align-items:center;justify-content:center;padding:16px}
.mask.on{display:flex}
.dlg{background:#fff;border:2px solid #111;max-width:520px;width:100%;padding:22px 24px;box-shadow:8px 8px 0 #e60012}
.dlg h2{font:900 18px "Microsoft YaHei",sans-serif;margin:0 0 4px}
.dlg .hint{font-size:12px;color:#767676;margin-bottom:16px}
.dlg label{display:block;font-size:12px;font-weight:700;margin-bottom:6px}
.dlg input{width:100%;max-width:none;min-width:0;display:block;padding:10px;font-size:14px}
.dlg .pv{background:#fafafa;border:1px solid #eee;padding:10px 12px;font-size:12px;color:#444;margin:12px 0;min-height:20px}
.dlg .row{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap;margin-top:14px}
.dlg button{min-width:88px}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}
.tw table{min-width:640px}
.cfg{background:#fafafa;border:1px solid #eee;padding:10px 12px;margin-bottom:12px}
.cfg-row{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:8px}
.cfg-row:last-child{margin-bottom:0}
.cfg label{font-size:11px;color:#555;white-space:nowrap;font-weight:700}
.cfg select,.cfg input.mini{min-width:auto;max-width:none;width:auto;padding:5px 7px;font-size:12px}
input.mini.invalid{border-color:#e60012;background:#fff5f5}
.srclist{display:flex;gap:4px;flex-wrap:wrap;flex:1;min-width:120px}
.srcchip{background:#fff;border:1px solid #ddd;padding:3px 6px 3px 9px;font-size:11px;display:inline-flex;align-items:center;gap:5px;max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.srcchip b{cursor:pointer;color:#e60012;font-size:13px}
.scanbar{display:flex;gap:8px;align-items:center;border-top:1px solid #eee;padding-top:8px;flex-wrap:wrap}
.scanbar button{padding:6px 12px;font-size:11px}
.prog{flex:1;min-width:120px;height:8px;background:#eee;overflow:hidden}
.prog-in{height:100%;width:0;background:#e60012;transition:width .2s}
.prog-txt{font-size:11px;color:#767676;white-space:nowrap}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:12px 0}
.card{background:#fafafa;border:1px solid #eee;padding:12px 14px}
.card .k{font-size:11px;color:#767676}.card .v{font:900 24px Arial,sans-serif;margin-top:4px}
.card .s{font-size:11px;color:#999;margin-top:2px}
.sech{font-size:13px;margin:20px 0 8px;border-left:4px solid #e60012;padding-left:8px}
.dupgrp{border:1px solid #eee;padding:8px 10px;margin-bottom:8px;font-size:12px;background:#fafafa}
.dupgrp label{display:flex;gap:8px;align-items:center;padding:3px 0}
.reports{max-height:180px;overflow:auto;font-size:12px;background:#fafafa;border:1px solid #eee;padding:8px 10px}
.reports div{padding:3px 0;border-bottom:1px solid #eee;color:#555}
.trashitem{border:1px solid #ddd;padding:10px 12px;margin-bottom:8px;font-size:12px;background:#fff}
.trashitem .tt{font-weight:700;font-size:13px}
.trashitem .tm{color:#999;font-size:11px}
.trashitem label{display:block;padding:2px 0;word-break:break-all}
.detaildlg{max-width:680px}
.det-head{display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #111;margin-bottom:12px}
.det-head h2{font-size:16px;margin:0;word-break:break-all}
.det-head button{border:0;background:none;font-size:14px;padding:2px 8px}
#det-body .kv{display:grid;grid-template-columns:70px 1fr;gap:8px;font-size:12px;margin-bottom:8px}
#det-body .kv b{color:#767676;font-weight:400}
#det-body .pvbox{background:#f5f5f5;border:1px solid #ddd;min-height:120px;max-height:420px;display:flex;align-items:center;justify-content:center;overflow:auto;margin-top:10px}
#det-body .pvbox img{max-width:100%;max-height:400px}
#det-body .pvbox video{max-width:100%;max-height:400px}
#det-body .pvbox embed{width:100%;height:400px}
#det-body .hint{color:#999;font-size:12px;text-align:center;padding:20px}
@media(max-width:1100px){.symbol{width:32%;max-width:340px;padding:26px 22px}.giant{font-size:clamp(84px,13vw,140px)}main{padding:24px 22px}#qa{min-width:240px;flex:1 1 280px}}
@media(max-width:900px){
  body{display:block}
  .sym-toggle,.sym-expand{display:none!important}
  body.aside-collapsed .symbol{width:100%;max-width:none;padding:16px 18px}
  body.aside-collapsed .symbol>*:not(.sym-toggle):not(.sym-expand){display:revert}
  .symbol{width:100%;max-width:none;position:static;height:auto;padding:16px 18px;display:block}
  .sym-top{font-size:11px}
  .giant{display:inline-block;vertical-align:middle;font-size:60px;line-height:1;margin:2px 0 0}
  .giant-lbl{display:inline-block;vertical-align:middle;border-top:0;border-left:3px solid #fff;padding:0 0 0 12px;margin:0 0 0 12px;font-size:15px}
  .giant-lbl small{font-size:11px;margin-top:2px}
  .quad{grid-template-columns:repeat(4,1fr);gap:8px;margin-top:14px;max-width:460px}
  .qbox{aspect-ratio:auto;padding:8px 2px}
  .qbox b{font-size:20px}
  .sym-foot{margin-top:12px;font-size:10px}
  main{padding:20px 16px 48px}
  .top{flex-wrap:wrap}
  h1{font-size:22px}
  .swatches{display:none}
  .tabs{gap:20px;margin:16px 0 12px}
  #qa{width:100%;min-width:0;max-width:none;flex:1 1 100%}
  .count{margin-left:0;width:100%}
}
@media(max-width:420px){
  .giant{font-size:48px}
  .giant-lbl{font-size:13px}
  .quad{max-width:none;gap:6px}
  main{padding:16px 10px 40px}
  .tabs{gap:14px}
  .tab{font-size:13px}
}
.rule-cats{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 10px}
.rule-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.rule-grid input{width:100%}
</style></head><body>
<aside class="symbol" id="sym">
  <button class="sym-toggle" id="symcollapse" title="折叠统计区" data-i18n-title="v2.collapse_panel">‹</button>
  <button class="sym-expand" data-i18n-title="v2.expand_panel" title="展开统计区">展开</button>
  <div class="sym-top" data-i18n="web.sym_top">微信文件 / 已归档</div>
  <div class="giant" id="n1">—</div>
  <div class="giant-lbl"><span data-i18n="web.archived_unit">份文件已归档</span><small id="n2">—</small></div>
  <div class="quad">
    <button class="qbox active" data-cat=""><b data-i18n="web.all_char">全</b><span data-i18n="web.all_short">全部</span></button>
    <button class="qbox" data-cat="documents"><b id="qc-doc">0</b><span data-i18n="cat.documents">文档</span></button>
    <button class="qbox" data-cat="audio"><b id="qc-audio">0</b><span data-i18n="cat.audio">音频</span></button>
    <button class="qbox" data-cat="archives"><b id="qc-arch">0</b><span data-i18n="cat.archives">压缩包</span></button>
  </div>
  <div class="sym-foot"><span data-i18n="web.pending_short">待归类</span> <span id="n3">0</span> <span data-i18n="web.pending_unit">份</span> · 127.0.0.1</div>
</aside>
<main>
  <div class="top"><div><h1 data-i18n="web.title">文档管理</h1><div class="sub pathbtn" id="pathbtn" title="点击更改归类目录">__DEST__ · 点击更改</div></div><div class="toplinks"><div class="swatches"><i style="background:#e60012"></i><i style="background:#111"></i><i style="background:#fff"></i><i style="background:#1a5fd6"></i></div><div class="langbox"><select id="langsel"><option value="zh">简体中文</option><option value="en">English</option></select></div></div></div>
  <div class="tabs">
    <div class="tab on" data-t="a" data-i18n="web.tab_a">已整理文件</div>
    <div class="tab" data-t="b"><span data-i18n="web.tab_b">待归类新文件</span> <span class="badge" id="nbadge">0</span></div>
    <div class="tab" data-t="c" data-i18n="v2.tab_clean">空间分析</div>
    <div class="tab" data-t="d" data-i18n="v2.tab_trash">回收站</div>
    <div class="tab" data-t="e" data-i18n="v2.tab_content">内容检索</div>
    <div class="tab" data-t="f" data-i18n="v2.tab_backup">备份</div>
    <div class="tab" data-t="g" data-i18n="v2.tab_rules">归档规则</div>
    <div class="tab" data-t="h" data-i18n="v2.tab_vault">加密保险箱</div>
  </div>
<div class="pane on" id="pa">
<div class="tools">
<input id="qa" data-i18n-ph="web.search_ph" placeholder="搜索文件名 / 路径（按 / 聚焦）">
<select id="fa"><option value="" data-i18n="web.cat_all">全部分类</option><option value="documents" data-i18n="cat.documents">文档</option><option value="images" data-i18n="cat.images">图片</option><option value="archives" data-i18n="cat.archives">压缩包</option><option value="videos" data-i18n="cat.videos">视频</option><option value="audio" data-i18n="cat.audio">音频</option><option value="others" data-i18n="cat.others">其他</option></select>
<select id="fsender" data-i18n-title="v2.sender_filter" title="按发送人 / 群名筛选"><option value="" data-i18n="v2.all_senders">全部发送人</option></select>
<select id="ftag" data-i18n-title="v2.tag_filter" title="按标签筛选"><option value="" data-i18n="v2.all_tags">全部标签</option></select>
<button id="fstar" data-i18n="v2.only_star" title="">★ 星标</button>
<input type="number" id="fsmin" class="mini" min="0" data-i18n-ph="v2.size_min_ph" data-i18n-title="v2.size_min" placeholder="≥ MB" title="文件大小下限（MB）" style="width:96px;min-width:88px">
<input type="number" id="fsmax" class="mini" min="0" data-i18n-ph="v2.size_max_ph" data-i18n-title="v2.size_max" placeholder="≤ MB" title="文件大小上限（MB）" style="width:96px;min-width:88px">
<div class="mr-wrap"><button type="button" id="fmonth" class="mini mr-trigger" data-i18n-title="v2.month_range" title="月份范围"><span id="fmonth-label" data-i18n="v2.month_all">全部月份</span><span class="mr-caret">▾</span></button><div class="mr-pop" id="mr-pop-a"></div></div>
<button id="fclear" data-i18n="v2.clear_filter">清除筛选</button>
<button id="aall" data-i18n="web.select_all">全选</button>
<button id="anone" data-i18n="web.select_none">全不选</button>
<button id="aopen" disabled data-i18n="web.open_sel">打开选中</button>
<button id="abak" disabled data-i18n="v2.backup_sel">备份选中</button>
<button id="ashare" disabled data-i18n="v2.share_sel">打包分享</button>
<button id="aundo" disabled data-i18n="v2.undo_sel">撤销归档</button>
<button id="adel" disabled data-i18n="web.del_sel">删除选中</button>
<span class="count" id="ca"></span>
</div>
<div class="tw"><table><thead><tr><th style="width:30px"><input type="checkbox" id="ahdr" data-i18n-title="web.select_all_filtered" title="全选当前筛选结果"></th><th style="width:30px" title="星标"></th><th data-s="a" data-k="name" class="sortable"><span data-i18n="col.name">文件名</span><span class="arrow"></span></th><th data-s="a" data-k="cat" class="sortable"><span data-i18n="col.cat">分类</span><span class="arrow"></span></th><th data-s="a" data-k="sender" class="sortable"><span data-i18n="v2.sender">发送人</span><span class="arrow"></span></th><th data-i18n="v2.tags">标签</th><th data-s="a" data-k="size" class="sortable"><span data-i18n="col.size">大小</span><span class="arrow"></span></th><th data-s="a" data-k="mtime" class="sortable"><span data-i18n="web.col_mtime">修改时间</span><span class="arrow"></span></th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="ta"></tbody></table></div>
<div class="pager" id="pga"></div>
</div>
<div class="pane" id="pb">
<div class="msg" id="scanmsg"></div>
<div class="nosrc" id="nosrc" style="display:none">
  <div id="nosrc-hint" data-i18n="v2.no_source_hint">未探测到微信目录，请手动添加源目录后扫描</div>
  <button id="nosrc-go" data-i18n="v2.goto_add_source">去添加目录</button>
</div>
<div class="cfg">
  <div class="cfg-row">
    <label data-i18n="v2.account">账号</label>
    <select id="sel-account"><option value="" data-i18n="v2.all_accounts">全部账号</option></select>
    <label data-i18n="v2.type">类型</label>
    <select id="sel-cat"><option value="" data-i18n="v2.all_types">全部类型</option><option value="documents" data-i18n="cat.documents">文档</option><option value="images" data-i18n="cat.images">图片</option><option value="videos" data-i18n="cat.videos">视频</option><option value="audio" data-i18n="cat.audio">音频</option><option value="archives" data-i18n="cat.archives">压缩包</option><option value="others" data-i18n="cat.others">其他</option></select>
    <label data-i18n="v2.month_range">月份范围</label><div class="mr-wrap"><button type="button" id="sel-month" class="mini mr-trigger" data-i18n-title="v2.month_range" title="月份范围"><span id="sel-month-label" data-i18n="v2.month_all">全部月份</span><span class="mr-caret">▾</span></button><div class="mr-pop" id="mr-pop-b"></div></div>
    <label data-i18n="v2.size_min">文件大小下限（MB）</label><input type="number" id="sel-smin" class="mini" min="0" placeholder="0">
    <label data-i18n="v2.size_max">文件大小上限（MB）</label><input type="number" id="sel-smax" class="mini" min="0" placeholder="∞">
  </div>
  <div class="cfg-row">
    <label data-i18n="v2.source_dirs">源目录</label>
    <span id="srclist" class="srclist"></span>
    <input id="newsrc" class="mini" placeholder="D:\WeChat Files" style="min-width:170px">
    <button id="srcadd" data-i18n="v2.add_source">添加目录</button>
  </div>
  <div class="scanbar">
    <button class="primary" id="scan" data-i18n="v2.scan_start">开始扫描</button>
    <button id="scanpause" disabled data-i18n="v2.scan_pause">暂停</button>
    <button id="scancancel" disabled data-i18n="v2.scan_cancel">取消</button>
    <div class="prog"><div class="prog-in" id="prog-in"></div></div>
    <span class="prog-txt" id="prog-txt"></span>
  </div>
</div>
<div class="tools">
<button id="all" data-i18n="web.select_all">全选</button>
<button id="none" data-i18n="web.select_none">全不选</button>
<button class="primary" id="apply" disabled data-i18n="web.apply">归类选中</button>
<span class="count" id="cb"></span>
</div>
<div class="tw"><table><thead><tr><th style="width:30px"><input type="checkbox" id="hdr" data-i18n-title="web.select_all" title="全选"></th><th style="width:30px" title="星标"></th><th data-s="b" data-k="name" class="sortable"><span data-i18n="col.name">文件名</span><span class="arrow"></span></th><th data-s="b" data-k="account" class="sortable"><span data-i18n="web.col_account">账号</span><span class="arrow"></span></th><th data-s="b" data-k="month" class="sortable"><span data-i18n="web.col_month">月份</span><span class="arrow"></span></th><th data-s="b" data-k="size" class="sortable"><span data-i18n="col.size">大小</span><span class="arrow"></span></th><th data-s="b" data-k="cat" class="sortable"><span data-i18n="col.cat">分类</span><span class="arrow"></span></th><th data-s="b" data-k="sender" class="sortable"><span data-i18n="v2.sender">发送人</span><span class="arrow"></span></th><th data-i18n="v2.tags">标签</th><th data-i18n="v2.local_status">本地状态</th></tr></thead><tbody id="tb"></tbody></table></div>
<div class="pager" id="pgb"></div>
<div class="empty" id="eb" data-i18n="web.empty_b">点击「扫描微信源目录」查找尚未归类的新文件</div>
</div>

<div class="pane" id="pc">
  <div class="tools"><button id="dashload" data-i18n="v2.dash_types">刷新统计</button><span class="count" id="dashstat"></span></div>

  <h3 class="sech" data-i18n="v2.src_scope">微信源目录（只读）</h3>
  <div class="hint" id="srchint"></div>
  <div id="srccards" class="cards"></div>
  <h3 class="sech" data-i18n="v2.src_big">源文件大文件 Top 40</h3>
  <div class="tw"><table><thead><tr><th data-i18n="col.name">文件名</th><th data-i18n="v2.account">账号</th><th data-i18n="col.cat">分类</th><th data-i18n="col.size">大小</th><th data-i18n="v2.clean_level">清理分级</th></tr></thead><tbody id="srcbig"></tbody></table></div>
  <h3 class="sech" data-i18n="v2.src_safe">源目录缓存 / 临时文件</h3>
  <div class="tw"><table><thead><tr><th data-i18n="col.name">文件名</th><th data-i18n="col.size">大小</th><th data-i18n="v2.path">路径</th></tr></thead><tbody id="srcsafe"></tbody></table></div>
  <div class="hint" data-i18n="v2.src_readonly">源目录仅做占用展示，不在 App 内删除微信源文件。</div>

  <h3 class="sech" data-i18n="v2.dash_scope">归档目录（可清理）</h3>
  <div id="dashcards" class="cards"></div>
  <h3 class="sech" data-i18n="v2.dash_big">大文件 Top 40</h3>
  <div class="tw"><table><thead><tr><th style="width:30px"></th><th data-i18n="col.name">文件名</th><th data-i18n="col.cat">分类</th><th data-i18n="v2.clean_level">清理分级</th><th data-i18n="col.size">大小</th><th data-i18n="web.col_mtime">修改时间</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="dashbig"></tbody></table></div>
  <div class="tools" style="margin-top:10px"><button id="bigclean" disabled data-i18n="v2.clean_selected">移入回收站</button></div>
  <h3 class="sech" data-i18n="v2.dash_risk">缓存 / 风险文件</h3>
  <div class="tw"><table><thead><tr><th style="width:30px"></th><th data-i18n="col.name">文件名</th><th data-i18n="v2.clean_level">清理分级</th><th data-i18n="col.size">大小</th><th data-i18n="v2.path">路径</th></tr></thead><tbody id="dashrisk"></tbody></table></div>
  <div class="tools" style="margin-top:10px"><button id="riskclean" disabled data-i18n="v2.clean_selected">移入回收站</button></div>
  <h3 class="sech" data-i18n="v2.dash_dups">重复文件（哈希）</h3>
  <div id="dashdups"></div>
  <div class="tools" style="margin-top:10px"><button id="dupclean" disabled data-i18n="v2.clean_dups">清理重复项（保留每组第一个）</button></div>
  <h3 class="sech" data-i18n="v2.reports">清理报告</h3>
  <div id="dashreports" class="reports"></div>
  <h3 class="sech" data-i18n="v2.op_log">操作日志（本地）</h3>
  <div class="tools"><select id="logfilter" data-i18n-title="v2.log_filter" title="按操作类型筛选"><option value="" data-i18n="v2.log_all">全部操作</option><option value="trash">移入回收站</option><option value="restore">恢复</option><option value="purge">永久删除</option><option value="apply">归类</option><option value="export">另存导出</option></select></div>
  <div id="dashoplog" class="reports"></div>
  <h3 class="sech" data-i18n="v2.stats_title">使用统计（本地）</h3>
  <div id="dashstats" class="cards stats-cards"></div>
  <div class="hint" data-i18n="v2.stats_hint">仅在本机记录操作次数，不上传任何数据。</div>
</div>

<div class="pane" id="pd">
  <div class="tools"><button id="trashload" data-i18n="v2.trash_reload">刷新列表</button><button id="trashrestore" disabled data-i18n="v2.trash_restore">恢复选中</button><button id="trashpurge" disabled data-i18n="v2.trash_purge">永久删除</button><span class="count" id="trashstat"></span></div>
  <div id="trashlist"></div>
</div>

<div class="pane" id="pe">
  <div class="hint" id="indexhint"></div>
  <div class="cfg">
    <div class="cfg-row">
      <label data-i18n="v2.content_scope">索引范围</label>
      <label class="chk"><input type="checkbox" id="idxsrc"> <span data-i18n="v2.content_inc_src">包含微信源目录（只读）</span></label>
      <button class="primary" id="idxstart" data-i18n="v2.index_build">建立 / 更新索引</button>
      <button id="idxpause" disabled data-i18n="v2.scan_pause">暂停</button>
      <button id="idxcancel" disabled data-i18n="v2.scan_cancel">取消</button>
      <div class="prog"><div class="prog-in" id="idxprog-in"></div></div>
      <span class="prog-txt" id="idxprog-txt"></span>
    </div>
    <div class="cfg-row"><span class="count" id="idxstat"></span></div>
  </div>
  <div class="tools">
    <input id="qc" data-i18n-ph="v2.content_search_ph" placeholder="搜索文件内容 / 图片文字（空格分隔多关键词）" style="min-width:360px">
    <button class="primary" id="qcsearch" data-i18n="v2.content_search">搜索</button>
    <button id="qcclear" data-i18n="v2.clear_filter">清除</button>
    <span class="count" id="ccount"></span>
  </div>
  <div class="tw"><table><thead><tr><th data-i18n="col.name">文件名</th><th data-i18n="v2.content_match">匹配片段</th><th data-i18n="v2.content_source">来源</th><th data-i18n="col.cat">分类</th><th data-i18n="col.size">大小</th><th data-i18n="web.col_mtime">修改时间</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="tc"></tbody></table></div>
  <div class="empty" id="ec" data-i18n="v2.content_empty">尚未建立索引，或没有匹配结果</div>
  <h3 class="sech" data-i18n="v2.inv_title">财务单据台账与一键报销包</h3>
  <div class="hint" data-i18n="v2.inv_hint">扫描归档副本，自动识别发票、银行回单、合同与对账单，提取金额、日期、业务编号与往来单位；按业务键查重、按月与往来方汇总，可一键打包成报销包。只读取副本，不动源文件。</div>
  <div class="cards" id="invsum"></div>
  <div class="cfg">
    <div class="cfg-row">
      <label data-i18n="v2.inv_month">月份</label><select id="invmonth"><option value="" data-i18n="v2.inv_month_all">全部月份</option></select>
      <label data-i18n="v2.inv_doc_type">单据类型</label><select id="invdoctype"><option value="" data-i18n="v2.inv_doc_type_all">全部单据</option><option value="invoice" data-i18n="v2.dt_invoice">发票</option><option value="receipt" data-i18n="v2.dt_receipt">银行回单</option><option value="contract" data-i18n="v2.dt_contract">合同</option><option value="statement" data-i18n="v2.dt_statement">对账单</option><option value="reimbursement" data-i18n="v2.dt_reimbursement">报销附件</option><option value="other" data-i18n="v2.dt_other">其他</option></select>
      <label data-i18n="v2.inv_status">报销状态</label><select id="invstatusf">
        <option value="" data-i18n="v2.inv_status_all">全部状态</option>
        <option value="pending" data-i18n="v2.inv_st_pending">待报销</option>
        <option value="submitted" data-i18n="v2.inv_st_submitted">已提交</option>
        <option value="reimbursed" data-i18n="v2.inv_st_reimbursed">已报销</option>
        <option value="excluded" data-i18n="v2.inv_st_excluded">不报销</option>
      </select>
      <label class="chk"><input type="checkbox" id="invonlydup"> <span data-i18n="v2.inv_only_dup">仅看重复</span></label>
      <label class="chk"><input type="checkbox" id="invonlyreview"> <span data-i18n="v2.inv_only_review">仅需核对</span></label>
    </div>
  </div>
  <div class="tools">
    <button class="primary" id="invscan" data-i18n="v2.inv_scan">扫描单据</button>
    <button id="invreport" data-i18n="v2.inv_report">导出识别 CSV</button>
    <button id="invledgercsv" data-i18n="v2.inv_ledger_csv">导出台账 CSV</button>
    <button class="primary" id="invpack" data-i18n="v2.inv_pack">一键报销包</button>
    <button id="invclear" data-i18n="v2.inv_clear">清空结果</button>
    <span class="count" id="invcount"></span>
  </div>
  <div class="tw"><table><thead><tr><th style="width:30px"><input type="checkbox" id="invhdr"></th><th data-i18n="col.name">文件名</th><th data-i18n="v2.inv_amount">金额</th><th data-i18n="v2.inv_date">开票日期</th><th data-i18n="v2.inv_biz_no">业务编号</th><th data-i18n="v2.inv_seller">销售方</th><th data-i18n="v2.inv_doc_type">单据类型</th><th data-i18n="v2.inv_conf">置信度</th><th data-i18n="v2.inv_status">报销状态</th><th data-i18n="v2.inv_dup">查重</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="invtb"></tbody></table></div>
  <div class="empty" id="invempty" data-i18n="v2.inv_empty">尚无识别结果，点「扫描发票」开始</div>
  <h3 class="sech" data-i18n="v2.inv_breakdown">按月份 / 销售方汇总</h3>
  <div id="invbreakdown" class="cards"></div>
</div>

<div class="pane" id="pf">
  <div class="hint" data-i18n="v2.backup_intro">从「已整理文件」勾选文件后点「备份选中」，或在此按分类快速备份。备份只复制副本，不改动源文件。</div>
  <div class="cfg">
    <div class="cfg-row">
      <label data-i18n="v2.backup_dest">备份位置</label>
      <span id="bakdest" class="mut"></span>
    </div>
    <div class="cfg-row">
      <label data-i18n="v2.backup_quickcat">按分类备份</label>
      <select id="bakcat"><option value="" data-i18n="web.cat_all">全部分类</option><option value="documents" data-i18n="cat.documents">文档</option><option value="images" data-i18n="cat.images">图片</option><option value="archives" data-i18n="cat.archives">压缩包</option><option value="videos" data-i18n="cat.videos">视频</option><option value="audio" data-i18n="cat.audio">音频</option><option value="others" data-i18n="cat.others">其他</option></select>
      <button id="bakcatgo" data-i18n="v2.backup_go">备份该类</button>
      <span class="count" id="bakcatstat"></span>
    </div>
    <div class="cfg-row">
      <label data-i18n="v2.share_quickcat">按分类打包</label>
      <button id="sharecatgo" data-i18n="v2.share_go">打包该类</button>
      <span class="hint" data-i18n="v2.share_cat_hint">使用上方选中的分类，打成单个 ZIP 便于发送</span>
      <button id="shareopendir" data-i18n="v2.share_open_dir">打开分享目录</button>
    </div>
  </div>
  <h3 class="sech" data-i18n="v2.backup_history">备份记录</h3>
  <div class="tools"><button id="bakload" data-i18n="v2.backup_reload">刷新列表</button><span class="count" id="bakstat"></span></div>
  <div class="tw"><table><thead><tr><th data-i18n="v2.backup_time">备份时间</th><th data-i18n="v2.backup_files">文件</th><th data-i18n="col.size">大小</th><th data-i18n="v2.backup_tpl">命名模板</th><th data-i18n="v2.path">位置</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="baklist"></tbody></table></div>
  <div class="empty" id="bakempty" data-i18n="v2.backup_empty">暂无备份记录</div>
  <h3 class="sech" data-i18n="v2.share_history">分享记录</h3>
  <div class="tools"><button id="sharehistload" data-i18n="v2.share_reload">刷新列表</button><span class="count" id="sharestat"></span></div>
  <div class="tw"><table><thead><tr><th data-i18n="v2.share_col_time">打包时间</th><th data-i18n="col.name">文件名</th><th data-i18n="v2.share_col_files">文件数</th><th data-i18n="col.size">大小</th><th data-i18n="v2.share_col_enc">加密</th><th data-i18n="v2.path">位置</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="sharelist"></tbody></table></div>
  <div class="empty" id="shareempty" data-i18n="v2.share_history_empty">暂无分享包，打包后会显示在这里</div>
</div>

<div class="pane" id="pg">
  <div class="hint" data-i18n="v2.rule_intro">按发送人 / 群名、文件类型、时间条件把微信接收文件自动归档到指定子目录；只复制副本，不改动源文件。</div>
  <div class="cfg">
    <div class="cfg-row">
      <label data-i18n="v2.rule_dest">归档位置</label>
      <span id="ruledest" class="mut"></span>
    </div>
    <div class="cfg-row">
      <button class="primary" id="ruleadd" data-i18n="v2.rule_new">新建规则</button>
      <button id="ruleapplyall" data-i18n="v2.rule_apply_all">执行全部启用规则</button>
      <button id="ruleload" data-i18n="v2.rule_reload">刷新</button>
      <span class="count" id="rulestat"></span>
    </div>
  </div>
  <div class="tw"><table><thead><tr><th data-i18n="v2.rule_name">规则名称</th><th data-i18n="v2.rule_cond">条件</th><th data-i18n="v2.rule_target">目标子目录</th><th data-i18n="v2.rule_auto">扫描后自动</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="rulelist"></tbody></table></div>
  <div class="empty" id="ruleempty" data-i18n="v2.rule_empty">暂无规则，点「新建规则」开始配置</div>
  <h3 class="sech" data-i18n="v2.alias_title">归属别名映射</h3>
  <div class="hint" data-i18n="v2.alias_intro">把联系人/群名、项目及其别名保存在本地，用于解释「发送人/项目」线索；不读取微信加密数据库，置信度仅供人工核对。</div>
  <div class="cfg">
    <div class="cfg-row">
      <button class="primary" id="aliasadd" data-i18n="v2.alias_new">新建映射</button>
      <button id="aliasload" data-i18n="v2.alias_reload">刷新</button>
      <span class="count" id="aliasstat"></span>
    </div>
  </div>
  <div class="tw"><table><thead><tr><th data-i18n="v2.alias_kind">类型</th><th data-i18n="v2.alias_canonical">规范名称</th><th data-i18n="v2.alias_terms">别名词</th><th data-i18n="v2.alias_project">关联项目</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="aliastb"></tbody></table></div>
  <div class="empty" id="aliasempty" data-i18n="v2.alias_empty">暂无映射，点「新建映射」开始</div>
</div>

<div class="pane" id="ph">
  <div class="hint" data-i18n="v2.vault_intro">用密码把敏感文件加密存到本地保险箱。</div>
  <div class="cfg">
    <div class="cfg-row">
      <label data-i18n="v2.vault_status">状态</label>
      <span id="vstat" class="mut">—</span>
    </div>
    <div class="cfg-row" id="vaultauth">
      <input id="vpwd" type="password" data-i18n-ph="v2.vault_pwd_ph" placeholder="至少 6 个字符" autocomplete="off" style="width:200px">
      <input id="vpwd2" type="password" data-i18n-ph="v2.vault_pwd2_ph" placeholder="再次输入密码确认" autocomplete="off" style="width:200px;display:none">
      <button class="primary" id="vinit" data-i18n="v2.vault_init">创建保险箱</button>
      <button class="primary" id="vunlock" data-i18n="v2.vault_unlock" style="display:none">解锁</button>
      <button id="vlock" data-i18n="v2.vault_lock" style="display:none">锁定</button>
    </div>
    <div class="hint" data-i18n="v2.vault_init_warn">密码不会保存，忘记后无法恢复；创建时需输入两次确认。</div>
    <div class="cfg-row" id="vaultaddrow" style="display:none">
      <button id="vaddsel" data-i18n="v2.vault_add_sel">加入选中文件</button>
      <span class="mut" data-i18n="v2.vault_add">在「已整理文件」页选择后加入</span>
    </div>
  </div>
  <div class="tw"><table><thead><tr><th data-i18n="v2.vault_added">加入时间</th><th data-i18n="col.name">文件名</th><th data-i18n="col.size">大小</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="vlist"></tbody></table></div>
  <div class="empty" id="vempty" data-i18n="v2.vault_empty">保险箱为空，或尚未解锁</div>
</div>
</main>

<div class="mask" id="detailmask">
<div class="dlg detaildlg">
  <div class="det-head"><h2 id="det-name"></h2><button id="detclose">✕</button></div>
  <div id="det-body"></div>
  <div class="row"><button id="detopen">打开</button><button id="detlocate">打开所在文件夹</button><button id="detstar">星标</button><button id="dettrash">移入回收站</button></div>
</div>
</div>
<div class="mask" id="exportmask">
<div class="dlg">
  <h2 data-i18n="v2.export_title">另存到本地</h2>
  <div class="hint" data-i18n="v2.export_hint">将文件复制到指定目录，可自定义命名。源文件与微信目录不受影响。</div>
  <label for="expdest" data-i18n="v2.export_dest">目标目录</label>
  <input id="expdest" data-i18n-ph="v2.export_dest_ph" placeholder="留空则使用归类目录" autocomplete="off">
  <label for="exptpl" data-i18n="v2.export_tpl">命名模板</label>
  <select id="exptpl">
    <option value="[日期]-[发送人]-[原名]" data-i18n="v2.tpl_ds">日期-发送人-原名</option>
    <option value="[日期]-[原名]" data-i18n="v2.tpl_d">日期-原名</option>
    <option value="[发送人]-[原名]" data-i18n="v2.tpl_s">发送人-原名</option>
    <option value="[原名]" data-i18n="v2.tpl_o">原名</option>
  </select>
  <div class="pv" id="exppv" data-i18n="v2.export_pv_ph">预览文件名</div>
  <div class="row">
    <button id="expcancel" data-i18n="web.cancel">取消</button>
    <button class="primary" id="expgo" data-i18n="v2.export_btn">另存</button>
  </div>
</div>
</div>
<div class="mask" id="bakmask">
<div class="dlg">
  <h2 data-i18n="v2.backup_title">备份选中文件</h2>
  <div class="hint" id="bakhint"></div>
  <label for="bakdestinput" data-i18n="v2.backup_dest">备份位置</label>
  <input id="bakdestinput" data-i18n-ph="v2.backup_dest_ph" placeholder="留空使用默认备份目录" autocomplete="off">
  <label for="baktpl" data-i18n="v2.export_tpl">命名模板</label>
  <select id="baktpl">
    <option value="[日期]-[发送人]-[原名]" data-i18n="v2.tpl_ds">日期-发送人-原名</option>
    <option value="[日期]-[原名]" data-i18n="v2.tpl_d">日期-原名</option>
    <option value="[发送人]-[原名]" data-i18n="v2.tpl_s">发送人-原名</option>
    <option value="[原名]" data-i18n="v2.tpl_o">原名</option>
  </select>
  <label class="chk" style="margin-top:12px"><input type="checkbox" id="bakrel"> <span data-i18n="v2.backup_keeprel">保留归档分类子目录</span></label>
  <div class="pv" id="bakpv" data-i18n="v2.backup_pv">将复制 N 个文件</div>
  <div class="row">
    <button id="bakcancel" data-i18n="web.cancel">取消</button>
    <button class="primary" id="bakgo" data-i18n="v2.backup_start">开始备份</button>
  </div>
</div>
</div>
<div class="mask" id="sharemask">
<div class="dlg">
  <h2 data-i18n="v2.share_title">打包分享</h2>
  <div class="hint" id="sharehint"></div>
  <label for="sharedestinput" data-i18n="v2.share_dest">保存位置</label>
  <input id="sharedestinput" data-i18n-ph="v2.share_dest_ph" placeholder="留空使用默认分享目录" autocomplete="off">
  <label for="sharenameinput" data-i18n="v2.share_name">压缩包文件名</label>
  <input id="sharenameinput" data-i18n-ph="v2.share_name_ph" placeholder="留空自动生成" autocomplete="off">
  <label for="sharetpl" data-i18n="v2.export_tpl">命名模板</label>
  <select id="sharetpl">
    <option value="[日期]-[发送人]-[原名]" data-i18n="v2.tpl_ds">日期-发送人-原名</option>
    <option value="[日期]-[原名]" data-i18n="v2.tpl_d">日期-原名</option>
    <option value="[发送人]-[原名]" data-i18n="v2.tpl_s">发送人-原名</option>
    <option value="[原名]" data-i18n="v2.tpl_o">原名</option>
  </select>
  <label for="sharepwd" data-i18n="v2.share_pwd">解压密码（可选）</label>
  <input id="sharepwd" type="password" data-i18n-ph="v2.share_pwd_ph" placeholder="留空不加密，至少 6 位" autocomplete="off">
  <label for="sharepwd2" data-i18n="v2.share_pwd2">确认密码</label>
  <input id="sharepwd2" type="password" data-i18n-ph="v2.share_pwd2_ph" placeholder="再输入一次密码" autocomplete="off">
  <div class="hint" data-i18n="v2.share_pwd_tip">AES 加密包；密码不会保存，请务必牢记，收件人需用 7-Zip / WinRAR 等支持 AES 的工具解压。加密组件缺失时会直接报错，不会生成无密码包。</div>
  <label class="chk" style="margin-top:12px"><input type="checkbox" id="sharerel"> <span data-i18n="v2.backup_keeprel">保留归档分类子目录</span></label>
  <div class="pv" id="sharepv" data-i18n="v2.share_pv">将打包 N 个文件</div>
  <div class="row">
    <button id="sharecancel" data-i18n="web.cancel">取消</button>
    <button class="primary" id="sharego" data-i18n="v2.share_start">开始打包</button>
  </div>
</div>
</div>
<div class="mask" id="invpackmask">
<div class="dlg">
  <h2 data-i18n="v2.inv_pack_title">一键生成报销包</h2>
  <div class="hint" id="invpackhint"></div>
  <label for="invpacktitle" data-i18n="v2.inv_pack_name">包名</label>
  <input id="invpacktitle" data-i18n-ph="v2.inv_pack_name_ph" placeholder="留空自动生成" autocomplete="off">
  <label for="invpackpwd" data-i18n="v2.share_pwd">解压密码（可选）</label>
  <input id="invpackpwd" type="password" data-i18n-ph="v2.share_pwd_ph" placeholder="留空不加密，至少 6 位" autocomplete="off">
  <label for="invpackpwd2" data-i18n="v2.share_pwd2">确认密码</label>
  <input id="invpackpwd2" type="password" data-i18n-ph="v2.share_pwd2_ph" placeholder="再输入一次密码" autocomplete="off">
  <div class="hint" data-i18n="v2.share_pwd_tip">AES 加密包；密码不会保存，请务必牢记，收件人需用 7-Zip / WinRAR 等支持 AES 的工具解压。加密组件缺失时会直接报错，不会生成无密码包。</div>
  <label class="chk" style="margin-top:12px"><input type="checkbox" id="invpackcsv" checked> <span data-i18n="v2.inv_pack_csv">附「报销台账.csv」</span></label>
  <label class="chk"><input type="checkbox" id="invpackmark"> <span data-i18n="v2.inv_pack_mark">打包后把包内发票标为「已提交」</span></label>
  <div class="pv" id="invpackpv"></div>
  <div class="row">
    <button id="invpackcancel" data-i18n="web.cancel">取消</button>
    <button class="primary" id="invpackgo" data-i18n="v2.inv_pack_go">生成报销包</button>
  </div>
</div>
</div>
<div class="mask" id="bakdetailmask">
<div class="dlg detaildlg">
  <div class="det-head"><h2 id="bakdet-name"></h2><button id="bakdetclose">✕</button></div>
  <div id="bakdet-body"></div>
  <div class="row"><button id="bakdetrestore" class="primary" data-i18n="v2.backup_restore">恢复到原位置</button></div>
</div>
</div>
<div class="mask" id="rulemask">
<div class="dlg">
  <h2 id="rulemtitle" data-i18n="v2.rule_new">新建规则</h2>
  <label for="rulename" data-i18n="v2.rule_name">规则名称</label>
  <input id="rulename" autocomplete="off">
  <label for="rulesender" data-i18n="v2.rule_sender">发送人 / 群名（包含）</label>
  <input id="rulesender" data-i18n-ph="v2.rule_sender_ph" placeholder="如：张三 或 家长群" autocomplete="off">
  <label for="rulekw" data-i18n="v2.rule_kw">文件名关键词</label>
  <input id="rulekw" data-i18n-ph="v2.rule_kw_ph" placeholder="留空不限" autocomplete="off">
  <label data-i18n="v2.rule_cats">文件类型</label>
  <div class="rule-cats" id="rulecats"></div>
  <div class="rule-grid">
    <div><label for="rulemf" data-i18n="v2.rule_month_from">起始月份</label><input id="rulemf" placeholder="YYYY-MM"></div>
    <div><label for="rulemt" data-i18n="v2.rule_month_to">结束月份</label><input id="rulemt" placeholder="YYYY-MM"></div>
    <div><label for="ruledays" data-i18n="v2.rule_days">最近 N 天</label><input id="ruledays" type="number" min="0" value="0"></div>
  </div>
  <label for="rulesub" data-i18n="v2.rule_sub">目标子目录（相对归档目录）</label>
  <input id="rulesub" data-i18n-ph="v2.rule_sub_ph" placeholder="如：张三/合同" autocomplete="off">
  <label for="ruletpl" data-i18n="v2.export_tpl">命名模板</label>
  <select id="ruletpl">
    <option value="[日期]-[原名]" data-i18n="v2.tpl_d">日期-原名</option>
    <option value="[日期]-[发送人]-[原名]" data-i18n="v2.tpl_ds">日期-发送人-原名</option>
    <option value="[发送人]-[原名]" data-i18n="v2.tpl_s">发送人-原名</option>
    <option value="[原名]" data-i18n="v2.tpl_o">原名</option>
  </select>
  <label for="ruletag" data-i18n="v2.rule_tag">命中后加标签</label>
  <input id="ruletag" data-i18n-ph="v2.rule_tag_ph" placeholder="留空不加" autocomplete="off">
  <label class="chk" style="margin-top:12px"><input type="checkbox" id="ruleenabled" checked> <span data-i18n="v2.rule_enabled">启用此规则</span></label>
  <label class="chk" style="margin-left:14px"><input type="checkbox" id="ruleauto"> <span data-i18n="v2.rule_auto_hint">扫描后自动执行</span></label>
  <div class="pv" id="rulepv"></div>
  <div class="row">
    <button id="rulecancel" data-i18n="web.cancel">取消</button>
    <button id="rulepreview" data-i18n="v2.rule_preview">预览命中</button>
    <button class="primary" id="rulesave" data-i18n="v2.rule_save">保存规则</button>
  </div>
</div>
</div>
<div class="mask" id="aliasmask">
<div class="dlg">
  <h2 id="aliasmtitle" data-i18n="v2.alias_new">新建映射</h2>
  <div class="hint" data-i18n="v2.alias_hint">别名词至少 2 个字符，多个用逗号分隔；匹配基于文件名与落盘路径，绝不读取聊天数据库。</div>
  <label for="aliaskind" data-i18n="v2.alias_kind">类型</label>
  <select id="aliaskind">
    <option value="contact" data-i18n="v2.alias_kind_contact">联系人 / 群名</option>
    <option value="project" data-i18n="v2.alias_kind_project">项目</option>
  </select>
  <label for="aliascanonical" data-i18n="v2.alias_canonical">规范名称</label>
  <input id="aliascanonical" data-i18n-ph="v2.alias_canon_ph" placeholder="如：张三 或 华东项目" autocomplete="off">
  <label for="aliasterms" data-i18n="v2.alias_terms">别名词</label>
  <input id="aliasterms" data-i18n-ph="v2.alias_terms_ph" placeholder="如：张工, 张三丰, zs" autocomplete="off">
  <div id="aliasprojrow">
    <label for="aliasproject" data-i18n="v2.alias_project">关联项目（可选）</label>
    <input id="aliasproject" data-i18n-ph="v2.alias_project_ph" placeholder="如：华东项目" autocomplete="off">
  </div>
  <label for="aliasnote" data-i18n="v2.alias_note">备注（可选）</label>
  <input id="aliasnote" maxlength="120" autocomplete="off">
  <div class="row">
    <button id="aliascancel" data-i18n="web.cancel">取消</button>
    <button class="primary" id="aliassave" data-i18n="v2.alias_save">保存映射</button>
  </div>
</div>
</div>
<div class="mask" id="ruleprevmask">
<div class="dlg detaildlg">
  <div class="det-head"><h2 id="ruleprev-name"></h2><button id="ruleprevclose">✕</button></div>
  <div id="ruleprev-body"></div>
  <div class="row"><button class="primary" id="ruleprevgo" data-i18n="v2.rule_apply_sel">执行此规则</button></div>
</div>
</div>
<div class="mask" id="setmask">
<div class="dlg">
  <h2 data-i18n="web.dlg_title">更改归类目录</h2>
  <div class="hint" data-i18n="web.dlg_hint">修改后，当前归类目录里的所有文件会自动迁移到新目录。源文件（微信接收目录）不受影响。</div>
  <label for="newdest" data-i18n="web.newdest">新目录路径</label>
  <input id="newdest" data-i18n-ph="web.newdest_ph" placeholder="例如 D:\我的微信文件" autocomplete="off">
  <div class="pv" id="setpv" data-i18n="web.preview_ph">输入路径后点「预览」查看将迁移的文件</div>
  <div class="row">
    <button id="setcancel" data-i18n="web.cancel">取消</button>
    <button id="setpreview" data-i18n="web.preview">预览</button>
    <button class="primary" id="setapply" disabled data-i18n="web.migrate_apply">迁移并应用</button>
  </div>
</div>
</div>
<div id="toast"></div>
<script>
var I18N=__I18NJS__,LANG=__LANGJS__,CSRF=__CSRFJS__;
var AF=[],BF=[],DEST=__DESTJS__,BACKUPROOT=__BACKUPROOTJS__,SEL=new Set(),BSEL=new Set(),SORT={a:{k:'',d:1},b:{k:'',d:1}},PAGE={a:1,b:1},PS=30;
function T(key,vars){
  var s=(I18N[LANG]&&I18N[LANG][key])||(I18N.zh&&I18N.zh[key])||key;
  if(vars)s=s.replace(/\{(\w+)\}/g,function(m,k){return vars[k]!==undefined?vars[k]:m});
  return s;
}
function updatePathLabel(){
  var el=document.getElementById('pathbtn');
  el.textContent=DEST+' · '+T('web.path_change');
  el.title=T('web.path_tip');
}
// ---- 月份范围：快捷预设 + 自定义年月面板 ----
var MR={a:{from:'',to:''},b:{from:'',to:''}},MRPOPEN='';
var MRMON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function mrYM(y,m){return y+'-'+(m<10?'0':'')+m}
function mrShift(y,m,d){var t=y*12+(m-1)+d;return [Math.floor(t/12),t%12+1]}
function mrText(v){var y=v.slice(0,4),m=parseInt(v.slice(5,7),10);return LANG==='zh'?(y+'年'+m+'月'):(MRMON[m-1]+' '+y)}
function mrLabel(from,to){
  if(!from&&!to)return T('v2.month_all');
  if(from&&to&&from===to)return mrText(from);
  if(from&&to){
    var fy=from.slice(0,4),ty=to.slice(0,4),fm=parseInt(from.slice(5),10),tm=parseInt(to.slice(5),10);
    if(fy===ty)return LANG==='zh'?(fy+'年'+fm+'–'+tm+'月'):(MRMON[fm-1]+'–'+MRMON[tm-1]+' '+fy);
    return mrText(from)+' – '+mrText(to);
  }
  return (from?'≥ ':'≤ ')+mrText(from||to);
}
function mrYears(){
  var set={},cur=new Date().getFullYear();set[cur]=1;
  AF.forEach(function(x){var m=(x.rel||'').match(/20\d{2}-\d{2}/);if(m)set[parseInt(m[0].slice(0,4),10)]=1});
  BF.forEach(function(x){if(x.month)set[parseInt((''+x.month).slice(0,4),10)]=1});
  return Object.keys(set).map(function(x){return parseInt(x,10)}).sort(function(a,b){return b-a});
}
function mrPresets(){
  var d=new Date(),y=d.getFullYear(),m=d.getMonth()+1,lm=mrShift(y,m,-1),r3=mrShift(y,m,-2);
  return [
    {k:'all',t:T('v2.month_all'),f:'',o:''},
    {k:'this',t:T('v2.month_this'),f:mrYM(y,m),o:mrYM(y,m)},
    {k:'last',t:T('v2.month_last'),f:mrYM(lm[0],lm[1]),o:mrYM(lm[0],lm[1])},
    {k:'r3',t:T('v2.month_recent3'),f:mrYM(r3[0],r3[1]),o:mrYM(y,m)},
    {k:'year',t:T('v2.month_this_year'),f:mrYM(y,1),o:mrYM(y,12)},
    {k:'lyear',t:T('v2.month_last_year'),f:mrYM(y-1,1),o:mrYM(y-1,12)}
  ];
}
function mrRefreshLabels(){
  [['a','fmonth-label'],['b','sel-month-label']].forEach(function(p){
    var el=document.getElementById(p[1]);if(el)el.textContent=mrLabel(MR[p[0]].from,MR[p[0]].to);
  });
  if(MRPOPEN)mrBuild(MRPOPEN);
}
function mrBuild(which){
  var pop=document.getElementById(which==='a'?'mr-pop-a':'mr-pop-b');if(!pop)return;
  var st=MR[which],presets=mrPresets(),years=mrYears();
  var quick=presets.map(function(p){var on=(st.from===p.f&&st.to===p.o)?' on':'';return '<button type="button" data-k="'+p.k+'"'+on+'>'+esc(p.t)+'</button>'}).join('');
  var yopt='<option value="">'+esc(T('v2.month_any'))+'</option>'+years.map(function(y){return '<option value="'+y+'">'+y+(LANG==='zh'?'年':'')+'</option>'}).join('');
  var mopt='<option value="">'+esc(T('v2.month_any'))+'</option>';
  for(var i=1;i<=12;i++)mopt+='<option value="'+mrYM(2000,i).slice(5)+'">'+(LANG==='zh'?(i+'月'):MRMON[i-1])+'</option>';
  var fy=st.from?st.from.slice(0,4):'',fm=st.from?st.from.slice(5):'';
  var ty=st.to?st.to.slice(0,4):'',tm=st.to?st.to.slice(5):'';
  pop.innerHTML='<div class="mr-quick">'+quick+'</div><div class="mr-sep">'+esc(T('v2.month_custom'))+'</div>'+
    '<div class="mr-row"><span>'+esc(T('v2.month_from'))+'</span><select data-r="fy">'+yopt+'</select><select data-r="fm">'+mopt+'</select></div>'+
    '<div class="mr-row"><span>'+esc(T('v2.month_to'))+'</span><select data-r="ty">'+yopt+'</select><select data-r="tm">'+mopt+'</select></div>'+
    '<div class="mr-err"></div>'+
    '<div class="mr-foot"><button type="button" data-k="cancel">'+esc(T('web.cancel'))+'</button><button type="button" class="primary" data-k="apply">'+esc(T('v2.month_apply'))+'</button></div>';
  function sel(r,v){var el=pop.querySelector('[data-r="'+r+'"]');if(el)el.value=v}
  sel('fy',fy);sel('fm',fm);sel('ty',ty);sel('tm',tm);
}
function mrClose(){if(MRPOPEN){var p=document.getElementById(MRPOPEN==='a'?'mr-pop-a':'mr-pop-b');if(p)p.classList.remove('open')}MRPOPEN=''}
function mrSet(which,from,to){MR[which]={from:from||'',to:to||''};mrRefreshLabels();mrClose();if(which==='a'){PAGE.a=1;renderA()}}
function mrInit(){
  [['a','fmonth','mr-pop-a'],['b','sel-month','mr-pop-b']].forEach(function(p){
    var btn=document.getElementById(p[1]),pop=document.getElementById(p[2]);
    btn.onclick=function(e){
      e.stopPropagation();
      if(MRPOPEN===p[0]){mrClose();return}
      mrClose();MRPOPEN=p[0];mrBuild(p[0]);pop.classList.add('open');
    };
    pop.addEventListener('click',function(e){
      e.stopPropagation();
      var b=e.target.closest('button');
      if(!b)return;
      var k=b.dataset.k;
      if(k==='cancel'){mrClose();return}
      if(k==='apply'){
        function val(r){var el=pop.querySelector('[data-r="'+r+'"]');return el?el.value:''}
        var fy=val('fy'),fm=val('fm'),ty=val('ty'),tm=val('tm');
        var from=fy?mrYM(+fy,fm?+fm:1):'',to=ty?mrYM(+ty,tm?+tm:12):'';
        if(!fy&&fm){pop.querySelector('.mr-err').textContent=T('v2.month_need_year');return}
        if(!ty&&tm){pop.querySelector('.mr-err').textContent=T('v2.month_need_year');return}
        if(from&&to&&from>to){pop.querySelector('.mr-err').textContent=T('v2.month_invalid');return}
        mrSet(p[0],from,to);return;
      }
      if(k){var ps=mrPresets().filter(function(x){return x.k===k})[0];if(ps)mrSet(p[0],ps.f,ps.o)}
    });
  });
  document.addEventListener('click',function(e){if(MRPOPEN&&!e.target.closest('.mr-wrap'))mrClose()});
}
function applyI18n(){
  document.documentElement.lang=LANG==='zh'?'zh-CN':'en';
  document.title=T('web.title');
  document.querySelectorAll('[data-i18n]').forEach(function(el){el.textContent=T(el.dataset.i18n)});
  document.querySelectorAll('[data-i18n-ph]').forEach(function(el){el.placeholder=T(el.dataset.i18nPh)});
  document.querySelectorAll('[data-i18n-title]').forEach(function(el){el.title=T(el.dataset.i18nTitle)});
  updatePathLabel();mrRefreshLabels();renderA();renderB();renderC();if(IDX)setIndexUI(IDX);
  if(typeof BAKLIST!=='undefined'&&BAKLIST)renderBackup();
  if(typeof INVLIST!=='undefined')renderInvoices();
  if(typeof RULELIST!=='undefined')renderRules();
  if(typeof ALIASLIST!=='undefined')renderAliases();
  var bd=document.getElementById('bakdest');if(bd)bd.textContent=BACKUPROOT;
}
function pageInfo(rows,which){
  var total=rows.length,pages=Math.max(1,Math.ceil(total/PS));
  if(PAGE[which]>pages)PAGE[which]=pages;if(PAGE[which]<1)PAGE[which]=1;
  var start=(PAGE[which]-1)*PS;
  return {slice:rows.slice(start,start+PS),total:total,pages:pages,start:start};
}
function pageBar(pi,which){
  var el=document.getElementById(which==='a'?'pga':'pgb');
  if(!pi.total){el.innerHTML='';return}
  var opts=[30,50,100,1000000].map(function(n){return '<option value="'+n+'"'+(PS===n?' selected':'')+'>'+(n>100000?esc(T('web.page_all')):n+' '+esc(T('web.per_page')))+'</option>'}).join('');
  el.innerHTML='<button data-pg="first"'+(PAGE[which]<=1?' disabled':'')+'>'+esc(T('web.first'))+'</button>'
   +'<button data-pg="prev"'+(PAGE[which]<=1?' disabled':'')+'>'+esc(T('web.prev'))+'</button>'
   +'<span class="pinfo">'+esc(T('web.page_info',{p:PAGE[which],pages:pi.pages,total:pi.total}))+'</span>'
   +'<button data-pg="next"'+(PAGE[which]>=pi.pages?' disabled':'')+'>'+esc(T('web.next'))+'</button>'
   +'<button data-pg="last"'+(PAGE[which]>=pi.pages?' disabled':'')+'>'+esc(T('web.last'))+'</button>'
   +'<select data-ps="'+which+'" title="'+esc(T('web.ps_title'))+'">'+opts+'</select>';
}
function pageCtl(which){
  var el=document.getElementById(which==='a'?'pga':'pgb');
  el.onclick=function(e){var b=e.target.closest('button[data-pg]');if(!b||b.disabled)return;
    var rows=which==='a'?afRows():BF;
    var pages=Math.max(1,Math.ceil(rows.length/PS)),act=b.dataset.pg;
    if(act==='first')PAGE[which]=1;else if(act==='prev')PAGE[which]--;else if(act==='next')PAGE[which]++;else if(act==='last')PAGE[which]=pages;
    PAGE[which]=Math.max(1,Math.min(pages,PAGE[which]));
    if(which==='a')renderA();else renderB();
  };
  el.onchange=function(e){if(e.target.dataset.ps){PS=parseInt(e.target.value);PAGE.a=1;PAGE.b=1;renderA();renderB()}};
}
function applySort(rows,which){
  var s=SORT[which];if(!s.k)return rows;
  return rows.slice().sort(function(a,b){
    var x=a[s.k],y=b[s.k];
    if(s.k==='cat'){x=T('cat.'+x);y=T('cat.'+y)}
    var r;
    if(typeof x==='number'&&typeof y==='number')r=x-y;
    else if(s.k==='mtime')r=(a.mtime||0)-(b.mtime||0);
    else r=String(x||'').localeCompare(String(y||''),LANG==='zh'?'zh-CN':'en');
    return r*s.d;
  });
}
function setupSort(){
  document.querySelectorAll('th.sortable').forEach(function(th){
    th.onclick=function(){
      var w=th.dataset.s,k=th.dataset.k,s=SORT[w];
      if(s.k===k)s.d*=-1;else{s.k=k;s.d=1}
      document.querySelectorAll('th.sortable').forEach(function(t){
        var q=SORT[t.dataset.s];
        t.classList.toggle('sorted',q.k===t.dataset.k);
        t.querySelector('.arrow').textContent=q.k===t.dataset.k?(q.d===1?'▲':'▼'):'';
      });
      if(w==='a')renderA();else renderB();
    };
  });
}
function toast(s){var t=document.getElementById('toast');t.textContent=s;t.className='show';clearTimeout(t._t);t._t=setTimeout(function(){t.className=''},2200)}
function fmt(n){if(n<1024)return n+' B';if(n<1048576)return (n/1024).toFixed(1)+' KB';if(n<1073741824)return (n/1048576).toFixed(1)+' MB';return (n/1073741824).toFixed(2)+' GB'}
function esc(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;')}
function api(u,cb){fetch(u,{headers:{'X-CSRF-Token':CSRF}}).then(function(r){return r.json()}).then(cb).catch(function(){toast(T('web.err_request'))})}
function post(u,data,cb,fail){fetch(u,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':CSRF},body:JSON.stringify(data||{})}).then(function(r){return r.json()}).then(cb).catch(function(){if(fail)fail();toast(T('web.err_request'))})}
function dangerConfirm(action,key,cb){post('/api/danger/confirm',{action:action,key:key},function(d){if(d.ok&&d.confirm_token)cb(d.confirm_token);else toast(d.error||T('web.err_fail'))})}
function track(ev,props){var d=props||{};d.event=ev;post('/api/track',d,function(){})}
function fmtTime(ts){var d=new Date(ts*1000);return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2)+' '+('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2)}
function afRows(){var q=document.getElementById('qa').value.trim().toLowerCase(),f=document.getElementById('fa').value;return AF.filter(function(x){return (!q||x.rel.toLowerCase().indexOf(q)>=0)&&(!f||x.cat===f)})}
function renderA(){
  var rows=applySort(afRows(),'a');
  var pi=pageInfo(rows,'a');
  document.getElementById('ta').innerHTML=pi.slice.map(function(x){var on=SEL.has(x.path)?' checked':'';return '<tr><td class="cbox"><input type="checkbox" class="ca-box" data-p="'+esc(x.path)+'"'+on+'></td><td class="cbox"><span class="star-cell" data-p="'+esc(x.path)+'" style="cursor:pointer;color:'+(isStar(x.path)?'#e6a700':'#ccc')+'" title="'+esc(T('v2.star_toggle'))+'">'+(isStar(x.path)?'★':'☆')+'</span></td><td class="name" data-d="'+esc(x.path)+'" style="cursor:pointer;color:#1a5fd6" title="'+esc(x.rel)+'">'+esc(x.name)+'</td><td><span class="tag t-'+x.cat+'">'+esc(T('cat.'+x.cat))+'</span></td><td class="mut sender-cell" data-d="'+esc(x.path)+'" title="'+esc(clueTitle(x.clue))+'" style="cursor:pointer">'+esc(x.sender||'—')+'</td><td class="mut tags-cell" data-d="'+esc(x.path)+'" title="'+esc(T('v2.tag_hint'))+'" style="cursor:pointer">'+esc((x.tags||[]).join(', ')||'—')+'</td><td class="mut num">'+fmt(x.size)+'</td><td class="mut num">'+fmtTime(x.mtime)+'</td><td class="act"><button data-d="'+esc(x.path)+'">'+esc(T('v2.detail'))+'</button><button data-o="'+esc(x.path)+'">'+esc(T('web.act_open'))+'</button><button data-r="'+esc(x.path)+'">'+esc(T('web.act_locate'))+'</button><button data-c="'+esc(x.path)+'">'+esc(T('web.act_copy'))+'</button><button data-u="'+esc(x.path)+'">'+esc(T('v2.undo_row'))+'</button><button data-x="'+esc(x.path)+'">'+esc(T('web.act_del'))+'</button></td></tr>'}).join('');
  pageBar(pi,'a');
  document.getElementById('ca').textContent=T('web.count_a',{n:rows.length,total:AF.length})+(SEL.size?' '+T('web.count_a_sel',{sel:SEL.size}):'');
  var allRows=afRows(),selCount=allRows.filter(function(x){return SEL.has(x.path)}).length;
  var hdr=document.getElementById('ahdr');hdr.checked=allRows.length>0&&selCount===allRows.length;hdr.indeterminate=selCount>0&&selCount<allRows.length;
  document.getElementById('aopen').disabled=!SEL.size;
  document.getElementById('abak').disabled=!SEL.size;
document.getElementById('ashare').disabled=!SEL.size;
document.getElementById('aundo').disabled=!SEL.size;
document.getElementById('adel').disabled=!SEL.size;
}
function openMany(paths){
  var btn=document.getElementById('aopen');btn.disabled=true;
  post('/api/open',{paths:paths},function(d){btn.disabled=false;if(!d.ok)toast(d.error||T('web.err_open'));else toast(T('web.toast_opened',{n:d.n}))});
}
function trashMany(paths){
  var list=paths.slice(0,5).map(function(p){return p.split(/[\\/]/).pop()}).join('\n')+(paths.length>5?'\n…':'');
  if(!confirm(T('web.confirm_trash',{n:paths.length,list:list})+'\n'+T('v2.risk_body')))return;
  post('/api/trash/app',{paths:paths,reason:'list'},function(d){if(d.ok){toast(T('web.toast_trashed',{n:d.n}));SEL.clear();loadA()}else toast(d.error||T('web.err_fail'))});
}
function undoMany(paths){
  var list=paths.slice(0,5).map(function(p){return p.split(/[\\/]/).pop()}).join('\n')+(paths.length>5?'\n…':'');
  if(!confirm(T('v2.undo_confirm',{n:paths.length,list:list})))return;
  post('/api/archive/undo',{paths:paths},function(d){
    if(d.ok){toast(T('v2.undo_done',{n:d.n}));SEL.clear();loadA();if(typeof loadInvoices==='function')loadInvoices()}
    else toast((d.failed&&d.failed[0]&&d.failed[0].error)||d.error||T('web.err_fail'));
    if(!d.ok)loadA();
  },function(){toast(T('web.err_fail'))});
}
function renderB(){
  var rows=applySort(BF,'b');
  var pi=pageInfo(rows,'b');
  document.getElementById('tb').innerHTML=pi.slice.map(function(x){var i=BF.indexOf(x),on=BSEL.has(x.path)?' checked':'';return '<tr><td class="cbox"><input type="checkbox" data-i="'+i+'"'+on+'></td><td class="cbox"><span class="star-cell" data-p="'+esc(x.path)+'" style="cursor:pointer;color:'+(isStar(x.path)?'#e6a700':'#ccc')+'" title="'+esc(T('v2.star_toggle'))+'">'+(isStar(x.path)?'★':'☆')+'</span></td><td class="name" title="'+esc(x.path)+'">'+esc(x.name)+'</td><td class="mut">'+esc(x.account)+'</td><td class="mut">'+(x.month||'—')+'</td><td class="mut num">'+fmt(x.size)+'</td><td><span class="tag t-'+x.cat+'">'+esc(T('cat.'+x.cat))+'</span></td><td class="mut sender-cell" data-d="'+esc(x.path)+'" title="'+esc(clueTitle(x.clue))+'" style="cursor:pointer">'+esc(x.sender||'—')+'</td><td class="mut tags-cell" data-d="'+esc(x.path)+'" title="'+esc(T('v2.tag_hint'))+'" style="cursor:pointer">'+esc((x.tags||[]).join(', ')||'—')+'</td><td class="mut">'+esc(T(x.exists===false?'v2.src_missing':'v2.src_present'))+'</td></tr>'}).join('');
  pageBar(pi,'b');
  var bh=document.getElementById('hdr');bh.checked=BF.length>0&&BSEL.size===BF.length;bh.indeterminate=BSEL.size>0&&BSEL.size<BF.length;
  document.getElementById('eb').style.display=rows.length?'none':'block';
  document.getElementById('cb').textContent=T('web.count_b',{n:rows.length})+(BSEL.size&&BSEL.size!==BF.length?' '+T('web.count_b_sel',{sel:BSEL.size}):'');
  document.getElementById('apply').disabled=!BSEL.size;
}
function loadA(){api('/api/files',function(d){
  AF=d.files;
  document.getElementById('n1').textContent=AF.length;
  var tot=d.total_bytes,unit=' B';if(tot>=1073741824){unit=' GB';tot=tot/1073741824}else if(tot>=1048576){unit=' MB';tot=tot/1048576}else if(tot>=1024){unit=' KB';tot=tot/1024}
  document.getElementById('n2').textContent=tot.toFixed(1)+unit+' · '+DEST.split(/[\\/]/).pop();
  var cc={documents:0,audio:0,archives:0};
  AF.forEach(function(x){if(cc[x.cat]!==undefined)cc[x.cat]++});
  document.getElementById('qc-doc').textContent=cc.documents;
  document.getElementById('qc-audio').textContent=cc.audio;
  document.getElementById('qc-arch').textContent=cc.archives;
  renderA();
})}
document.querySelectorAll('.tab').forEach(function(t){t.onclick=function(){
  document.querySelectorAll('.tab').forEach(function(x){x.classList.remove('on')});
  document.querySelectorAll('.pane').forEach(function(x){x.classList.remove('on')});
  t.classList.add('on');
  document.getElementById('p'+t.dataset.t).classList.add('on');
  // 切换 Tab 时按需加载数据，避免进入回收站/空间分析时还是空白
  if(t.dataset.t==='c'&&typeof loadDash==='function')loadDash();
  if(t.dataset.t==='d'&&typeof loadTrash==='function')loadTrash();
  if(t.dataset.t==='e'&&typeof loadInvoices==='function')loadInvoices();
  if(t.dataset.t==='g'&&typeof loadAliases==='function')loadAliases();
  if(t.dataset.t==='h'&&typeof loadVault==='function')loadVault();
}});
document.querySelectorAll('.qbox').forEach(function(b){b.onclick=function(){
  document.querySelectorAll('.qbox').forEach(function(x){x.classList.remove('active')});b.classList.add('active');
  document.getElementById('fa').value=b.dataset.cat||'';
  document.querySelector('.tab[data-t=a]').click();
  renderA();
}});
var _searchTimer=null;
document.getElementById('qa').addEventListener('input',function(){renderA();clearTimeout(_searchTimer);_searchTimer=setTimeout(function(){if(document.getElementById('qa').value.trim())track('search',{n:1})},800)});
document.getElementById('fa').addEventListener('change',renderA);
document.getElementById('ta').addEventListener('change',function(e){
  if(e.target.classList.contains('ca-box')){if(e.target.checked)SEL.add(e.target.dataset.p);else SEL.delete(e.target.dataset.p);renderA()}
});
document.getElementById('ahdr').onchange=function(){
  var v=this.checked;afRows().forEach(function(x){if(v)SEL.add(x.path);else SEL.delete(x.path)});renderA();
};
document.getElementById('aall').onclick=function(){afRows().forEach(function(x){SEL.add(x.path)});renderA()};
document.getElementById('anone').onclick=function(){SEL.clear();renderA()};
document.getElementById('aopen').onclick=function(){var p=Array.from(SEL);if(!p.length){toast(T('web.toast_no_sel'));return}if(p.length>12&&!confirm(T('web.confirm_open_many',{n:p.length})))return;openMany(p)};
document.getElementById('aundo').onclick=function(){var p=Array.from(SEL);if(!p.length){toast(T('web.toast_no_sel'));return}undoMany(p)};
document.getElementById('adel').onclick=function(){var p=Array.from(SEL);if(!p.length){toast(T('web.toast_no_sel'));return}trashMany(p)};
document.getElementById('ta').addEventListener('click',function(e){
  var s=e.target.closest('.star-cell');
  if(s){toggleStar(s.dataset.p,this);return}
  var d=e.target.closest('[data-d]');
  if(d&&!e.target.closest('button')){var x=AF.filter(function(y){return y.path===d.dataset.d})[0];if(x){x.local=true;openDetail(x)}return}
  var b=e.target.closest('button');if(!b)return;
  if(b.dataset.d){var x2=AF.filter(function(y){return y.path===b.dataset.d})[0];if(x2){x2.local=true;openDetail(x2)}}
  if(b.dataset.o)post('/api/open',{path:b.dataset.o},function(d){if(!d.ok)toast(d.error||T('web.err_open'))});
  if(b.dataset.r)post('/api/reveal',{path:b.dataset.r},function(d){if(!d.ok)toast(d.error||T('web.err_locate'))});
  if(b.dataset.c){var ta=document.createElement('textarea');ta.value=b.dataset.c;document.body.appendChild(ta);ta.select();document.execCommand('copy');document.body.removeChild(ta);toast(T('web.toast_copied'))}
  if(b.dataset.u)undoMany([b.dataset.u]);
  if(b.dataset.x){if(confirm(T('v2.risk_body')))post('/api/trash/app',{paths:[b.dataset.x],reason:'single'},function(d){if(d.ok){toast(T('web.toast_trashed',{n:d.n}));SEL.delete(b.dataset.x);loadA()}else toast(d.error||T('web.err_fail'))})}
});
var SCANTIMER=null;
function scanOpts(){
  var mr=MR.b;
  return {accounts:[document.getElementById('sel-account').value].filter(Boolean),
    cats:[document.getElementById('sel-cat').value].filter(Boolean),
    month_from:mr.from,
    month_to:mr.to,
    size_min:parseFloat(document.getElementById('sel-smin').value)||0,
    size_max:parseFloat(document.getElementById('sel-smax').value)||0};
}
function setScanUI(st){
  var running=st.running,paused=st.paused;
  document.getElementById('scan').disabled=running;
  document.getElementById('scanpause').disabled=!running;
  document.getElementById('scancancel').disabled=!running;
  document.getElementById('scanpause').textContent=T(paused?'v2.scan_resume':'v2.scan_pause');
  var phase=T('v2.phase_'+(st.phase||'idle'));
  var pct=st.total?Math.round(st.done*100/st.total):0;
  document.getElementById('prog-in').style.width=pct+'%';
  document.getElementById('prog-txt').textContent=phase+' '+st.done+'/'+st.total+(st.errors?' · '+st.errors+' err':'');
  if(!running&&SCANTIMER){clearInterval(SCANTIMER);SCANTIMER=null;
    document.getElementById('scan').textContent=T('v2.scan_start');
    if(st.phase==='done'&&st.files){
      BF=st.files;BSEL=new Set(BF.map(function(x){return x.path}));
      document.getElementById('n3').textContent=BF.length;
      document.getElementById('nbadge').textContent=BF.length;
      renderB();
    }
  }
}
function pollScan(){
  api('/api/scan/status',function(st){
    setScanUI(st);
    if(st.phase==='error'&&st.message){
      toast(st.message);
      if(st.message.indexOf('源目录')>=0||st.message.indexOf('source')>=0){
        document.getElementById('nosrc').style.display='flex';
      }
    }
  });
}
document.getElementById('scan').onclick=function(){
  var btn=this;btn.disabled=true;btn.textContent=T('v2.scan_running');
  post('/api/scan/start',{opts:scanOpts()},function(d){
    if(d.already){toast(T('web.scanning'));return}
    document.getElementById('scanpause').disabled=false;
    document.getElementById('scancancel').disabled=false;
    if(SCANTIMER)clearInterval(SCANTIMER);
    SCANTIMER=setInterval(pollScan,500);pollScan();
  });
};
document.getElementById('scanpause').onclick=function(){
  var paused=this.textContent===T('v2.scan_pause');
  post('/api/scan/pause',{paused:paused},function(){pollScan()});
};
document.getElementById('scancancel').onclick=function(){
  post('/api/scan/cancel',{},function(){pollScan()});
};
function loadSources(){
  api('/api/config',function(d){
    var det=d.detected_sources||[],man=d.source_dirs||[];
    document.getElementById('srclist').innerHTML=man.map(function(p){
      return '<span class="srcchip" title="'+esc(p)+'">'+esc(p)+' <b data-rm="'+esc(p)+'">×</b></span>'}).join('')||'<span class="prog-txt">'+(det.length?esc(det[0]):'—')+'</span>';
  });
  // 账号列表从源目录结构实时枚举，扫描前即可选择
  api('/api/accounts',function(d){
    var sel=document.getElementById('sel-account'),cur=sel.value;
    sel.innerHTML='<option value="">'+esc(T('v2.all_accounts'))+'</option>';
    (d.accounts||[]).forEach(function(a){sel.innerHTML+='<option value="'+esc(a)+'">'+esc(a)+'</option>'});
    sel.value=cur;
  });
}
function loadSenders(){
  api('/api/senders',function(d){
    var sel=document.getElementById('fsender'),cur=sel.value;
    sel.innerHTML='<option value="">'+esc(T('v2.all_senders'))+'</option>';
    (d.values||[]).forEach(function(v){sel.innerHTML+='<option value="'+esc(v)+'">'+esc(v)+'</option>'});
    sel.value=cur;
  });
}
function loadTags(){
  api('/api/tags',function(d){
    var sel=document.getElementById('ftag'),cur=sel.value;
    sel.innerHTML='<option value="">'+esc(T('v2.all_tags'))+'</option>';
    (d.values||[]).forEach(function(v){sel.innerHTML+='<option value="'+esc(v)+'">'+esc(v)+'</option>'});
    sel.value=cur;
  });
}
document.getElementById('nosrc-go').onclick=function(){
  var inp=document.getElementById('newsrc');inp.scrollIntoView({block:'center'});inp.focus();
};
document.getElementById('srcadd').onclick=function(){
  var p=document.getElementById('newsrc').value.trim();if(!p)return;
  post('/api/sources/add',{path:p},function(d){if(d.ok){document.getElementById('newsrc').value='';loadSources()}else toast(d.error||T('web.err_invalid_path'))});
};
document.getElementById('srclist').onclick=function(e){
  var b=e.target.closest('b[data-rm]');if(!b)return;
  post('/api/sources/remove',{path:b.dataset.rm},function(){loadSources()});
};
document.getElementById('tb').addEventListener('change',function(e){
  if(e.target.type==='checkbox'){var x=BF[parseInt(e.target.dataset.i)];if(e.target.checked)BSEL.add(x.path);else BSEL.delete(x.path);document.getElementById('hdr').checked=BF.length>0&&BSEL.size===BF.length;document.getElementById('hdr').indeterminate=BSEL.size>0&&BSEL.size<BF.length}
});
document.getElementById('tb').addEventListener('click',function(e){
  var s=e.target.closest('.star-cell');
  if(s){toggleStar(s.dataset.p,this);return}
  var d=e.target.closest('[data-d]');
  if(d){var x=BF.filter(function(y){return y.path===d.dataset.d})[0];if(x){x.local=false;openDetail(x)}}
});
document.getElementById('all').onclick=function(){BF.forEach(function(x){BSEL.add(x.path)});renderB()};
document.getElementById('none').onclick=function(){BSEL.clear();renderB()};
document.getElementById('hdr').onchange=function(){var v=this.checked;BF.forEach(function(x){if(v)BSEL.add(x.path);else BSEL.delete(x.path)});renderB()};
document.getElementById('apply').onclick=function(){
  var sel=BF.filter(function(x){return BSEL.has(x.path)});
  if(!sel.length){toast(T('web.toast_no_sel'));return}
  if(!confirm(T('web.confirm_apply',{n:sel.length})))return;
  var btn=this;btn.disabled=true;btn.textContent=T('web.applying');
  post('/api/apply',{paths:sel.map(function(x){return x.path})},function(d){btn.disabled=false;btn.textContent=T('web.apply');toast(T('web.toast_apply',{copied:d.copied,skipped:d.skipped}));loadA();document.getElementById('scan').click()});
};
document.addEventListener('keydown',function(e){if(e.key==='/'&&document.activeElement.tagName!=='INPUT'){e.preventDefault();document.getElementById('qa').focus();document.querySelector('.tab[data-t=a]').click()}else if(e.key==='Escape'){document.getElementById('qa').value='';renderA();document.activeElement.blur()}});
// ---- 归类目录设置与迁移 ----
var SETDEST=null;
function openSet(){var m=document.getElementById('setmask');m.classList.add('on');document.getElementById('newdest').value=DEST;document.getElementById('setpv').textContent=T('web.preview_ph');document.getElementById('setapply').disabled=true;SETDEST=null;document.getElementById('newdest').focus()}
function closeSet(){document.getElementById('setmask').classList.remove('on')}
document.getElementById('pathbtn').onclick=openSet;
document.getElementById('setcancel').onclick=closeSet;
document.getElementById('setmask').onclick=function(e){if(e.target===this)closeSet()};
document.getElementById('newdest').addEventListener('input',function(){document.getElementById('setapply').disabled=true;SETDEST=null});
document.getElementById('setpreview').onclick=function(){
  var v=document.getElementById('newdest').value;
  post('/api/config',{dest:v,preview:true},function(d){
    if(!d.ok){document.getElementById('setpv').textContent=d.error||T('web.err_invalid_path');document.getElementById('setapply').disabled=true;SETDEST=null;return}
    SETDEST=d.dest;
    document.getElementById('setpv').innerHTML=esc(T('web.preview_to'))+'<b>'+esc(d.dest)+'</b><br>'+T('web.preview_count',{n:d.files,size:fmt(d.total_bytes)})+(d.target_exists?'<br><span style="color:#e60012">'+esc(T('web.preview_exists'))+'</span>':'');
    document.getElementById('setapply').disabled=!d.files&&!d.target_exists;
  });
};
document.getElementById('setapply').onclick=function(){
  if(!SETDEST)return;
  if(!confirm(T('web.confirm_migrate',{dest:SETDEST})))return;
  var btn=this;btn.disabled=true;btn.textContent=T('web.migrating');
  post('/api/config',{dest:SETDEST},function(d){
    btn.disabled=false;btn.textContent=T('web.migrate_apply');
    if(!d.ok){toast(T('web.migrate_fail',{err:d.errors&&d.errors[0]||T('web.err_unknown')}));return}
    toast(T('web.toast_migrated',{moved:d.moved,skipped:d.skipped}));
    closeSet();
    location.reload();
  });
};
// ---- 已整理：大小/月份筛选 ----
function afRows(){var q=document.getElementById('qa').value.trim().toLowerCase(),f=document.getElementById('fa').value,
  snd=document.getElementById('fsender').value,tag=document.getElementById('ftag').value,
  onlyStar=document.getElementById('fstar').classList.contains('on'),
  smin=parseFloat(document.getElementById('fsmin').value)||0,smax=parseFloat(document.getElementById('fsmax').value)||0,
  mfrom=MR.a.from,mto=MR.a.to;
  return AF.filter(function(x){
    if(q&&x.rel.toLowerCase().indexOf(q)<0)return false;
    if(f&&x.cat!==f)return false;
    if(snd&&(x.sender||'')!==snd)return false;
    if(tag&&(x.tags||[]).indexOf(tag)<0)return false;
    if(onlyStar&&!isStar(x.path))return false;
    if(smin&&x.size<smin*1048576)return false;
    if(smax&&x.size>smax*1048576)return false;
    var m='';var mm=x.rel.match(/20\d{2}-\d{2}/);if(mm)m=mm[0];
    if(mfrom&&(!m||m<mfrom))return false;
    if(mto&&(!m||m>mto))return false;
    return true;
  });
}
document.getElementById('fsender').addEventListener('change',renderA);
document.getElementById('ftag').addEventListener('change',renderA);
document.getElementById('fstar').onclick=function(){this.classList.toggle('on');PAGE.a=1;renderA()};
document.getElementById('fsmin').addEventListener('input',renderA);
document.getElementById('fsmax').addEventListener('input',renderA);
document.getElementById('fclear').onclick=function(){
  ['qa','fa','fsender','ftag','fsmin','fsmax'].forEach(function(id){document.getElementById(id).value=''});
  document.getElementById('fstar').classList.remove('on');
  MR.a={from:'',to:''};mrRefreshLabels();
  PAGE.a=1;renderA();
};

// ---- 详情 / 预览 ----
var DETPATH=null,STARRED=JSON.parse(localStorage.getItem('wdm_stars')||'[]');
function saveStars(){localStorage.setItem('wdm_stars',JSON.stringify(STARRED))}
function isStar(p){return STARRED.indexOf(p)>=0}
function toggleStar(p){
  var i=STARRED.indexOf(p);if(i>=0)STARRED.splice(i,1);else STARRED.push(p);
  saveStars();track('star',{n:1});renderA();renderB();
  if(DETPATH===p)document.getElementById('detstar').textContent=T(isStar(p)?'v2.unstar':'v2.star');
}
function previewHTML(p,name){
  var ext=(name.split('.').pop()||'').toLowerCase(),u='/api/preview?path='+encodeURIComponent(p);
  if(['png','jpg','jpeg','gif','bmp','webp','svg'].indexOf(ext)>=0)return '<img src="'+u+'" alt="preview">';
  if(ext==='pdf')return '<embed src="'+u+'" type="application/pdf">';
  if(['mp4','webm','ogg','mov','m4v'].indexOf(ext)>=0)return '<video src="'+u+'" controls></video>';
  return '<div class="hint">'+esc(T('v2.preview_none'))+'</div>';
}
function openDetail(x){
  DETPATH=x.path;
  document.getElementById('det-name').textContent=x.name;
  var m='';var mm=(x.rel||x.path||'').match(/20\d{2}-\d{2}/);if(mm)m=mm[0];
  document.getElementById('det-body').innerHTML=
    '<div class="kv"><b>'+esc(T('v2.path'))+'</b><span style="word-break:break-all">'+esc(x.path)+'</span></div>'+
    '<div class="kv"><b>'+esc(T('v2.size'))+'</b><span>'+fmt(x.size)+'</span></div>'+
    '<div class="kv"><b>'+esc(T('v2.mtime'))+'</b><span>'+fmtTime(x.mtime)+'</span></div>'+
    '<div class="kv"><b>'+esc(T('v2.local_exists'))+'</b><span>'+esc(T(x.local?'v2.local_exists':'v2.local_new'))+'</span></div>'+
    '<div class="kv sender-edit"><b>'+esc(T('v2.sender'))+'</b><span><input id="detsender" class="mini" maxlength="60" value="'+esc(x.sender||'')+'" placeholder="'+esc(T('v2.sender_ph'))+'" style="width:180px"><button id="detsendsave">'+esc(T('v2.sender_save'))+'</button> <span class="hint" id="detsendhint">'+esc(T('v2.sender_hint'))+'</span></span></div>'+
    '<div id="detclue">'+clueHTML(x.clue)+'</div>'+
    '<div class="kv tags-edit"><b>'+esc(T('v2.tags'))+'</b><span><input id="dettags" class="mini" maxlength="120" value="'+esc((x.tags||[]).join(', '))+'" placeholder="'+esc(T('v2.tags_ph'))+'" style="width:220px"><button id="dettagssave">'+esc(T('v2.tags_save'))+'</button> <span class="hint">'+esc(T('v2.tags_hint'))+'</span></span></div>'+
    '<div class="kv export-row"><b>'+esc(T('v2.export'))+'</b><span>'+esc(T('v2.export_hint'))+' <button id="detexport">'+esc(T('v2.export_btn'))+'</button></span></div>'+
    '<div class="pvbox">'+previewHTML(x.path,x.name)+'</div>';
  document.getElementById('detstar').textContent=T(isStar(x.path)?'v2.unstar':'v2.star');
  document.getElementById('detailmask').classList.add('on');
  if(x.clue){renderDetClue(x.clue)}
  else if(DETPATH){var dp=DETPATH;api('/api/clue?path='+encodeURIComponent(dp),function(d){if(d.ok&&DETPATH===dp)renderDetClue(d.clue)})}
}
function renderDetClue(c){var el=document.getElementById('detclue');if(el)el.innerHTML=clueHTML(c)}
function closeDetail(){document.getElementById('detailmask').classList.remove('on');DETPATH=null}
document.getElementById('detclose').onclick=closeDetail;
document.getElementById('detailmask').onclick=function(e){if(e.target===this)closeDetail()};
document.getElementById('detopen').onclick=function(){if(DETPATH)post('/api/open',{path:DETPATH},function(d){if(!d.ok)toast(d.error||T('web.err_open'))})};
document.getElementById('detlocate').onclick=function(){if(DETPATH)post('/api/reveal',{path:DETPATH},function(d){if(!d.ok)toast(d.error||T('web.err_locate'))})};
document.getElementById('detailmask').addEventListener('click',function(e){
  if(!DETPATH)return;
  if(e.target.closest('#detsendsave')){
    var v=document.getElementById('detsender').value.trim();
    post('/api/sender/set',{path:DETPATH,sender:v},function(d){
      if(!d.ok){toast(d.error||T('web.err_fail'));return}
      var shown=v||(d.auto||'');
      AF.forEach(function(x){if(x.path===DETPATH)x.sender=shown});
      BF.forEach(function(x){if(x.path===DETPATH)x.sender=shown});
      toast(T('v2.sender_saved'));
      renderA();renderB();loadSenders();
      if(d.clue)renderDetClue(d.clue);
      if(!v)document.getElementById('detsender').value=d.auto||'';
    });
  }
  if(e.target.closest('#dettagssave')){
    var tv=document.getElementById('dettags').value;
    post('/api/tag/set',{path:DETPATH,tags:tv},function(d){
      if(!d.ok){toast(d.error||T('web.err_fail'));return}
      var tags=d.tags||[];
      AF.forEach(function(x){if(x.path===DETPATH)x.tags=tags});
      BF.forEach(function(x){if(x.path===DETPATH)x.tags=tags});
      toast(T('v2.tags_saved'));renderA();renderB();loadTags();
    });
  }
  if(e.target.closest('#detexport'))openExport(DETPATH);
});
document.getElementById('detstar').onclick=function(){if(DETPATH)toggleStar(DETPATH)};
document.getElementById('dettrash').onclick=function(){if(!DETPATH)return;var p=DETPATH;closeDetail();trashMany([p])};
// 详情按钮注入 renderA
function detailButtons(x){return '<button data-d="'+esc(x.path)+'">'+esc(T('v2.detail'))+'</button>'}

// ---- 另存到本地（MVP 单文件）----
var EXPPATH=null;
function expPreview(){
  if(!EXPPATH)return;
  var tpl=document.getElementById('exptpl').value;
  var f=AF.concat(BF).filter(function(x){return x.path===EXPPATH})[0];
  var name=EXPPATH.split(/[\\/]/).pop();
  var sender=(f&&f.sender)||'';
  var mt=f&&f.mtime?f.mtime:(Date.now()/1000);
  var d=new Date(mt*1000),ds=''+d.getFullYear()+('0'+(d.getMonth()+1)).slice(-2)+('0'+d.getDate()).slice(-2);
  var stem=name.replace(/\.[^.]+$/,''),ext=(name.match(/\.[^.]+$/)||[''])[0];
  var out=tpl.replace('[日期]',ds).replace('[发送人]',sender).replace('[原名去扩展]',stem).replace('[原名]',name);
  out=out.replace(/[-_—]{2,}/g,'-').replace(/^[-_—]+|[-_—]+$/g,'');
  if(ext&&out.toLowerCase().slice(-ext.length)!==ext.toLowerCase())out+=ext;
  document.getElementById('exppv').textContent=T('v2.export_preview')+' '+out;
}
function openExport(p){
  EXPPATH=p;
  document.getElementById('expdest').value='';
  document.getElementById('exptpl').value='[日期]-[发送人]-[原名]';
  expPreview();
  document.getElementById('exportmask').classList.add('on');
}
function closeExport(){document.getElementById('exportmask').classList.remove('on');EXPPATH=null}
document.getElementById('expcancel').onclick=closeExport;
document.getElementById('exportmask').onclick=function(e){if(e.target===this)closeExport()};
document.getElementById('exptpl').addEventListener('change',expPreview);
document.getElementById('expgo').onclick=function(){
  if(!EXPPATH)return;
  var btn=this;btn.disabled=true;
  post('/api/export',{paths:[EXPPATH],dest:document.getElementById('expdest').value.trim(),template:document.getElementById('exptpl').value},function(d){
    btn.disabled=false;
    if(!d.ok){toast(d.error||T('web.err_fail'));return}
    toast(T('v2.export_done',{n:d.exported.length}));
    closeExport();loadA();loadDash();
  });
};

// ---- 手动选择性备份（P2）----
var BAKLIST=null,BAKPATHS=[],BAKDETAIL=null;
function renderBackup(){
  var tb=document.getElementById('baklist'),empty=document.getElementById('bakempty');
  if(!tb)return;
  var items=(BAKLIST&&BAKLIST.items)||[];
  tb.innerHTML=items.map(function(x){
    var stat=esc(T('v2.backup_fcount',{n:x.count||0}))+' · '+(x.failed&&x.failed.length?'<span class="lv lv-risk">'+esc(T('v2.backup_partial',{n:x.failed.length}))+'</span>':'');
    var loc=(x.task_dir||x.dest||'').split(/[\\/]/).pop();
    return '<tr><td class="mut">'+esc(x.time||'')+'</td><td>'+stat+'</td><td class="mut num">'+fmt(x.bytes||0)+'</td><td class="mut">'+esc(x.template||T('v2.tpl_o'))+'</td>'+
      '<td class="mut" title="'+esc(x.dest||'')+'">'+esc(loc)+'</td>'+
      '<td class="act"><button data-bd="'+esc(x.id)+'">'+esc(T('v2.backup_detail'))+'</button><button data-br="'+esc(x.id)+'">'+esc(T('v2.backup_restore'))+'</button><button data-bx="'+esc(x.id)+'">'+esc(T('v2.backup_delete'))+'</button></td></tr>';
  }).join('');
  empty.style.display=items.length?'none':'block';
  document.getElementById('bakstat').textContent=T('v2.backup_count',{n:items.length});
}
function loadBackup(){api('/api/backup/list',function(d){BAKLIST=d;renderBackup()})}
function openBakModal(paths){
  BAKPATHS=paths.slice(0,500);
  if(!BAKPATHS.length){toast(T('web.toast_no_sel'));return}
  document.getElementById('bakdestinput').value='';
  document.getElementById('baktpl').value='[日期]-[原名]';
  document.getElementById('bakrel').checked=false;
  document.getElementById('bakhint').textContent=T('v2.backup_hint',{n:BAKPATHS.length});
  document.getElementById('bakpv').textContent=T('v2.backup_pv',{n:BAKPATHS.length});
  document.getElementById('bakmask').classList.add('on');
}
function closeBakModal(){document.getElementById('bakmask').classList.remove('on');BAKPATHS=[]}
document.getElementById('bakcancel').onclick=closeBakModal;
document.getElementById('bakmask').onclick=function(e){if(e.target===this)closeBakModal()};
document.getElementById('abak').onclick=function(){openBakModal(Array.from(SEL))};
document.getElementById('bakcatgo').onclick=function(){
  var cat=document.getElementById('bakcat').value;
  var rows=cat?AF.filter(function(x){return x.cat===cat}):AF;
  openBakModal(rows.map(function(x){return x.path}));
};
document.getElementById('bakgo').onclick=function(){
  if(!BAKPATHS.length)return;
  var btn=this;btn.disabled=true;
  post('/api/backup/create',{paths:BAKPATHS,dest:document.getElementById('bakdestinput').value.trim(),
    template:document.getElementById('baktpl').value,keep_rel:document.getElementById('bakrel').checked},function(d){
    btn.disabled=false;
    if(!d.ok){toast(d.error||T('web.err_fail'));return}
    toast(T('v2.backup_done',{n:d.n}));
    closeBakModal();loadBackup();loadA();loadDash();
  });
};
document.getElementById('bakload').onclick=loadBackup;
function openBakDetail(bid){
  api('/api/backup/detail?id='+encodeURIComponent(bid),function(d){
    var files=d.files||[];
    BAKDETAIL=bid;
    document.getElementById('bakdet-name').textContent=T('v2.backup_detail')+' · '+(d.time||'');
    document.getElementById('bakdet-body').innerHTML=files.map(function(f){
      return '<div class="kv"><b>'+esc(f.name)+'</b><span class="mut">'+fmt(f.size)+(f.sender?' · '+esc(f.sender):'')+(f.exists?'':' · '+esc(T('v2.src_missing')))+'</span></div>';
    }).join('')||'<div class="hint">'+esc(T('v2.backup_empty'))+'</div>';
    document.getElementById('bakdetailmask').classList.add('on');
  });
}
function closeBakDetail(){document.getElementById('bakdetailmask').classList.remove('on');BAKDETAIL=null}
document.getElementById('bakdetclose').onclick=closeBakDetail;
document.getElementById('bakdetailmask').onclick=function(e){if(e.target===this)closeBakDetail()};
document.getElementById('bakdetrestore').onclick=function(){
  if(!BAKDETAIL)return;
  if(!confirm(T('v2.backup_restore_confirm')))return;
  var btn=this;btn.disabled=true;
  post('/api/backup/restore',{id:BAKDETAIL},function(d){
    btn.disabled=false;
    if(!d.ok){toast(d.error||T('web.err_fail'));return}
    toast(T('v2.backup_restored',{n:d.n}));closeBakDetail();loadBackup();
  });
};
document.getElementById('baklist').addEventListener('click',function(e){
  var d=e.target.closest('[data-bd]'),r=e.target.closest('[data-br]'),x=e.target.closest('[data-bx]');
  if(d){openBakDetail(d.dataset.bd);return}
  if(r){
    if(!confirm(T('v2.backup_restore_confirm')))return;
    post('/api/backup/restore',{id:r.dataset.br},function(d2){
      if(!d2.ok){toast(d2.error||T('web.err_fail'));return}
      toast(T('v2.backup_restored',{n:d2.n}));loadBackup();
    });
    return;
  }
  if(x){
    if(!confirm(T('v2.backup_delete_confirm')))return;
    post('/api/backup/delete',{id:x.dataset.bx},function(d2){
      if(!d2.ok){toast(d2.error||T('web.err_fail'));return}
      toast(T('v2.backup_deleted'));loadBackup();
    });
  }
});

// ---- v2.8 打包分享（ZIP，便于发送）----
var SHAREPATHS=[];
function openShareModal(paths){
  var total=paths.length;
  SHAREPATHS=paths.slice(0,500);
  if(!SHAREPATHS.length){toast(T('web.toast_no_sel'));return}
  document.getElementById('sharedestinput').value='';
  document.getElementById('sharenameinput').value='';
  document.getElementById('sharetpl').value='[日期]-[原名]';
  document.getElementById('sharepwd').value='';
  document.getElementById('sharepwd2').value='';
  document.getElementById('sharerel').checked=false;
  var hint=T('v2.share_hint',{n:SHAREPATHS.length});
  if(total>SHAREPATHS.length)hint+=' '+T('v2.share_truncated',{total:total,n:SHAREPATHS.length});
  document.getElementById('sharehint').textContent=hint;
  document.getElementById('sharepv').textContent=T('v2.share_pv',{n:SHAREPATHS.length});
  document.getElementById('sharemask').classList.add('on');
}
function closeShareModal(){document.getElementById('sharemask').classList.remove('on');SHAREPATHS=[]}
document.getElementById('sharecancel').onclick=closeShareModal;
document.getElementById('sharemask').onclick=function(e){if(e.target===this)closeShareModal()};
document.getElementById('ashare').onclick=function(){openShareModal(Array.from(SEL))};
document.getElementById('sharecatgo').onclick=function(){
  var cat=document.getElementById('bakcat').value;
  var rows=cat?AF.filter(function(x){return x.cat===cat}):AF;
  if(!rows.length){toast(T('v2.share_empty_cat'));return}
  openShareModal(rows.map(function(x){return x.path}));
};
document.getElementById('shareopendir').onclick=function(){
  post('/api/share/opendir',{},function(d){if(!d.ok)toast(d.error||T('web.err_fail'))});
};
document.getElementById('sharego').onclick=function(){
  if(!SHAREPATHS.length)return;
  var pwd=document.getElementById('sharepwd').value;
  var pwd2=document.getElementById('sharepwd2').value;
  if(pwd&&pwd.length<6){toast(T('v2.share_pwd_weak'));return}
  if(pwd!==pwd2){toast(T('v2.share_pwd_mismatch'));return}
  var btn=this,label=btn.textContent;
  btn.disabled=true;btn.textContent=T('v2.share_working');
  function done(){btn.disabled=false;btn.textContent=label}
  post('/api/share/zip',{paths:SHAREPATHS,dest:document.getElementById('sharedestinput').value.trim(),
    name:document.getElementById('sharenameinput').value.trim(),
    template:document.getElementById('sharetpl').value,
    keep_rel:document.getElementById('sharerel').checked,
    password:pwd},function(d){
    done();
    if(!d.ok){toast(d.warning_code==='need_pyzipper'?T('v2.share_nopwd'):(d.error||T('web.err_fail')));return}
    closeShareModal();
    toast(T('v2.share_done',{n:d.n}));
    loadShareHist();
    if(confirm(T('v2.share_locate_q')))post('/api/reveal',{path:d.path},function(z){
      if(!z.ok)toast(z.error||T('web.err_locate'));
    });
  },done);
};
// 分享记录 / 清理：列出默认分享目录与历史中的 ZIP，支持定位与删除（移入回收站）
var SHARELIST=[];
function renderShareHist(){
  var tb=document.getElementById('sharelist'),empty=document.getElementById('shareempty');
  if(!tb)return;
  var items=SHARELIST||[];
  tb.innerHTML=items.map(function(x,i){
    var enc=x.encrypted===true?T('v2.share_enc_yes'):(x.encrypted===false?T('v2.share_enc_no'):'—');
    var n=(typeof x.n==='number')?x.n:'—';
    var loc=(x.dest||'').split(/[\\/]/).pop()||x.dest||'';
    return '<tr><td class="mut">'+esc(x.time||'')+'</td><td class="name" title="'+esc(x.path)+'">'+esc(x.name)+'</td>'+
      '<td class="mut num">'+esc(String(n))+'</td><td class="mut num">'+fmt(x.bytes||0)+'</td><td class="mut">'+esc(enc)+'</td>'+
      '<td class="mut" title="'+esc(x.dest||'')+'">'+esc(loc)+'</td>'+
      '<td class="act"><button data-so="'+i+'">'+esc(T('v2.share_locate'))+'</button> <button data-sx="'+i+'">'+esc(T('v2.share_delete'))+'</button></td></tr>';
  }).join('');
  empty.style.display=items.length?'none':'block';
  document.getElementById('sharestat').textContent=items.length?T('v2.share_count',{n:items.length}):'';
}
function loadShareHist(){api('/api/share/list',function(d){SHARELIST=d.items||[];renderShareHist()})}
document.getElementById('sharehistload').onclick=loadShareHist;
document.getElementById('sharelist').addEventListener('click',function(e){
  var items=SHARELIST||[];
  var o=e.target.closest('[data-so]'),x=e.target.closest('[data-sx]');
  if(o){var it=items[+o.dataset.so];if(it)post('/api/reveal',{path:it.path},function(z){if(!z.ok)toast(z.error||T('web.err_locate'))});return}
  if(x){
    var it2=items[+x.dataset.sx];if(!it2)return;
    if(!confirm(T('v2.share_delete_confirm',{name:it2.name})))return;
    post('/api/share/delete',{path:it2.path},function(d){
      if(!d.ok){toast(d.error||T('web.err_fail'));return}
      toast(T('v2.share_deleted'));loadShareHist();
    });
  }
});

// ---- 自动归档规则（按人/群、类型、时间）----
var RULELIST=[],RULEEDIT=null,RULEPREVID='';
function ruleCatsBox(sel){
  var keys=['documents','images','archives','videos','audio','others'],sels=Array.isArray(sel)?sel:[];
  document.getElementById('rulecats').innerHTML=keys.map(function(k){
    return '<label class="chk"><input type="checkbox" data-cat="'+k+'"'+(sels.indexOf(k)>=0?' checked':'')+'> <span>'+esc(T('cat.'+k))+'</span></label>';
  }).join('');
}
function openRuleModal(r){
  RULEEDIT=r?r.id:null;
  document.getElementById('rulemtitle').textContent=T(r?'v2.rule_edit':'v2.rule_new');
  document.getElementById('rulename').value=r?(r.name||''):'';
  document.getElementById('rulesender').value=r?(r.sender||''):'';
  document.getElementById('rulekw').value=r?(r.keyword||''):'';
  ruleCatsBox(r?(r.cats||[]):[]);
  document.getElementById('rulemf').value=r?(r.month_from||''):'';
  document.getElementById('rulemt').value=r?(r.month_to||''):'';
  document.getElementById('ruledays').value=r?(r.days||0):0;
  document.getElementById('rulesub').value=r?(r.subdir||''):'';
  document.getElementById('ruletpl').value=(r&&r.template)?r.template:'[日期]-[原名]';
  document.getElementById('ruletag').value=r?(r.tag||''):'';
  document.getElementById('ruleenabled').checked=r?!!r.enabled:true;
  document.getElementById('ruleauto').checked=r?!!r.auto:false;
  document.getElementById('rulepv').textContent='';
  document.getElementById('rulemask').classList.add('on');
}
function closeRuleModal(){document.getElementById('rulemask').classList.remove('on');RULEEDIT=null}
function ruleForm(){
  var cats=[];
  document.querySelectorAll('#rulecats input[data-cat]').forEach(function(el){if(el.checked)cats.push(el.dataset.cat)});
  return {id:RULEEDIT||'',name:document.getElementById('rulename').value.trim(),
    sender:document.getElementById('rulesender').value.trim(),
    keyword:document.getElementById('rulekw').value.trim(),cats:cats,
    month_from:document.getElementById('rulemf').value.trim(),
    month_to:document.getElementById('rulemt').value.trim(),
    days:parseInt(document.getElementById('ruledays').value,10)||0,
    subdir:document.getElementById('rulesub').value.trim(),
    template:document.getElementById('ruletpl').value,
    tag:document.getElementById('ruletag').value.trim(),
    enabled:document.getElementById('ruleenabled').checked,
    auto:document.getElementById('ruleauto').checked};
}
function ruleCond(r){
  var a=[];
  if(r.sender)a.push(T('v2.rule_sender')+':'+r.sender);
  if(r.keyword)a.push(T('v2.rule_kw')+':'+r.keyword);
  if(r.cats&&r.cats.length)a.push(r.cats.map(function(c){return T('cat.'+c)}).join('/'));
  if(r.month_from||r.month_to)a.push((r.month_from||'…')+'~'+(r.month_to||'…'));
  if(r.days)a.push(T('v2.rule_days')+':'+r.days);
  return a.length?a.join(' · '):T('v2.rule_cond_any');
}
function renderRules(){
  var tb=document.getElementById('rulelist'),empty=document.getElementById('ruleempty');
  if(!tb)return;
  var items=RULELIST||[];
  tb.innerHTML=items.map(function(r){
    return '<tr><td><b>'+esc(r.name)+'</b><br><span class="mut">'+esc(T(r.enabled?'v2.rule_on':'v2.rule_off'))+'</span></td>'
      +'<td class="mut">'+esc(ruleCond(r))+'</td>'
      +'<td class="mut" title="'+esc(r.subdir||DEST)+'">'+esc(r.subdir||T('v2.rule_root'))+'</td>'
      +'<td>'+esc(T(r.auto?'v2.rule_yes':'v2.rule_no'))+'</td>'
      +'<td class="act"><button data-re="'+esc(r.id)+'">'+esc(T('v2.rule_preview'))+'</button>'
      +'<button data-rr="'+esc(r.id)+'">'+esc(T('v2.rule_run'))+'</button>'
      +'<button data-ro="'+esc(r.id)+'">'+esc(T('v2.rule_edit'))+'</button>'
      +'<button data-rd="'+esc(r.id)+'">'+esc(T('v2.backup_delete'))+'</button></td></tr>';
  }).join('');
  empty.style.display=items.length?'none':'block';
  document.getElementById('rulestat').textContent=T('v2.rule_count',{n:items.length});
  var rd=document.getElementById('ruledest');if(rd)rd.textContent=DEST;
}
function loadRules(){api('/api/rules/list',function(d){RULELIST=d.items||[];renderRules()})}
function showRulePreview(d,name){
  RULEPREVID=(d.rules&&d.rules[0]&&d.rules[0].id)||'';
  document.getElementById('ruleprev-name').textContent=name+' · '+T('v2.rule_preview');
  var items=d.items||[];
  document.getElementById('ruleprev-body').innerHTML=items.map(function(x){
    return '<div class="kv"><b>'+esc(x.name)+'</b><span class="mut">'+fmt(x.size)
      +(x.sender?' · '+esc(x.sender):'')+' · '+esc(x.subdir||T('v2.rule_root'))+'</span></div>';
  }).join('')||'<div class="hint">'+esc(T('v2.rule_no_match'))+'</div>';
  if(d.truncated)document.getElementById('ruleprev-body').innerHTML+='<div class="hint">'+esc(T('v2.rule_truncated'))+'</div>';
  document.getElementById('ruleprevgo').style.display=RULEPREVID?'':'none';
  document.getElementById('ruleprevmask').classList.add('on');
}
function runRules(ids,btn){
  if(btn)btn.disabled=true;
  post('/api/rules/apply',{ids:ids||[]},function(d){
    if(btn)btn.disabled=false;
    if(!d.ok){toast((d.failed&&d.failed.length)?T('v2.rule_partial',{n:d.n,f:d.failed.length}):T('web.err_fail'));loadRules();return}
    toast(T('v2.rule_done',{n:d.n,skip:d.skipped}));loadRules();loadA();loadDash();
  });
}
document.getElementById('ruleadd').onclick=function(){openRuleModal(null)};
document.getElementById('rulecancel').onclick=closeRuleModal;
document.getElementById('rulemask').onclick=function(e){if(e.target===this)closeRuleModal()};
document.getElementById('ruleload').onclick=loadRules;
document.getElementById('rulesave').onclick=function(){
  var btn=this;btn.disabled=true;
  post('/api/rules/save',ruleForm(),function(d){
    btn.disabled=false;
    if(!d.ok){toast(T('web.err_fail'));return}
    toast(T('v2.rule_saved'));closeRuleModal();loadRules();
  });
};
document.getElementById('rulepreview').onclick=function(){
  var btn=this;btn.disabled=true;
  post('/api/rules/preview',ruleForm(),function(d){
    btn.disabled=false;
    showRulePreview(d,document.getElementById('rulename').value.trim()||T('v2.rule_new'));
  });
};
document.getElementById('ruleprevclose').onclick=function(){document.getElementById('ruleprevmask').classList.remove('on')};
document.getElementById('ruleprevmask').onclick=function(e){if(e.target===this)this.classList.remove('on')};
document.getElementById('ruleprevgo').onclick=function(){
  if(!RULEPREVID)return;
  var id=RULEPREVID;document.getElementById('ruleprevmask').classList.remove('on');runRules([id],this);
};
document.getElementById('ruleapplyall').onclick=function(){runRules(null,this)};
document.getElementById('rulelist').addEventListener('click',function(e){
  var p=e.target.closest('[data-re]'),r=e.target.closest('[data-rr]'),o=e.target.closest('[data-ro]'),d=e.target.closest('[data-rd]');
  if(p){
    var id=p.dataset.re;
    api('/api/rules/preview?id='+encodeURIComponent(id),function(d2){
      var r0=(RULELIST||[]).filter(function(x){return x.id===id})[0];
      showRulePreview(d2,r0?r0.name:T('v2.rule_new'));
    });return;
  }
  if(r){runRules([r.dataset.rr],r);return}
  if(o){
    var r0=(RULELIST||[]).filter(function(x){return x.id===o.dataset.ro})[0];
    if(r0)openRuleModal(r0);return;
  }
  if(d){
    if(!confirm(T('v2.rule_delete_confirm')))return;
    post('/api/rules/delete',{id:d.dataset.rd},function(x){
      if(!x.ok){toast(T('web.err_fail'));return}
      toast(T('v2.rule_deleted'));loadRules();
    });
  }
});

// ---- v2.12 归属别名映射与可解释线索 ----
var ALIASLIST=[],ALIASEDIT=null;
function clueLine(e){
  if(e.kind==='manual')return T('v2.clue_ev_manual',{v:e.value});
  if(e.kind==='alias_contact')return T('v2.clue_ev_alias_contact',{v:e.value,t:e.term||''});
  if(e.kind==='alias_project')return T('v2.clue_ev_alias_project',{v:e.value,t:e.term||''});
  if(e.kind==='filename')return T('v2.clue_ev_filename',{v:e.value});
  if(e.kind==='conflict')return T('v2.clue_ev_conflict');
  return T('v2.clue_ev_unknown');
}
function clueTitle(c){
  if(!c)return T('v2.sender_hint');
  var parts=[T('v2.clue_conf',{n:c.confidence||0})];
  (c.evidence||[]).forEach(function(e){parts.push(clueLine(e))});
  if(c.project)parts.push(T('v2.clue_project',{v:c.project}));
  return parts.join('\n');
}
function clueHTML(c){
  if(!c)return '';
  var n=c.confidence||0,cc=n>=80?'t-documents':(n>=50?'t-images':'t-videos');
  return '<div class="kv"><b>'+esc(T('v2.clue_title'))+'</b><span>'+
    '<span class="tag '+cc+'">'+esc(T('v2.clue_conf',{n:n}))+'</span> '+
    (c.project?esc(T('v2.clue_project',{v:c.project}))+' ':'')+
    (c.ambiguous?'<span class="tag t-videos">'+esc(T('v2.clue_ambiguous'))+'</span>':'')+
    '</span></div><div class="kv"><b>'+esc(T('v2.clue_evidence'))+'</b><span>'+
    (c.evidence||[]).map(function(e){return esc(clueLine(e))}).join(' · ')+'</span></div>';
}
function loadAliases(){
  api('/api/aliases',function(d){ALIASLIST=d.groups||[];renderAliases()});
}
function renderAliases(){
  document.getElementById('aliasempty').style.display=ALIASLIST.length?'none':'';
  document.getElementById('aliasstat').textContent=ALIASLIST.length?T('v2.alias_count',{n:ALIASLIST.length}):'';
  document.getElementById('aliastb').innerHTML=ALIASLIST.map(function(g){
    return '<tr><td>'+esc(T(g.kind==='project'?'v2.alias_kind_project':'v2.alias_kind_contact'))+'</td>'+
      '<td>'+esc(g.canonical)+'</td><td>'+esc((g.aliases||[]).join(', ')||'—')+'</td>'+
      '<td>'+esc(g.project||'—')+'</td>'+
      '<td class="act"><button data-ae="'+esc(g.id)+'">'+esc(T('v2.alias_edit'))+'</button>'+
      '<button data-ad="'+esc(g.id)+'">'+esc(T('web.act_del'))+'</button></td></tr>';
  }).join('');
}
function aliasKindToggle(){
  document.getElementById('aliasprojrow').style.display=
    document.getElementById('aliaskind').value==='contact'?'':'none';
}
function openAliasModal(g){
  ALIASEDIT=g?g.id:null;
  document.getElementById('aliasmtitle').textContent=T(g?'v2.alias_edit':'v2.alias_new');
  document.getElementById('aliaskind').value=(g&&g.kind==='project')?'project':'contact';
  document.getElementById('aliascanonical').value=g?(g.canonical||''):'';
  document.getElementById('aliasterms').value=g?((g.aliases||[]).join(', ')):'';
  document.getElementById('aliasproject').value=g?(g.project||''):'';
  document.getElementById('aliasnote').value=g?(g.note||''):'';
  aliasKindToggle();
  document.getElementById('aliasmask').classList.add('on');
}
function closeAliasModal(){document.getElementById('aliasmask').classList.remove('on');ALIASEDIT=null}
function aliasForm(){
  return {id:ALIASEDIT||'',
    kind:document.getElementById('aliaskind').value,
    canonical:document.getElementById('aliascanonical').value.trim(),
    aliases:document.getElementById('aliasterms').value,
    project:document.getElementById('aliasproject').value.trim(),
    note:document.getElementById('aliasnote').value.trim()};
}
function afterAliasChange(){
  closeAliasModal();loadAliases();loadA();loadB();loadSenders();
  if(typeof renderRules==='function')renderRules();
}
document.getElementById('aliasadd').onclick=function(){openAliasModal(null)};
document.getElementById('aliasload').onclick=loadAliases;
document.getElementById('aliaskind').onchange=aliasKindToggle;
document.getElementById('aliascancel').onclick=closeAliasModal;
document.getElementById('aliasmask').onclick=function(e){if(e.target===this)closeAliasModal()};
document.getElementById('aliassave').onclick=function(){
  var raw=aliasForm();
  if(!raw.canonical){toast(T('v2.alias_canon_req'));return}
  var groups=ALIASLIST.filter(function(g){return g.id!==raw.id});
  groups.push(raw);
  var btn=this;btn.disabled=true;
  post('/api/aliases/save',{groups:groups},function(d){
    btn.disabled=false;
    if(!d.ok){toast(T('web.err_fail'));return}
    toast(T('v2.alias_saved'));afterAliasChange();
  },function(){btn.disabled=false});
};
document.getElementById('aliastb').addEventListener('click',function(e){
  var ed=e.target.closest('[data-ae]'),dl=e.target.closest('[data-ad]');
  if(ed){var g=ALIASLIST.filter(function(x){return x.id===ed.dataset.ae})[0];if(g)openAliasModal(g);return}
  if(dl){
    if(!confirm(T('v2.alias_del_confirm')))return;
    post('/api/aliases/delete',{id:dl.dataset.ad},function(d){
      if(!d.ok){toast(T('web.err_fail'));return}
      toast(T('v2.alias_deleted'));afterAliasChange();
    });
  }
});

// ---- 空间分析 ----
var DASH=null;
function lvBadge(x){
  var lv=x.level||'normal';
  return '<span class="lv lv-'+lv+'">'+esc(T('v2.lv_'+lv))+'</span>';
}
function cardsHTML(byCat){
  return Object.keys(byCat).map(function(c){
    var v=byCat[c];return '<div class="card"><div class="k">'+esc(T('cat.'+c))+'</div><div class="v">'+v.count+'</div><div class="s">'+fmt(v.bytes)+'</div></div>'}).join('');
}
function loadDash(){
  api('/api/dashboard',function(d){
    DASH=d;
    document.getElementById('dashstat').textContent=T('v2.src_total')+' '+d.src_total_count+' · '+fmt(d.src_total_bytes)+' ｜ '+T('v2.dash_total')+' '+d.total_count+' · '+fmt(d.total_bytes);
    // 源目录（只读）
    document.getElementById('srchint').textContent=T('v2.src_accounts')+': '+(d.src_accounts||[]).join(', ');
    document.getElementById('srccards').innerHTML=cardsHTML(d.src_by_cat);
    document.getElementById('srcbig').innerHTML=(d.src_big||[]).map(function(x){
      return '<tr><td class="name" title="'+esc(x.rel||x.path)+'">'+esc(x.name)+'</td><td class="mut">'+esc(x.account||'')+'</td><td><span class="tag t-'+x.cat+'">'+esc(T('cat.'+x.cat))+'</span></td><td class="num mut">'+fmt(x.size)+'</td><td>'+lvBadge(x)+'</td></tr>'}).join('')||'<tr><td colspan="5" class="mut">—</td></tr>';
    document.getElementById('srcsafe').innerHTML=(d.src_safe||[]).map(function(x){
      return '<tr><td class="name" title="'+esc(x.rel||x.path)+'">'+esc(x.name)+'</td><td class="num mut">'+fmt(x.size)+'</td><td class="mut" style="word-break:break-all">'+esc(x.rel||x.path)+'</td></tr>'}).join('')||'<tr><td colspan="3" class="mut">—</td></tr>';
    // 归档目录（可清理）
    document.getElementById('dashcards').innerHTML=cardsHTML(d.by_cat);
    document.getElementById('dashbig').innerHTML=d.big.map(function(x,i){
      return '<tr><td><input type="checkbox" class="big-cb" data-i="'+i+'"></td><td class="name" title="'+esc(x.rel)+'">'+esc(x.name)+'</td><td><span class="tag t-'+x.cat+'">'+esc(T('cat.'+x.cat))+'</span></td><td>'+lvBadge(x)+'</td><td class="num mut">'+fmt(x.size)+'</td><td class="mut">'+fmtTime(x.mtime)+'</td><td><button data-d="'+esc(x.path)+'">'+esc(T('v2.detail'))+'</button></td></tr>'}).join('');
    document.getElementById('dashrisk').innerHTML=d.risk.map(function(x,i){
      return '<tr><td><input type="checkbox" class="risk-cb" data-i="'+i+'"></td><td class="name" title="'+esc(x.rel)+'">'+esc(x.name)+'</td><td>'+lvBadge(x)+'</td><td class="num mut">'+fmt(x.size)+'</td><td class="mut" style="word-break:break-all">'+esc(x.rel)+'</td></tr>'}).join('');
    document.getElementById('dashdups').innerHTML=d.dups.map(function(g,gi){
      return '<div class="dupgrp"><b>'+esc(T('v2.dash_dups'))+' · '+g.length+' × '+fmt(g[0].size)+'</b>'+g.map(function(x,i){
        return '<label><input type="checkbox" class="dup-cb" data-g="'+gi+'" data-i="'+i+'"'+(i?' checked':'')+'> '+esc(x.name)+' <span class="mut">'+esc(x.rel)+'</span></label>'}).join('')+'</div>'}).join('')||'<div class="hint">—</div>';
    document.getElementById('dashstat').textContent+=' · '+T('v2.dash_dup_waste')+' '+fmt(d.dup_waste);
    api('/api/trash/list',function(t){
      OPLOGS=t.reports||[];
      renderOpLog();
      document.getElementById('dashreports').innerHTML=(OPLOGS.filter(function(r){return ['trash','restore','purge'].indexOf(r.action)>=0})).map(function(r){
        return '<div>'+esc(r.time)+' · '+esc(T('v2.act_'+(r.action||'other')))+' · '+(r.moved||[]).length+' · '+fmt(r.bytes)+'</div>'
      }).join('')||'<div>—</div>';
    });
    api('/api/stats',function(s){
      var order=['scan','export','apply','trash','restore','purge','search','star','tag'];
      var ev=s.events||{};
      document.getElementById('dashstats').innerHTML=order.filter(function(k){return ev[k]}).map(function(k){
        return '<div class="card"><div class="k">'+esc(T('v2.ev_'+k))+'</div><div class="v">'+ev[k]+'</div></div>'
      }).join('')||'<div class="hint">—</div>';
    });
  });
}
var OPLOGS=[];
function renderOpLog(){
  var f=document.getElementById('logfilter').value;
  var rs=OPLOGS.filter(function(r){return !f||r.action===f});
  document.getElementById('dashoplog').innerHTML=rs.map(function(r){
    var act=T('v2.act_'+(r.action||'other'));
    return '<div>'+esc(r.time)+' · '+esc(act)+' · '+(r.moved||[]).length+' · '+fmt(r.bytes)+'</div>'
  }).join('')||'<div>—</div>';
}
document.getElementById('logfilter').addEventListener('change',renderOpLog);
document.getElementById('dashload').onclick=loadDash;
function cleanFromDash(paths){
  if(!paths.length){toast(T('web.toast_no_sel'));return}
  if(!confirm(T('v2.risk_body')))return;
  post('/api/trash/app',{paths:paths,reason:'dashboard'},function(d){if(d.ok){toast(T('web.toast_trashed',{n:d.n}));loadDash();loadA()}else toast(d.error||T('web.err_fail'))});
}
document.getElementById('bigclean').onclick=function(){var p=[];document.querySelectorAll('.big-cb:checked').forEach(function(c){p.push(DASH.big[+c.dataset.i].path)});cleanFromDash(p)};
document.getElementById('riskclean').onclick=function(){var p=[];document.querySelectorAll('.risk-cb:checked').forEach(function(c){p.push(DASH.risk[+c.dataset.i].path)});cleanFromDash(p)};
document.getElementById('dupclean').onclick=function(){
  var p=[];document.querySelectorAll('.dup-cb:checked').forEach(function(c){p.push(DASH.dups[+c.dataset.g][+c.dataset.i].path)});cleanFromDash(p);
};
document.getElementById('dashbig').addEventListener('click',function(e){var b=e.target.closest('button[data-d]');if(b){var x=DASH.big.filter(function(y){return y.path===b.dataset.d})[0];if(x){x.local=true;openDetail(x)}}});
document.getElementById('dashrisk').addEventListener('click',function(e){var b=e.target.closest('button[data-d]');if(b){var x=DASH.risk.filter(function(y){return y.path===b.dataset.d})[0];if(x){x.local=true;openDetail(x)}}});
['big-cb','risk-cb','dup-cb'].forEach(function(cls){
  document.addEventListener('change',function(e){
    if(e.target.classList.contains(cls)){
      document.getElementById('bigclean').disabled=!document.querySelector('.big-cb:checked');
      document.getElementById('riskclean').disabled=!document.querySelector('.risk-cb:checked');
      document.getElementById('dupclean').disabled=!document.querySelector('.dup-cb:checked');
    }
  });
});

// ---- 回收站 ----
var TRASH=null;
function loadTrash(){
  api('/api/trash/list',function(d){
    TRASH=d.items||[];
    var sel=new Set();
    document.getElementById('trashlist').innerHTML=TRASH.map(function(t,i){
      return '<div class="trashitem"><div class="tt"><input type="checkbox" class="tr-cb" data-i="'+i+'"> '+esc(t.id)+' <span class="tm">'+esc(t.time)+' · '+t.files.length+' 个 · '+fmt(t.files.reduce(function(a,x){return a+x.size},0))+'</span></div>'+
        t.files.map(function(x){return '<label>· '+esc(x.name)+' <span class="tm">← '+esc(x.orig)+'</span></label>'}).join('')+'</div>'}).join('')||'<div class="empty" data-i18n="v2.trash_empty">'+esc(T('v2.trash_empty'))+'</div>';
    document.getElementById('trashstat').textContent=TRASH.length+' 组';
    document.getElementById('trashrestore').disabled=true;
    document.getElementById('trashpurge').disabled=true;
  });
}
document.getElementById('trashload').onclick=loadTrash;
document.addEventListener('change',function(e){
  if(e.target.classList.contains('tr-cb')){
    var any=!!document.querySelector('.tr-cb:checked');
    document.getElementById('trashrestore').disabled=!any;
    document.getElementById('trashpurge').disabled=!any;
  }
});
document.getElementById('trashrestore').onclick=function(){
  var ids=[];document.querySelectorAll('.tr-cb:checked').forEach(function(c){ids.push(TRASH[+c.dataset.i].id)});
  if(!ids.length)return;
  post('/api/trash/restore',{ids:ids},function(d){if(d.ok){toast(T('v2.restore_ok',{n:d.n}));loadTrash();loadA()}else toast(d.error||T('web.err_fail'))});
};
document.getElementById('trashpurge').onclick=function(){
  var ids=[];document.querySelectorAll('.tr-cb:checked').forEach(function(c){ids.push(TRASH[+c.dataset.i].id)});
  if(!ids.length)return;
  if(!confirm(T('v2.confirm_purge')))return;
  dangerConfirm('trash_purge',ids,function(tok){
    post('/api/trash/purge',{ids:ids,confirm_token:tok},function(d){if(d.ok){toast(T('web.toast_trashed',{n:d.n}));loadTrash()}else toast(d.error||T('web.err_fail'))});
  });
};

// ---- P2: 内容检索 / OCR 索引 ----
var IDX=null,CRES=[],CQUERY='';
function setIndexUI(st){
  IDX=st||{};
  var running=!!IDX.running;
  var pb=document.getElementById('idxpause'),cb=document.getElementById('idxcancel');
  pb.disabled=!running;cb.disabled=!running;
  pb.textContent=T(IDX.paused?'v2.scan_resume':'v2.scan_pause');
  var pct=IDX.total?Math.round(IDX.done*100/IDX.total):0;
  document.getElementById('idxprog-in').style.width=((running||IDX.phase==='done')?pct:0)+'%';
  document.getElementById('idxprog-txt').textContent=IDX.total?(IDX.done+'/'+IDX.total+' · '+pct+'%'):(IDX.message||'');
  var hint=T('v2.index_hint',{indexed:IDX.indexed||0,engine:IDX.engine||'-'});
  if(IDX.ocr_fail)hint+=' · '+T('v2.ocr_fail_hint',{n:IDX.ocr_fail});
  document.getElementById('indexhint').textContent=hint;
  document.getElementById('idxstat').textContent=IDX.message||'';
}
function loadIndexStatus(){api('/api/index/status',setIndexUI)}
function pollIndex(){
  api('/api/index/status',function(d){
    setIndexUI(d);
    if(d.running){setTimeout(pollIndex,700)}
    else if(d.phase==='done'){toast(d.message||T('v2.index_done'));searchContent()}
    else if(d.phase==='error'){toast(d.message||T('web.err_fail'))}
  });
}
function highlight(s){
  var out=esc(s||'');
  CQUERY.split(/\s+/).filter(Boolean).forEach(function(t){
    try{out=out.replace(new RegExp('('+t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+')','gi'),'<mark>$1</mark>')}catch(e){}
  });
  return out;
}
function renderC(){
  var tb=document.getElementById('tc');
  document.getElementById('ec').style.display=CRES.length?'none':'';
  tb.innerHTML=CRES.map(function(x){
    var cls=x.source==='ocr'?'t-videos':(x.source==='pdf'?'t-documents':'t-images');
    return '<tr><td class="name" title="'+esc(x.path)+'">'+esc(x.name)+'</td>'+
      '<td class="snippet">'+highlight(x.snippet)+'</td>'+
      '<td><span class="tag '+cls+'">'+esc(T('v2.src_'+x.source))+'</span></td>'+
      '<td><span class="tag t-'+esc(x.cat)+'">'+esc(T('cat.'+x.cat))+'</span></td>'+
      '<td class="num">'+fmt(x.size)+'</td><td class="mut">'+fmtTime(x.mtime)+'</td>'+
      '<td class="act"><button data-cd="'+esc(x.path)+'">'+esc(T('v2.detail'))+'</button><button data-co="'+esc(x.path)+'">'+esc(T('v2.open_one'))+'</button><button data-cr="'+esc(x.path)+'">'+esc(T('v2.locate'))+'</button></td></tr>';
  }).join('');
}
document.getElementById('tc').onclick=function(e){
  var d=e.target.closest('[data-cd]'),o=e.target.closest('[data-co]'),r=e.target.closest('[data-cr]');
  if(d){
    var x=CRES.filter(function(y){return y.path===d.dataset.cd})[0];
    if(x)openDetail({path:x.path,name:x.name,size:x.size,mtime:x.mtime,sender:x.sender,tags:[],local:true,cat:x.cat});
  }else if(o){post('/api/open',{path:o.dataset.co},function(z){if(!z.ok)toast(z.error||T('web.err_open'))})}
  else if(r){post('/api/reveal',{path:r.dataset.cr},function(z){if(!z.ok)toast(z.error||T('web.err_locate'))})}
};
document.getElementById('idxstart').onclick=function(){
  post('/api/index/start',{include_sources:document.getElementById('idxsrc').checked},function(d){
    toast(d.started?T('v2.index_started'):T('v2.index_running'));
    pollIndex();
  });
};
document.getElementById('idxpause').onclick=function(){
  var paused=!(IDX&&IDX.paused);
  post('/api/index/pause',{paused:paused},function(){pollIndex()});
};
document.getElementById('idxcancel').onclick=function(){post('/api/index/cancel',{},function(){pollIndex()})};
document.getElementById('qcsearch').onclick=function(){searchContent()};
document.getElementById('qc').onkeydown=function(e){if(e.key==='Enter')searchContent()};
document.getElementById('qcclear').onclick=function(){document.getElementById('qc').value='';CRES=[];CQUERY='';renderC();document.getElementById('ccount').textContent=''};
function searchContent(){
  CQUERY=document.getElementById('qc').value.trim();
  if(!CQUERY){CRES=[];renderC();document.getElementById('ccount').textContent='';return}
  track('content_search',{n:1});
  api('/api/content/search?q='+encodeURIComponent(CQUERY),function(d){
    CRES=d.results||[];
    document.getElementById('ccount').textContent=T('v2.content_count',{n:d.count||0});
    renderC();
  });
}
var ls=document.getElementById('langsel');ls.value=LANG;
ls.onchange=function(){post('/api/lang',{lang:this.value},function(d){if(!d.ok){toast(T('web.err_request'));return}LANG=d.lang;applyI18n()})};
setupSort();
pageCtl('a');pageCtl('b');
// ---- 大屏左侧统计区块折叠 ----
function setAsideCollapsed(v){
  document.body.classList.toggle('aside-collapsed',!!v);
  try{localStorage.setItem('wdm_aside_collapsed',v?'1':'0')}catch(e){}
}
(function(){
  var saved=false;try{saved=localStorage.getItem('wdm_aside_collapsed')==='1'}catch(e){}
  setAsideCollapsed(saved);
  document.getElementById('symcollapse').onclick=function(){setAsideCollapsed(true)};
  document.querySelector('.sym-expand').onclick=function(){setAsideCollapsed(false)};
})();
mrInit();
// ---- v2.6 加密保险箱 ----
var VAULT=null;
function renderVault(){
  var unlocked=VAULT&&VAULT.unlocked;
  var init=document.getElementById('vinit'),unlock=document.getElementById('vunlock'),
      lock=document.getElementById('vlock'),addrow=document.getElementById('vaultaddrow'),
      pwd=document.getElementById('vpwd'),pwd2=document.getElementById('vpwd2');
  var st=document.getElementById('vstat');
  if(!VAULT||!VAULT.exists){st.textContent=T('v2.vault_uninitialized');init.style.display='';unlock.style.display='none';lock.style.display='none';addrow.style.display='none';pwd2.style.display='';pwd2.value=''}
  else if(unlocked){st.textContent=T('v2.vault_unlocked')+' · '+T('v2.vault_count',{n:VAULT.count});init.style.display='none';unlock.style.display='none';lock.style.display='';addrow.style.display='';pwd.value='';pwd2.value='';pwd2.style.display='none'}
  else{st.textContent=T('v2.vault_locked');init.style.display='none';unlock.style.display='';lock.style.display='none';addrow.style.display='none';pwd2.value='';pwd2.style.display='none'}
  var items=(VAULT&&VAULT.items)||[];
  document.getElementById('vlist').innerHTML=items.map(function(x,i){
    return '<tr><td class="mut">'+esc(x.added)+'</td><td class="name" title="'+esc(x.origin||'')+'">'+esc(x.name)+'</td><td class="mut num">'+fmt(x.size)+'</td><td>'+
      '<button data-vo="'+i+'">'+esc(T('v2.vault_open'))+'</button> '+
      '<button data-ve="'+i+'">'+esc(T('v2.vault_export'))+'</button> '+
      '<button data-vd="'+i+'">'+esc(T('v2.vault_delete'))+'</button></td></tr>'
  }).join('');
  document.getElementById('vempty').style.display=items.length?'none':'block';
}
function loadVault(){api('/api/vault/status',function(s){
  VAULT=s;
  if(s.unlocked){api('/api/vault/list',function(d){VAULT.items=d.items||[];renderVault()})}
  else{VAULT.items=[];renderVault()}
})}
document.getElementById('vinit').onclick=function(){
  var p=document.getElementById('vpwd').value;
  var p2=document.getElementById('vpwd2').value;
  if(p.length<6){toast(T('v2.vault_weak'));return}
  if(p!==p2){toast(T('v2.vault_pwd_mismatch'));return}
  post('/api/vault/init',{password:p},function(d){if(d.ok){toast(T('v2.vault_init_ok'));loadVault()}else toast(d.error||T('web.err_fail'))});
};
document.getElementById('vunlock').onclick=function(){
  var p=document.getElementById('vpwd').value;
  post('/api/vault/unlock',{password:p},function(d){if(d.ok){toast(T('v2.vault_unlock_ok',{n:d.count}));loadVault()}else toast(d.error||T('web.err_fail'))});
};
document.getElementById('vlock').onclick=function(){
  post('/api/vault/lock',{},function(d){if(d.ok){toast(T('v2.vault_lock_ok'));loadVault()}});
};
document.getElementById('vaddsel').onclick=function(){
  var paths=Array.from(SEL);
  if(!paths.length){toast(T('web.toast_no_sel'));return}
  post('/api/vault/add',{paths:paths},function(d){
    if(d.ok){toast(T('v2.vault_added_n',{n:d.n}));SEL.clear();loadVault();renderA()}
    else toast(d.error||T('web.err_fail'));
  });
};
document.getElementById('vlist').addEventListener('click',function(e){
  var items=(VAULT&&VAULT.items)||[];
  var o=e.target.getAttribute('data-vo'),x=e.target.getAttribute('data-ve'),dl=e.target.getAttribute('data-vd');
  if(o!==null&&o!==undefined){post('/api/vault/open',{id:items[+o].id},function(d){if(!d.ok)toast(d.error||T('web.err_open'))});return}
  if(x!==null&&x!==undefined){
    var dest=prompt(T('v2.vault_select_dest'),'');
    if(!dest)return;
    post('/api/vault/export',{id:items[+x].id,dest:dest},function(d){if(d.ok)toast(d.path);else toast(d.error||T('web.err_fail'))});
    return;
  }
  if(dl!==null&&dl!==undefined){
    var it=items[+dl];
    if(!confirm(T('v2.vault_delete_confirm',{name:it.name})))return;
    dangerConfirm('vault_delete',it.id,function(tok){
      post('/api/vault/delete',{id:it.id,confirm_token:tok},function(d){if(d.ok)loadVault();else toast(d.error||T('web.err_fail'))});
    });
  }
});
// ---- v2.7 / v2.10 发票台账与一键报销包 ----
var INVLIST=[],INVLEDGER={},INVSEL=new Set();
var DOC_TYPE_KEYS={invoice:'v2.dt_invoice',receipt:'v2.dt_receipt',contract:'v2.dt_contract',statement:'v2.dt_statement',reimbursement:'v2.dt_reimbursement',other:'v2.dt_other'};
function invMoney(v){return (typeof v==='number')?('¥'+v.toFixed(2)):''}
function invFiltered(){
  var mo=document.getElementById('invmonth').value;
  var dt=document.getElementById('invdoctype').value;
  var st=document.getElementById('invstatusf').value;
  var dup=document.getElementById('invonlydup').checked;
  var rev=document.getElementById('invonlyreview').checked;
  return INVLIST.filter(function(x){
    if(mo&&x.month!==mo)return false;
    if(dt&&(x.doc_type||'other')!==dt)return false;
    if(st&&x.status!==st)return false;
    if(dup&&!x.dup_of)return false;
    if(rev&&!x.needs_review)return false;
    return true;
  });
}
function invFillMonths(){
  var sel=document.getElementById('invmonth'),cur=sel.value;
  var ms=(INVLEDGER.by_month||[]).map(function(x){return x.month});
  sel.innerHTML='<option value="">'+esc(T('v2.inv_month_all'))+'</option>'+ms.map(function(m){
    return '<option value="'+esc(m)+'">'+esc(m)+'</option>';
  }).join('');
  sel.value=(ms.indexOf(cur)>=0)?cur:'';
}
function renderInvoices(){
  var led=INVLEDGER||{},rows=invFiltered();
  var cards=[
    [T('v2.inv_sum_due'),invMoney(led.reimbursable_amount||0),T('v2.inv_fcount',{n:led.reimbursable_count||0})],
    [T('v2.inv_sum_total'),invMoney(led.total_amount||0),T('v2.inv_doc_count',{n:led.count||0})],
    [T('v2.inv_sum_dup'),String(led.dup_count||0),invMoney(led.dup_waste||0)],
    [T('v2.inv_sum_review'),String(led.review_count||0),'']
  ];
  document.getElementById('invsum').innerHTML=cards.map(function(c){
    return '<div class="card"><div class="k">'+esc(c[0])+'</div><div class="v">'+esc(c[1])+'</div>'+
      (c[2]?'<div class="s">'+esc(c[2])+'</div>':'')+'</div>';
  }).join('');
  var byPath={};INVLIST.forEach(function(x){if(x.path)byPath[x.path]=x});
  var tb=document.getElementById('invtb');
  document.getElementById('invempty').style.display=rows.length?'none':'';
  document.getElementById('invcount').textContent=rows.length?T('v2.inv_doc_count',{n:rows.length}):'';
  document.getElementById('invmonth').options[0].textContent=T('v2.inv_month_all');
  var selectable=rows.filter(function(x){return !x.undone});
  document.getElementById('invhdr').checked=selectable.length>0&&selectable.every(function(x){return INVSEL.has(x.path)});
  tb.innerHTML=rows.map(function(x){
    var amt=invMoney(x.amount),conf=(x.confidence||0);
    var cc=conf>=80?'t-documents':(conf>=60?'t-images':'t-videos');
    var review=x.needs_review?' <span class="tag t-videos">'+esc(T('v2.inv_review'))+'</span>':'';
    var dup=x.dup_of?'<span class="tag t-videos" title="'+esc(byPath[x.dup_of]?byPath[x.dup_of].name:x.dup_of)+'">'+esc(T('v2.inv_dup'))+'</span>':'';
    var stOpts=[['pending','v2.inv_st_pending'],['submitted','v2.inv_st_submitted'],
      ['reimbursed','v2.inv_st_reimbursed'],['excluded','v2.inv_st_excluded']].map(function(p){
      return '<option value="'+p[0]+'"'+(x.status===p[0]?' selected':'')+'>'+esc(T(p[1]))+'</option>';
    }).join('');
    var dt=x.doc_type||'other',bf=x.biz_fields||{};
    var dtLabel=T(DOC_TYPE_KEYS[dt]||'v2.dt_other');
    var party=x.seller||bf.party||'',bno=x.biz_number||x.number||'';
    var undone=x.undone?' <span class="tag t-videos">'+esc(T('v2.inv_undone'))+'</span>':'';
    var stCell=x.undone?esc(T('v2.inv_undone')):'<select data-ivstat="'+esc(x.path)+'">'+stOpts+'</select>';
    return '<tr><td><input type="checkbox" data-ivsel="'+esc(x.path)+'"'+(INVSEL.has(x.path)&&!x.undone?' checked':'')+'></td>'+
      '<td class="name" title="'+esc(x.path)+'">'+esc(x.name)+'</td>'+
      '<td class="num">'+esc(amt)+'</td>'+
      '<td>'+esc(x.date||'')+'</td><td>'+esc(bno)+'</td>'+
      '<td title="'+esc(party)+'">'+esc(party)+'</td>'+
      '<td title="'+esc(x.type||'')+'">'+esc(dtLabel)+'</td>'+
      '<td><span class="tag '+cc+'">'+conf+'</span>'+review+'</td>'+
      '<td>'+stCell+'</td>'+
      '<td>'+dup+undone+'</td>'+
      '<td class="act"><button data-il="'+esc(x.path)+'">'+esc(T('v2.inv_located'))+'</button>'+
        (x.undone?'':'<button data-iu="'+esc(x.path)+'">'+esc(T('v2.undo_row'))+'</button>')+'</td></tr>';
  }).join('');
  var parts=[];
  (led.by_month||[]).slice(0,6).forEach(function(m){
    parts.push('<div class="card"><div class="k">'+esc(m.month)+'</div><div class="v">'+esc(invMoney(m.amount))+
      '</div><div class="s">'+esc(T('v2.inv_fcount',{n:m.count}))+'</div></div>');
  });
  (led.by_seller||[]).slice(0,6).forEach(function(s){
    parts.push('<div class="card"><div class="k" title="'+esc(s.seller)+'">'+esc(s.seller)+'</div><div class="v">'+esc(invMoney(s.amount))+
      '</div><div class="s">'+esc(T('v2.inv_fcount',{n:s.count}))+'</div></div>');
  });
  document.getElementById('invbreakdown').innerHTML=parts.join('');
}
function setInvoiceLedger(d){
  INVLEDGER=d||{};INVLIST=INVLEDGER.items||[];
  var keep=new Set(INVLIST.map(function(x){return x.path}));
  INVSEL.forEach(function(p){if(!keep.has(p))INVSEL.delete(p)});
  invFillMonths();renderInvoices();
}
function loadInvoices(){api('/api/invoice/ledger',setInvoiceLedger)}
function invPackPlan(){
  var sel=INVLIST.filter(function(x){return INVSEL.has(x.path)&&!x.undone&&!x.dup_of&&x.status==='pending'&&(x.amount||0)>0});
  if(sel.length)return {paths:sel.map(function(x){return x.path}),month:'',items:sel};
  var mo=document.getElementById('invmonth').value;
  var auto=INVLIST.filter(function(x){
    return !x.undone&&x.status==='pending'&&!x.dup_of&&(x.amount||0)>0&&(!mo||x.month===mo);
  });
  return {paths:[],month:mo,items:auto};
}
function openInvPack(){
  var plan=invPackPlan();
  document.getElementById('invpackhint').textContent=plan.paths.length?T('v2.inv_pack_sel'):
    (plan.month?T('v2.inv_pack_month',{m:plan.month}):T('v2.inv_pack_auto'));
  var sum=0;plan.items.forEach(function(x){sum+=(x.amount||0)});
  document.getElementById('invpackpv').textContent=T('v2.inv_pack_pv',{n:plan.items.length,m:invMoney(Math.round(sum*100)/100)});
  document.getElementById('invpackmask').classList.add('on');
}
document.getElementById('invscan').onclick=function(){
  var b=this;b.disabled=true;b.textContent=T('v2.inv_scanning');
  function done(){b.disabled=false;b.textContent=T('v2.inv_scan')}
  post('/api/invoice/scan',{},function(d){
    done();
    if(!d.ok){toast(d.error||T('web.err_request'));return}
    loadInvoices();
    toast(d.truncated?T('v2.inv_scanned_trunc',{n:d.scanned,t:d.total,m:d.found}):T('v2.inv_scanned',{n:d.scanned,m:d.found}));
    track('invoice_scan',{n:d.found});
  },done);
};
document.getElementById('invreport').onclick=function(){window.location.href='/api/invoice/report'};
document.getElementById('invledgercsv').onclick=function(){window.location.href='/api/invoice/ledger.csv'};
document.getElementById('invclear').onclick=function(){
  if(!confirm(T('v2.inv_clear_confirm')))return;
  post('/api/invoice/clear',{},function(d){if(d.ok){INVSEL.clear();setInvoiceLedger({items:[]})}});
};
document.getElementById('invpack').onclick=openInvPack;
document.getElementById('invpackcancel').onclick=function(){document.getElementById('invpackmask').classList.remove('on')};
document.getElementById('invpackgo').onclick=function(){
  var plan=invPackPlan();
  if(!plan.items.length){toast(T('v2.inv_pack_no_valid'));return}
  var p1=document.getElementById('invpackpwd').value;
  var p2=document.getElementById('invpackpwd2').value;
  if(p1!==p2){toast(T('v2.vault_pwd_mismatch'));return}
  var b=this;b.disabled=true;b.textContent=T('v2.inv_pack_working');
  function done(){b.disabled=false;b.textContent=T('v2.inv_pack_go')}
  post('/api/invoice/pack',{
    paths:plan.paths,month:plan.month,title:document.getElementById('invpacktitle').value,
    password:p1,include_csv:document.getElementById('invpackcsv').checked,
    mark_submitted:document.getElementById('invpackmark').checked
  },function(d){
    done();
    if(!d.ok){toast(d.error||T('web.err_request'));return}
    document.getElementById('invpackmask').classList.remove('on');
    document.getElementById('invpackpwd').value='';document.getElementById('invpackpwd2').value='';
    if(plan.paths.length)INVSEL.clear();
    toast(T('v2.inv_pack_done',{name:d.name,n:d.n}));
    loadInvoices();loadShareHist();track('reimbursement_pack',{n:d.n});
  },function(){done()});
};
['invmonth','invstatusf','invonlydup','invonlyreview'].forEach(function(id){
  document.getElementById(id).addEventListener('change',renderInvoices);
});
document.getElementById('invhdr').addEventListener('change',function(){
  var rows=invFiltered();
  rows.forEach(function(x){if(this.checked)INVSEL.add(x.path);else INVSEL.delete(x.path)},this);
  renderInvoices();
});
document.getElementById('invtb').addEventListener('change',function(e){
  var s=e.target.closest('[data-ivsel]');
  if(s){if(s.checked)INVSEL.add(s.dataset.ivsel);else INVSEL.delete(s.dataset.ivsel);return}
  var st=e.target.closest('[data-ivstat]');
  if(st)post('/api/invoice/status',{path:st.dataset.ivstat,status:st.value},function(d){
    if(!d.ok){toast(d.error||T('web.err_request'));loadInvoices();return}
    setInvoiceLedger(d.ledger);
    toast(T('v2.inv_status_done'));
  },function(){loadInvoices()});
});
document.getElementById('invtb').onclick=function(e){
  var u=e.target.closest('[data-iu]');
  if(u){undoMany([u.dataset.iu]);return}
  var l=e.target.closest('[data-il]');
  if(l)post('/api/reveal',{path:l.dataset.il},function(z){if(!z.ok)toast(z.error||T('web.err_locate'))});
};
applyI18n();
loadA();
loadSources();
loadSenders();
loadTags();
loadIndexStatus();
loadBackup();
loadShareHist();
loadRules();
loadVault();
loadInvoices();
document.getElementById('bakdest').textContent=BACKUPROOT;
// 支持 #a~#h 直接打开对应标签页
(function(){var h=location.hash.replace('#','');if(h){var t=document.querySelector('.tab[data-t='+h+']');if(t)t.click()}})();
</script></body></html>"""
