# -*- coding: utf-8 -*-
"""拆分出的前端资源模块（短字面量分段拼接，避免超长单行影响静态分析）。"""


_JS_V2_P1 = (
    "document.getElementById('ashare').onclick=function(){openShareModal(Array.from(SEL))};\n"
    "document.getElementById('sharecatgo').onclick=function(){\n"
    "  var cat=document.getElementById('bakcat').value;\n"
    '  var rows=cat?AF.filter(function(x){return x.cat===cat}):AF;\n'
    "  if(!rows.length){toast(T('v2.share_empty_cat'));return}\n"
    '  openShareModal(rows.map(function(x){return x.path}));\n'
    '};\n'
    "document.getElementById('shareopendir').onclick=function(){\n"
    "  post('/api/share/opendir',{},function(d){if(!d.ok)toast(d.error||T('web.err_fail'))});\n"
    '};\n'
    "document.getElementById('sharego').onclick=function(){\n"
    '  if(!SHAREPATHS.length)return;\n'
    "  var pwd=document.getElementById('sharepwd').value;\n"
    "  var pwd2=document.getElementById('sharepwd2').value;\n"
    "  if(pwd&&pwd.length<6){toast(T('v2.share_pwd_weak'));return}\n"
    "  if(pwd!==pwd2){toast(T('v2.share_pwd_mismatch'));return}\n"
    '  var btn=this,label=btn.textContent;\n'
    "  btn.disabled=true;btn.textContent=T('v2.share_working');\n"
    '  function done(){btn.disabled=false;btn.textContent=label}\n'
    "  post('/api/share/zip',{paths:SHAREPATHS,dest:document.getElementById('sharedestinput').value.trim(),\n"
    "    name:document.getElementById('sharenameinput').value.trim(),\n"
    "    template:document.getElementById('sharetpl').value,\n"
    "    keep_rel:document.getElementById('sharerel').checked,\n"
    '    password:pwd},function(d){\n'
    '    done();\n'
    "    if(!d.ok){toast(d.warning_code==='need_pyzipper'?T('v2.share_nopwd'):(d.error||T('web.err_fail')));return}\n"
    '    closeShareModal();\n'
    "    toast(T('v2.share_done',{n:d.n}));\n"
    '    loadShareHist();\n'
    "    if(confirm(T('v2.share_locate_q')))post('/api/reveal',{path:d.path},function(z){\n"
    "      if(!z.ok)toast(z.error||T('web.err_locate'));\n"
    '    });\n'
    '  },done);\n'
    '};\n'
    '// 分享记录 / 清理：列出默认分享目录与历史中的 ZIP，支持定位与删除（移入回收站）\n'
    'var SHARELIST=[];\n'
    'function renderShareHist(){\n'
    "  var tb=document.getElementById('sharelist'),empty=document.getElementById('shareempty');\n"
    '  if(!tb)return;\n'
    '  var items=SHARELIST||[];\n'
    '  tb.innerHTML=items.map(function(x,i){\n'
    "    var enc=x.encrypted===true?T('v2.share_enc_yes'):(x.encrypted===false?T('v2.share_enc_no'):'—');\n"
    "    var n=(typeof x.n==='number')?x.n:'—';\n"
    "    var loc=(x.dest||'').split(/[\\\\/]/).pop()||x.dest||'';\n"
    '    return \'<tr><td class="mut">\'+esc(x.time||\'\')+\'</t'
    'd><td class="name" title="\'+esc(x.path)+\'">\'+esc(x.name)'
    "+'</td>'+\n"
    '      \'<td class="mut num">\'+esc(String(n))+\'</td><td '
    'class="mut num">\'+fmt(x.bytes||0)+\'</td><td class="mut">'
    "'+esc(enc)+'</td>'+\n"
    '      \'<td class="mut" title="\'+esc(x.dest||\'\')+\'">\'+esc(loc)+\'</td>\'+\n'
    '      \'<td class="act"><button data-so="\'+i+\'">\'+esc(T'
    '(\'v2.share_locate\'))+\'</button> <button data-sx="\'+i+\'">'
    "'+esc(T('v2.share_delete'))+'</button></td></tr>';\n"
    "  }).join('');\n"
    "  empty.style.display=items.length?'none':'block';\n"
    "  document.getElementById('sharestat').textContent=items.length?T('v2.share_count',{n:items.length}):'';\n"
    '}\n'
    "function loadShareHist(){api('/api/share/list',function(d){SHARELIST=d.items||[];renderShareHist()})}\n"
    "document.getElementById('sharehistload').onclick=loadShareHist;\n"
    "document.getElementById('sharelist').addEventListener('click',function(e){\n"
    '  var items=SHARELIST||[];\n'
    "  var o=e.target.closest('[data-so]'),x=e.target.closest('[data-sx]');\n"
    "  if(o){var it=items[+o.dataset.so];if(it)post('/api/reveal',{path:it.path},function(z){if(!z.ok)toast(z.error"
    "||T('web.err_locate'))});return}\n"
    '  if(x){\n'
    '    var it2=items[+x.dataset.sx];if(!it2)return;\n'
    "    if(!confirm(T('v2.share_delete_confirm',{name:it2.name})))return;\n"
    "    post('/api/share/delete',{path:it2.path},function(d){\n"
    "      if(!d.ok){toast(d.error||T('web.err_fail'));return}\n"
    "      toast(T('v2.share_deleted'));loadShareHist();\n"
    '    });\n'
    '  }\n'
    '});\n'
    '\n'
    '// ---- 自动归档规则（按人/群、类型、时间）----\n'
    "var RULELIST=[],RULEEDIT=null,RULEPREVID='';\n"
    'function ruleCatsBox(sel){\n'
    "  var keys=['documents','images','archives','videos','audio','others'],sels=Array.isArray(sel)?sel:[];\n"
    "  document.getElementById('rulecats').innerHTML=keys.map(function(k){\n"
    '    return \'<label class="chk"><input type="checkbox" data'
    '-cat="\'+k+\'"\'+(sels.indexOf(k)>=0?\' checked\':\'\')+\'> '
    "<span>'+esc(T('cat.'+k))+'</span></label>';\n"
    "  }).join('');\n"
    '}\n'
    'function openRuleModal(r){\n'
    '  RULEEDIT=r?r.id:null;\n'
    "  document.getElementById('rulemtitle').textContent=T(r?'v2.rule_edit':'v2.rule_new');\n"
    "  document.getElementById('rulename').value=r?(r.name||''):'';\n"
    "  document.getElementById('rulesender').value=r?(r.sender||''):'';\n"
    "  document.getElementById('rulekw').value=r?(r.keyword||''):'';\n"
    '  ruleCatsBox(r?(r.cats||[]):[]);\n'
    "  document.getElementById('rulemf').value=r?(r.month_from||''):'';\n"
    "  document.getElementById('rulemt').value=r?(r.month_to||''):'';\n"
    "  document.getElementById('ruledays').value=r?(r.days||0):0;\n"
    "  document.getElementById('rulesub').value=r?(r.subdir||''):'';\n"
    "  document.getElementById('ruletpl').value=(r&&r.template)?r.template:'[日期]-[原名]';\n"
    "  document.getElementById('ruletag').value=r?(r.tag||''):'';\n"
    "  document.getElementById('ruleenabled').checked=r?!!r.enabled:true;\n"
    "  document.getElementById('ruleauto').checked=r?!!r.auto:false;\n"
)

_JS_V2_P2 = (
    "  document.getElementById('rulepv').textContent='';\n"
    "  document.getElementById('rulemask').classList.add('on');\n"
    '}\n'
    "function closeRuleModal(){document.getElementById('rulemask').classList.remove('on');RULEEDIT=null}\n"
    'function ruleForm(){\n'
    '  var cats=[];\n'
    "  document.querySelectorAll('#rulecats input[data-cat]').forEach(function(el){if(el.checked)cats.push(el.datas"
    'et.cat)});\n'
    "  return {id:RULEEDIT||'',name:document.getElementById('rulename').value.trim(),\n"
    "    sender:document.getElementById('rulesender').value.trim(),\n"
    "    keyword:document.getElementById('rulekw').value.trim(),cats:cats,\n"
    "    month_from:document.getElementById('rulemf').value.trim(),\n"
    "    month_to:document.getElementById('rulemt').value.trim(),\n"
    "    days:parseInt(document.getElementById('ruledays').value,10)||0,\n"
    "    subdir:document.getElementById('rulesub').value.trim(),\n"
    "    template:document.getElementById('ruletpl').value,\n"
    "    tag:document.getElementById('ruletag').value.trim(),\n"
    "    enabled:document.getElementById('ruleenabled').checked,\n"
    "    auto:document.getElementById('ruleauto').checked};\n"
    '}\n'
    'function ruleCond(r){\n'
    '  var a=[];\n'
    "  if(r.sender)a.push(T('v2.rule_sender')+':'+r.sender);\n"
    "  if(r.keyword)a.push(T('v2.rule_kw')+':'+r.keyword);\n"
    "  if(r.cats&&r.cats.length)a.push(r.cats.map(function(c){return T('cat.'+c)}).join('/'));\n"
    "  if(r.month_from||r.month_to)a.push((r.month_from||'…')+'~'+(r.month_to||'…'));\n"
    "  if(r.days)a.push(T('v2.rule_days')+':'+r.days);\n"
    "  return a.length?a.join(' · '):T('v2.rule_cond_any');\n"
    '}\n'
    'function renderRules(){\n'
    "  var tb=document.getElementById('rulelist'),empty=document.getElementById('ruleempty');\n"
    '  if(!tb)return;\n'
    '  var items=RULELIST||[];\n'
    '  tb.innerHTML=items.map(function(r){\n'
    '    return \'<tr><td><b>\'+esc(r.name)+\'</b><br><span clas'
    's="mut">\'+esc(T(r.enabled?\'v2.rule_on\':\'v2.rule_off\'))'
    "+'</span></td>'\n"
    '      +\'<td class="mut">\'+esc(ruleCond(r))+\'</td>\'\n'
    '      +\'<td class="mut" title="\'+esc(r.subdir||DEST)+\'">\'+esc(r.subdir||T(\'v2.rule_root\'))+\'</td>\'\n'
    "      +'<td>'+esc(T(r.auto?'v2.rule_yes':'v2.rule_no'))+'</td>'\n"
    '      +\'<td class="act"><button data-re="\'+esc(r.id)+\'">\'+esc(T(\'v2.rule_preview\'))+\'</button>\'\n'
    '      +\'<button data-rr="\'+esc(r.id)+\'">\'+esc(T(\'v2.rule_run\'))+\'</button>\'\n'
    '      +\'<button data-ro="\'+esc(r.id)+\'">\'+esc(T(\'v2.rule_edit\'))+\'</button>\'\n'
    '      +\'<button data-rd="\'+esc(r.id)+\'">\'+esc(T(\'v2.backup_delete\'))+\'</button></td></tr>\';\n'
    "  }).join('');\n"
    "  empty.style.display=items.length?'none':'block';\n"
    "  document.getElementById('rulestat').textContent=T('v2.rule_count',{n:items.length});\n"
    "  var rd=document.getElementById('ruledest');if(rd)rd.textContent=DEST;\n"
    '}\n'
    "function loadRules(){api('/api/rules/list',function(d){RULELIST=d.items||[];renderRules()})}\n"
    'function showRulePreview(d,name){\n'
    "  RULEPREVID=(d.rules&&d.rules[0]&&d.rules[0].id)||'';\n"
    "  document.getElementById('ruleprev-name').textContent=name+' · '+T('v2.rule_preview');\n"
    '  var items=d.items||[];\n'
    "  document.getElementById('ruleprev-body').innerHTML=items.map(function(x){\n"
    '    return \'<div class="kv"><b>\'+esc(x.name)+\'</b><span class="mut">\'+fmt(x.size)\n'
    "      +(x.sender?' · '+esc(x.sender):'')+' · '+esc(x.subdir||T('v2.rule_root'))+'</span></div>';\n"
    '  }).join(\'\')||\'<div class="hint">\'+esc(T(\'v2.rule_no_match\'))+\'</div>\';\n'
    '  if(d.truncated)document.getElementById(\'ruleprev-body\''
    ').innerHTML+=\'<div class="hint">\'+esc(T(\'v2.rule_trunc'
    "ated'))+'</div>';\n"
    "  document.getElementById('ruleprevgo').style.display=RULEPREVID?'':'none';\n"
    "  document.getElementById('ruleprevmask').classList.add('on');\n"
    '}\n'
    'function runRules(ids,btn){\n'
    '  if(btn)btn.disabled=true;\n'
    "  post('/api/rules/apply',{ids:ids||[]},function(d){\n"
    '    if(btn)btn.disabled=false;\n'
    "    if(!d.ok){toast((d.failed&&d.failed.length)?T('v2.rule_partial',{n:d.n,f:d.failed.length}):T('web.err_fail"
    "'));loadRules();return}\n"
    "    toast(T('v2.rule_done',{n:d.n,skip:d.skipped}));loadRules();loadA();loadDash();\n"
    '  });\n'
    '}\n'
    "document.getElementById('ruleadd').onclick=function(){openRuleModal(null)};\n"
    "document.getElementById('rulecancel').onclick=closeRuleModal;\n"
    "document.getElementById('rulemask').onclick=function(e){if(e.target===this)closeRuleModal()};\n"
    "document.getElementById('ruleload').onclick=loadRules;\n"
    "document.getElementById('rulesave').onclick=function(){\n"
    '  var btn=this;btn.disabled=true;\n'
    "  post('/api/rules/save',ruleForm(),function(d){\n"
    '    btn.disabled=false;\n'
    "    if(!d.ok){toast(T('web.err_fail'));return}\n"
    "    toast(T('v2.rule_saved'));closeRuleModal();loadRules();\n"
    '  });\n'
    '};\n'
    "document.getElementById('rulepreview').onclick=function(){\n"
    '  var btn=this;btn.disabled=true;\n'
    "  post('/api/rules/preview',ruleForm(),function(d){\n"
    '    btn.disabled=false;\n'
    "    showRulePreview(d,document.getElementById('rulename').value.trim()||T('v2.rule_new'));\n"
    '  });\n'
    '};\n'
    "document.getElementById('ruleprevclose').onclick=function(){document.getElementById('ruleprevmask').classList."
    "remove('on')};\n"
    "document.getElementById('ruleprevmask').onclick=function(e){if(e.target===this)this.classList.remove('on')};\n"
    "document.getElementById('ruleprevgo').onclick=function(){\n"
    '  if(!RULEPREVID)return;\n'
    "  var id=RULEPREVID;document.getElementById('ruleprevmask').classList.remove('on');runRules([id],this);\n"
    '};\n'
    "document.getElementById('ruleapplyall').onclick=function(){runRules(null,this)};\n"
)

_JS_V2_P3 = (
    "document.getElementById('rulelist').addEventListener('click',function(e){\n"
    "  var p=e.target.closest('[data-re]'),r=e.target.closest('[data-rr]'),o=e.target.closest('[data-ro]'),d=e.targ"
    "et.closest('[data-rd]');\n"
    '  if(p){\n'
    '    var id=p.dataset.re;\n'
    "    api('/api/rules/preview?id='+encodeURIComponent(id),function(d2){\n"
    '      var r0=(RULELIST||[]).filter(function(x){return x.id===id})[0];\n'
    "      showRulePreview(d2,r0?r0.name:T('v2.rule_new'));\n"
    '    });return;\n'
    '  }\n'
    '  if(r){runRules([r.dataset.rr],r);return}\n'
    '  if(o){\n'
    '    var r0=(RULELIST||[]).filter(function(x){return x.id===o.dataset.ro})[0];\n'
    '    if(r0)openRuleModal(r0);return;\n'
    '  }\n'
    '  if(d){\n'
    "    if(!confirm(T('v2.rule_delete_confirm')))return;\n"
    "    post('/api/rules/delete',{id:d.dataset.rd},function(x){\n"
    "      if(!x.ok){toast(T('web.err_fail'));return}\n"
    "      toast(T('v2.rule_deleted'));loadRules();\n"
    '    });\n'
    '  }\n'
    '});\n'
    '\n'
    '// ---- v2.12 归属别名映射与可解释线索 ----\n'
    'var ALIASLIST=[],ALIASEDIT=null;\n'
    'function clueLine(e){\n'
    "  if(e.kind==='manual')return T('v2.clue_ev_manual',{v:e.value});\n"
    "  if(e.kind==='alias_contact')return T('v2.clue_ev_alias_contact',{v:e.value,t:e.term||''});\n"
    "  if(e.kind==='alias_project')return T('v2.clue_ev_alias_project',{v:e.value,t:e.term||''});\n"
    "  if(e.kind==='filename')return T('v2.clue_ev_filename',{v:e.value});\n"
    "  if(e.kind==='conflict')return T('v2.clue_ev_conflict');\n"
    "  return T('v2.clue_ev_unknown');\n"
    '}\n'
    'function clueTitle(c){\n'
    "  if(!c)return T('v2.sender_hint');\n"
    "  var parts=[T('v2.clue_conf',{n:c.confidence||0})];\n"
    '  (c.evidence||[]).forEach(function(e){parts.push(clueLine(e))});\n'
    "  if(c.project)parts.push(T('v2.clue_project',{v:c.project}));\n"
    "  return parts.join('\\n');\n"
    '}\n'
    'function clueHTML(c){\n'
    "  if(!c)return '';\n"
    "  var n=c.confidence||0,cc=n>=80?'t-documents':(n>=50?'t-images':'t-videos');\n"
    '  return \'<div class="kv"><b>\'+esc(T(\'v2.clue_title\'))+\'</b><span>\'+\n'
    '    \'<span class="tag \'+cc+\'">\'+esc(T(\'v2.clue_conf\',{n:n}))+\'</span> \'+\n'
    "    (c.project?esc(T('v2.clue_project',{v:c.project}))+' ':'')+\n"
    '    (c.ambiguous?\'<span class="tag t-videos">\'+esc(T(\'v2.clue_ambiguous\'))+\'</span>\':\'\')+\n'
    '    \'</span></div><div class="kv"><b>\'+esc(T(\'v2.clue_evidence\'))+\'</b><span>\'+\n'
    "    (c.evidence||[]).map(function(e){return esc(clueLine(e))}).join(' · ')+'</span></div>';\n"
    '}\n'
    'function loadAliases(){\n'
    "  api('/api/aliases',function(d){ALIASLIST=d.groups||[];renderAliases()});\n"
    '}\n'
    'function renderAliases(){\n'
    "  document.getElementById('aliasempty').style.display=ALIASLIST.length?'none':'';\n"
    "  document.getElementById('aliasstat').textContent=ALIASLIST.length?T('v2.alias_count',{n:ALIASLIST.length}):'"
    "';\n"
    "  document.getElementById('aliastb').innerHTML=ALIASLIST.map(function(g){\n"
    "    return '<tr><td>'+esc(T(g.kind==='project'?'v2.alias_kind_project':'v2.alias_kind_contact'))+'</td>'+\n"
    "      '<td>'+esc(g.canonical)+'</td><td>'+esc((g.aliases||[]).join(', ')||'—')+'</td>'+\n"
    "      '<td>'+esc(g.project||'—')+'</td>'+\n"
    '      \'<td class="act"><button data-ae="\'+esc(g.id)+\'">\'+esc(T(\'v2.alias_edit\'))+\'</button>\'+\n'
    '      \'<button data-ad="\'+esc(g.id)+\'">\'+esc(T(\'web.act_del\'))+\'</button></td></tr>\';\n'
    "  }).join('');\n"
    '}\n'
    'function aliasKindToggle(){\n'
    "  document.getElementById('aliasprojrow').style.display=\n"
    "    document.getElementById('aliaskind').value==='contact'?'':'none';\n"
    '}\n'
    'function openAliasModal(g){\n'
    '  ALIASEDIT=g?g.id:null;\n'
    "  document.getElementById('aliasmtitle').textContent=T(g?'v2.alias_edit':'v2.alias_new');\n"
    "  document.getElementById('aliaskind').value=(g&&g.kind==='project')?'project':'contact';\n"
    "  document.getElementById('aliascanonical').value=g?(g.canonical||''):'';\n"
    "  document.getElementById('aliasterms').value=g?((g.aliases||[]).join(', ')):'';\n"
    "  document.getElementById('aliasproject').value=g?(g.project||''):'';\n"
    "  document.getElementById('aliasnote').value=g?(g.note||''):'';\n"
    '  aliasKindToggle();\n'
    "  document.getElementById('aliasmask').classList.add('on');\n"
    '}\n'
    "function closeAliasModal(){document.getElementById('aliasmask').classList.remove('on');ALIASEDIT=null}\n"
    'function aliasForm(){\n'
    "  return {id:ALIASEDIT||'',\n"
    "    kind:document.getElementById('aliaskind').value,\n"
    "    canonical:document.getElementById('aliascanonical').value.trim(),\n"
    "    aliases:document.getElementById('aliasterms').value,\n"
    "    project:document.getElementById('aliasproject').value.trim(),\n"
    "    note:document.getElementById('aliasnote').value.trim()};\n"
    '}\n'
    'function afterAliasChange(){\n'
    '  closeAliasModal();loadAliases();loadA();loadB();loadSenders();\n'
    "  if(typeof renderRules==='function')renderRules();\n"
    '}\n'
    "document.getElementById('aliasadd').onclick=function(){openAliasModal(null)};\n"
    "document.getElementById('aliasload').onclick=loadAliases;\n"
    "document.getElementById('aliaskind').onchange=aliasKindToggle;\n"
    "document.getElementById('aliascancel').onclick=closeAliasModal;\n"
    "document.getElementById('aliasmask').onclick=function(e){if(e.target===this)closeAliasModal()};\n"
    "document.getElementById('aliassave').onclick=function(){\n"
)

_JS_V2_P4 = (
    '  var raw=aliasForm();\n'
    "  if(!raw.canonical){toast(T('v2.alias_canon_req'));return}\n"
    '  var groups=ALIASLIST.filter(function(g){return g.id!==raw.id});\n'
    '  groups.push(raw);\n'
    '  var btn=this;btn.disabled=true;\n'
    "  post('/api/aliases/save',{groups:groups},function(d){\n"
    '    btn.disabled=false;\n'
    "    if(!d.ok){toast(T('web.err_fail'));return}\n"
    "    toast(T('v2.alias_saved'));afterAliasChange();\n"
    '  },function(){btn.disabled=false});\n'
    '};\n'
    "document.getElementById('aliastb').addEventListener('click',function(e){\n"
    "  var ed=e.target.closest('[data-ae]'),dl=e.target.closest('[data-ad]');\n"
    '  if(ed){var g=ALIASLIST.filter(function(x){return x.id===ed.dataset.ae})[0];if(g)openAliasModal(g);return}\n'
    '  if(dl){\n'
    "    if(!confirm(T('v2.alias_del_confirm')))return;\n"
    "    post('/api/aliases/delete',{id:dl.dataset.ad},function(d){\n"
    "      if(!d.ok){toast(T('web.err_fail'));return}\n"
    "      toast(T('v2.alias_deleted'));afterAliasChange();\n"
    '    });\n'
    '  }\n'
    '});\n'
    '\n'
    '// ---- 空间分析 ----\n'
    'var DASH=null;\n'
    'function lvBadge(x){\n'
    "  var lv=x.level||'normal';\n"
    '  return \'<span class="lv lv-\'+lv+\'">\'+esc(T(\'v2.lv_\'+lv))+\'</span>\';\n'
    '}\n'
    'function cardsHTML(byCat){\n'
    '  return Object.keys(byCat).map(function(c){\n'
    '    var v=byCat[c];return \'<div class="card"><div class="'
    'k">\'+esc(T(\'cat.\'+c))+\'</div><div class="v">\'+v.count'
    '+\'</div><div class="s">\'+fmt(v.bytes)+\'</div></div>\'}).join(\'\');\n'
    '}\n'
    'function loadDash(){\n'
    "  api('/api/dashboard',function(d){\n"
    '    DASH=d;\n'
    "    document.getElementById('dashstat').textContent=T('v2.src_total')+' '+d.src_total_count+' · '+fmt(d.src_to"
    "tal_bytes)+' ｜ '+T('v2.dash_total')+' '+d.total_count+' · '+fmt(d.total_bytes);\n"
    '    // 源目录（只读）\n'
    "    document.getElementById('srchint').textContent=T('v2.src_accounts')+': '+(d.src_accounts||[]).join(', ');\n"
    "    document.getElementById('srccards').innerHTML=cardsHTML(d.src_by_cat);\n"
    "    document.getElementById('srcbig').innerHTML=(d.src_big||[]).map(function(x){\n"
    '      return \'<tr><td class="name" title="\'+esc(x.rel||x'
    '.path)+\'">\'+esc(x.name)+\'</td><td class="mut">\'+esc(x.'
    'account||\'\')+\'</td><td><span class="tag t-\'+x.cat+\'">\''
    '+esc(T(\'cat.\'+x.cat))+\'</span></td><td class="num mut">\''
    '+fmt(x.size)+\'</td><td>\'+lvBadge(x)+\'</td></tr>\'}).joi'
    'n(\'\')||\'<tr><td colspan="5" class="mut">—</td></tr>\';\n'
    "    document.getElementById('srcsafe').innerHTML=(d.src_safe||[]).map(function(x){\n"
    '      return \'<tr><td class="name" title="\'+esc(x.rel||x'
    '.path)+\'">\'+esc(x.name)+\'</td><td class="num mut">\'+fm'
    't(x.size)+\'</td><td class="mut" style="word-break:break-a'
    'll">\'+esc(x.rel||x.path)+\'</td></tr>\'}).join(\'\')||\'<t'
    'r><td colspan="3" class="mut">—</td></tr>\';\n'
    '    // 归档目录（可清理）\n'
    "    document.getElementById('dashcards').innerHTML=cardsHTML(d.by_cat);\n"
    "    document.getElementById('dashbig').innerHTML=d.big.map(function(x,i){\n"
    '      return \'<tr><td><input type="checkbox" class="big-'
    'cb" data-i="\'+i+\'"></td><td class="name" title="\'+esc('
    'x.rel)+\'">\'+esc(x.name)+\'</td><td><span class="tag t-\'+x'
    '.cat+\'">\'+esc(T(\'cat.\'+x.cat))+\'</span></td><td>\'+lvBa'
    'dge(x)+\'</td><td class="num mut">\'+fmt(x.size)+\'</td><'
    'td class="mut">\'+fmtTime(x.mtime)+\'</td><td><button data'
    '-d="\'+esc(x.path)+\'">\'+esc(T(\'v2.detail\'))+\'</button></td></tr>\'}).join(\'\');\n'
    "    document.getElementById('dashrisk').innerHTML=d.risk.map(function(x,i){\n"
    '      return \'<tr><td><input type="checkbox" class="risk'
    '-cb" data-i="\'+i+\'"></td><td class="name" title="\'+esc'
    '(x.rel)+\'">\'+esc(x.name)+\'</td><td>\'+lvBadge(x)+\'</td'
    '><td class="num mut">\'+fmt(x.size)+\'</td><td class="mut" '
    'style="word-break:break-all">\'+esc(x.rel)+\'</td></tr>\'}).join(\'\');\n'
    "    document.getElementById('dashdups').innerHTML=d.dups.map(function(g,gi){\n"
    '      return \'<div class="dupgrp"><b>\'+esc(T(\'v2.dash_dup'
    's\'))+\' · \'+g.length+\' × \'+fmt(g[0].size)+\'</b>\'+g.map'
    '(function(x,i){\n'
    '        return \'<label><input type="checkbox" class="dup-cb'
    '" data-g="\'+gi+\'" data-i="\'+i+\'"\'+(i?\' checked\':\'\')'
    '+\'> \'+esc(x.name)+\' <span class="mut">\'+esc(x.rel)+\'</sp'
    'an></label>\'}).join(\'\')+\'</div>\'}).join(\'\')||\'<div cla'
    'ss="hint">—</div>\';\n'
    "    document.getElementById('dashstat').textContent+=' · '+T('v2.dash_dup_waste')+' '+fmt(d.dup_waste);\n"
    "    api('/api/trash/list',function(t){\n"
    '      OPLOGS=t.reports||[];\n'
    '      renderOpLog();\n'
    "      document.getElementById('dashreports').innerHTML=(OPLOGS.filter(function(r){return ['trash','restore','p"
    "urge'].indexOf(r.action)>=0})).map(function(r){\n"
    "        return '<div>'+esc(r.time)+' · '+esc(T('v2.act_'+(r.action||'other')))+' · '+(r.moved||[]).length+' · "
    "'+fmt(r.bytes)+'</div>'\n"
    "      }).join('')||'<div>—</div>';\n"
    '    });\n'
    "    api('/api/stats',function(s){\n"
    "      var order=['scan','export','apply','trash','restore','purge','search','star','tag'];\n"
    '      var ev=s.events||{};\n'
    "      document.getElementById('dashstats').innerHTML=order.filter(function(k){return ev[k]}).map(function(k){\n"
    '        return \'<div class="card"><div class="k">\'+esc(T'
    '(\'v2.ev_\'+k))+\'</div><div class="v">\'+ev[k]+\'</div></d'
    "iv>'\n"
    '      }).join(\'\')||\'<div class="hint">—</div>\';\n'
    '    });\n'
)

_JS_V2_P5 = (
    '  });\n'
    '}\n'
    'var OPLOGS=[];\n'
    'function renderOpLog(){\n'
    "  var f=document.getElementById('logfilter').value;\n"
    '  var rs=OPLOGS.filter(function(r){return !f||r.action===f});\n'
    "  document.getElementById('dashoplog').innerHTML=rs.map(function(r){\n"
    "    var act=T('v2.act_'+(r.action||'other'));\n"
    "    return '<div>'+esc(r.time)+' · '+esc(act)+' · '+(r.moved||[]).length+' · '+fmt(r.bytes)+'</div>'\n"
    "  }).join('')||'<div>—</div>';\n"
    '}\n'
    "document.getElementById('logfilter').addEventListener('change',renderOpLog);\n"
    "document.getElementById('dashload').onclick=loadDash;\n"
    'function cleanFromDash(paths){\n'
    "  if(!paths.length){toast(T('web.toast_no_sel'));return}\n"
    "  if(!confirm(T('v2.risk_body')))return;\n"
    "  post('/api/trash/app',{paths:paths,reason:'dashboard'},function(d){if(d.ok){toast(T('web.toast_trashed',{n:d"
    ".n}));loadDash();loadA()}else toast(d.error||T('web.err_fail'))});\n"
    '}\n'
    "document.getElementById('bigclean').onclick=function(){var p=[];document.querySelectorAll('.big-cb:checked').f"
    'orEach(function(c){p.push(DASH.big[+c.dataset.i].path)});cleanFromDash(p)};\n'
    "document.getElementById('riskclean').onclick=function(){var p=[];document.querySelectorAll('.risk-cb:checked')"
    '.forEach(function(c){p.push(DASH.risk[+c.dataset.i].path)});cleanFromDash(p)};\n'
    "document.getElementById('dupclean').onclick=function(){\n"
    "  var p=[];document.querySelectorAll('.dup-cb:checked').forEach(function(c){p.push(DASH.dups[+c.dataset.g][+c."
    'dataset.i].path)});cleanFromDash(p);\n'
    '};\n'
    "document.getElementById('dashbig').addEventListener('click',function(e){var b=e.target.closest('button[data-d]"
    "');if(b){var x=DASH.big.filter(function(y){return y.path===b.dataset.d})[0];if(x){x.local=true;openDetail(x)}}"
    '});\n'
    "document.getElementById('dashrisk').addEventListener('click',function(e){var b=e.target.closest('button[data-d"
    "]');if(b){var x=DASH.risk.filter(function(y){return y.path===b.dataset.d})[0];if(x){x.local=true;openDetail(x)"
    '}}});\n'
    "['big-cb','risk-cb','dup-cb'].forEach(function(cls){\n"
    "  document.addEventListener('change',function(e){\n"
    '    if(e.target.classList.contains(cls)){\n'
    "      document.getElementById('bigclean').disabled=!document.querySelector('.big-cb:checked');\n"
    "      document.getElementById('riskclean').disabled=!document.querySelector('.risk-cb:checked');\n"
    "      document.getElementById('dupclean').disabled=!document.querySelector('.dup-cb:checked');\n"
    '    }\n'
    '  });\n'
    '});\n'
    '\n'
    '// ---- 回收站 ----\n'
    'var TRASH=null;\n'
    'function loadTrash(){\n'
    "  api('/api/trash/list',function(d){\n"
    '    TRASH=d.items||[];\n'
    '    var sel=new Set();\n'
    "    document.getElementById('trashlist').innerHTML=TRASH.map(function(t,i){\n"
    '      return \'<div class="trashitem"><div class="tt"><in'
    'put type="checkbox" class="tr-cb" data-i="\'+i+\'"> \'+es'
    'c(t.id)+\' <span class="tm">\'+esc(t.time)+\' · \'+t.files'
    '.length+\' 个 · \'+fmt(t.files.reduce(function(a,x){return '
    "a+x.size},0))+'</span></div>'+\n"
    '        t.files.map(function(x){return \'<label>· \'+esc('
    'x.name)+\' <span class="tm">← \'+esc(x.orig)+\'</span></la'
    'bel>\'}).join(\'\')+\'</div>\'}).join(\'\')||\'<div class="e'
    'mpty" data-i18n="v2.trash_empty">\'+esc(T(\'v2.trash_empty\')'
    ")+'</div>';\n"
    "    document.getElementById('trashstat').textContent=TRASH.length+' 组';\n"
    "    document.getElementById('trashrestore').disabled=true;\n"
    "    document.getElementById('trashpurge').disabled=true;\n"
    '  });\n'
    '}\n'
    "document.getElementById('trashload').onclick=loadTrash;\n"
    "document.addEventListener('change',function(e){\n"
    "  if(e.target.classList.contains('tr-cb')){\n"
    "    var any=!!document.querySelector('.tr-cb:checked');\n"
    "    document.getElementById('trashrestore').disabled=!any;\n"
    "    document.getElementById('trashpurge').disabled=!any;\n"
    '  }\n'
    '});\n'
    "document.getElementById('trashrestore').onclick=function(){\n"
    "  var ids=[];document.querySelectorAll('.tr-cb:checked').forEach(function(c){ids.push(TRASH[+c.dataset.i].id)}"
    ');\n'
    '  if(!ids.length)return;\n'
    "  post('/api/trash/restore',{ids:ids},function(d){if(d.ok){toast(T('v2.restore_ok',{n:d.n}));loadTrash();loadA"
    "()}else toast(d.error||T('web.err_fail'))});\n"
    '};\n'
    "document.getElementById('trashpurge').onclick=function(){\n"
    "  var ids=[];document.querySelectorAll('.tr-cb:checked').forEach(function(c){ids.push(TRASH[+c.dataset.i].id)}"
    ');\n'
    '  if(!ids.length)return;\n'
    "  if(!confirm(T('v2.confirm_purge')))return;\n"
    "  dangerConfirm('trash_purge',ids,function(tok){\n"
    "    post('/api/trash/purge',{ids:ids,confirm_token:tok},function(d){if(d.ok){toast(T('web.toast_trashed',{n:d."
    "n}));loadTrash()}else toast(d.error||T('web.err_fail'))});\n"
    '  });\n'
    '};\n'
    '\n'
    '// ---- P2: 内容检索 / OCR 索引 ----\n'
    "var IDX=null,CRES=[],CQUERY='',CSEL=new Set(),CREIMB=null,CCPACK=null;\n"
    'function setIndexUI(st){\n'
    '  IDX=st||{};\n'
    '  var running=!!IDX.running;\n'
    "  var pb=document.getElementById('idxpause'),cb=document.getElementById('idxcancel');\n"
    '  pb.disabled=!running;cb.disabled=!running;\n'
    "  pb.textContent=T(IDX.paused?'v2.scan_resume':'v2.scan_pause');\n"
    '  var pct=IDX.total?Math.round(IDX.done*100/IDX.total):0;\n'
)

_JS_V2_P6 = (
    "  document.getElementById('idxprog-in').style.width=((running||IDX.phase==='done')?pct:0)+'%';\n"
    "  document.getElementById('idxprog-txt').textContent=IDX.total?(IDX.done+'/'+IDX.total+' · '+pct+'%'):(IDX.mes"
    "sage||'');\n"
    "  var hint=T('v2.index_hint',{indexed:IDX.indexed||0,engine:IDX.engine||'-'});\n"
    "  if(IDX.ocr_fail)hint+=' · '+T('v2.ocr_fail_hint',{n:IDX.ocr_fail});\n"
    "  document.getElementById('indexhint').textContent=hint;\n"
    "  document.getElementById('idxstat').textContent=IDX.message||'';\n"
    '}\n'
    "function loadIndexStatus(){api('/api/index/status',setIndexUI)}\n"
    'function pollIndex(){\n'
    "  api('/api/index/status',function(d){\n"
    '    setIndexUI(d);\n'
    '    if(d.running){setTimeout(pollIndex,700)}\n'
    "    else if(d.phase==='done'){toast(d.message||T('v2.index_done'));searchContent()}\n"
    "    else if(d.phase==='error'){toast(d.message||T('web.err_fail'))}\n"
    '  });\n'
    '}\n'
    'function highlight(s){\n'
    "  var out=esc(s||'');\n"
    '  CQUERY.split(/\\s+/).filter(Boolean).forEach(function(t){\n'
    "    try{out=out.replace(new RegExp('('+t.replace(/[.*+?^$"
    "{}()|[\\]\\\\]/g,'\\\\$&')+')','gi'),'<mark>$1</mark>')}ca"
    'tch(e){}\n'
    '  });\n'
    '  return out;\n'
    '}\n'
    'function renderC(){\n'
    "  var tb=document.getElementById('tc');\n"
    "  document.getElementById('ec').style.display=CRES.length?'none':'';\n"
    '  tb.innerHTML=CRES.map(function(x){\n'
    "    var cls=x.source==='ocr'?'t-videos':(x.source==='pdf'||x.source==='pdf-ocr')?'t-documents':'t-images';\n"
    "    var inv=x.invoice||null,ok=!!(inv&&inv.eligible);\n"
    "    var pdfm=((x.source==='pdf'||x.source==='pdf-ocr')&&(x.pages||x.title||(x.hp&&x.hp.length)))?('<div class=\"mut\" style=\"font-size:11px\">'+(x.pages?T('v2.pdf_pages',{n:x.pages}):'')+(x.pages&&x.title?' · ':'')+esc(x.title||'')+((x.pages||x.title)&&(x.hp&&x.hp.length)?' · ':'')+(x.hp&&x.hp.length?T('v2.pdf_hits',{p:x.hp.join(',')}):'')+'</div>'):'';\n"
    "    var meta=ok?('<div class=\"mut\" style=\"font-size:11px\">'+esc(invMoney(inv.amount||0))+' · '+esc(inv.group||inv.month||'')+'</div>'):'';\n"
    "    return '<tr><td><input type=\"checkbox\" class=\"ccsel\" data-cc=\"'+esc(x.path)+'\"'+(ok?(CSEL.has(x.path)?' checked':''):' disabled')+'></td>'+\n"
    '      \'<td class="name" title="\'+esc(x.path)+\'">\'+esc(x.name)+meta+\'</td>\'+\n'
    '      \'<td class="snippet">\'+highlight(x.snippet)+\'</td>\'+\n'
    '      \'<td><span class="tag \'+cls+\'">\'+esc(T(\'v2.src_\'+x.source))+\'</span></td>\'+\n'
    '      \'<td><span class="tag t-\'+esc(x.cat)+\'">\'+esc(T(\'cat.\'+x.cat))+\'</span></td>\'+\n'
    '      \'<td class="num">\'+fmt(x.size)+\'</td><td class="mut">\'+fmtTime(x.mtime)+\'</td>\'+\n'
    '      \'<td class="act"><button data-cd="\'+esc(x.path)+\'"'
    '>\'+esc(T(\'v2.detail\'))+\'</button><button data-co="\'+es'
    'c(x.path)+\'">\'+esc(T(\'v2.open_one\'))+\'</button><button '
    'data-cr="\'+esc(x.path)+\'">\'+esc(T(\'v2.locate\'))+\'</butt'
    "on></td></tr>';\n"
    "  }).join('');\n"
    '  renderCC();\n'
    '}\n'
    'function ccSelStats(){\n'
    "  var groups={},amt=0,n=0;\n"
    '  CRES.forEach(function(x){\n'
    '    var v=x.invoice;\n'
    "    if(!v||!v.eligible||!CSEL.has(x.path))return;\n"
    '    n++;\n'
    "    if(v.role!=='attachment')amt+=(v.amount||0);\n"
    "    var g=v.group_name||v.group||v.month||'';\n"
    '    groups[g]=1;\n'
    '  });\n'
    "  return {n:n,g:Object.keys(groups).length,amount:Math.round(amt*100)/100};\n"
    '}\n'
    'function renderCC(){\n'
    "  var r=(CREIMB&&CREIMB.reimbursable)||{count:0,amount:0,groups:[]};\n"
    '  var s=ccSelStats();\n'
    "  var sum=document.getElementById('ccsum');\n"
    "  sum.textContent=s.n?T('v2.cc_sel_sum',{n:s.n,g:s.g,m:invMoney(s.amount)}):\n"
    "    (r.count?T('v2.cc_all_sum',{n:r.count,m:invMoney(r.amount)}):'');\n"
    "  var elig=CRES.filter(function(x){return x.invoice&&x.invoice.eligible});\n"
    '  var picked=elig.filter(function(x){return CSEL.has(x.path)}).length;\n'
    "  var hd=document.getElementById('cchdr');\n"
    '  if(hd){hd.checked=!!(elig.length&&picked===elig.length);hd.indeterminate=picked>0&&picked<elig.length}\n'
    "  var bar=document.getElementById('ccgroups');\n"
    '  if(bar){\n'
    '    bar.innerHTML=(r.groups||[]).map(function(g){\n'
    "      var ps=g.paths||[];\n"
    '      var on=!!ps.length&&ps.every(function(p){return CSEL.has(p)});\n'
    "      return '<button type=\"button\" class=\"ccgrp\" data-ccg=\"'+esc(g.name)+'\">'+(on?'✓ ':'')+esc(g.name)+' ('+g.count+')</button> ';\n"
    "    }).join('');\n"
    '  }\n'
    '}\n'
    "document.getElementById('tc').onchange=function(e){\n"
    "  var c=e.target.closest('[data-cc]');if(!c||c.disabled)return;\n"
    '  if(c.checked)CSEL.add(c.dataset.cc);else CSEL.delete(c.dataset.cc);\n'
    '  renderC();\n'
    '};\n'
    "document.getElementById('cchdr').onchange=function(){\n"
    '  var on=this.checked;\n'
    '  CRES.forEach(function(x){if(x.invoice&&x.invoice.eligible){if(on)CSEL.add(x.path);else CSEL.delete(x.path)}});\n'
    '  renderC();\n'
    '};\n'
    "document.getElementById('ccgroups').onclick=function(e){\n"
    "  var b=e.target.closest('[data-ccg]');if(!b)return;\n"
    "  var gs=(CREIMB&&CREIMB.reimbursable&&CREIMB.reimbursable.groups)||[];\n"
    '  var g=gs.filter(function(x){return x.name===b.dataset.ccg})[0];\n'
    '  if(!g)return;\n'
    '  var ps=g.paths||[];\n'
    '  var all=!!ps.length&&ps.every(function(p){return CSEL.has(p)});\n'
    '  ps.forEach(function(p){if(all)CSEL.delete(p);else CSEL.add(p)});\n'
    '  renderC();\n'
    '};\n'
    "document.getElementById('tc').onclick=function(e){\n"
    "  var d=e.target.closest('[data-cd]'),o=e.target.closest('[data-co]'),r=e.target.closest('[data-cr]');\n"
    '  if(d){\n'
    '    var x=CRES.filter(function(y){return y.path===d.dataset.cd})[0];\n'
    '    if(x)openDetail({path:x.path,name:x.name,size:x.size,mtime:x.mtime,sender:x.sender,tags:[],local:true,cat:'
    'x.cat});\n'
    "  }else if(o){post('/api/open',{path:o.dataset.co},function(z){if(!z.ok)toast(z.error||T('web.err_open'))})}\n"
    "  else if(r){post('/api/reveal',{path:r.dataset.cr},function(z){if(!z.ok)toast(z.error||T('web.err_locate'))})"
    '}\n'
    '};\n'
    "document.getElementById('idxstart').onclick=function(){\n"
    "  post('/api/index/start',{include_sources:document.getElementById('idxsrc').checked,"
    "sidecar:document.getElementById('idxsidecar').checked},function(d){\n"
    "    toast(d.started?T('v2.index_started'):T('v2.index_running'));\n"
    '    pollIndex();\n'
    '  });\n'
    '};\n'
    "document.getElementById('idxexport').onclick=function(){downloadAPI('/api/index/library.html','wfo-library-index.html')};\n"
    "document.getElementById('idxpause').onclick=function(){\n"
    '  var paused=!(IDX&&IDX.paused);\n'
    "  post('/api/index/pause',{paused:paused},function(){pollIndex()});\n"
    '};\n'
    "document.getElementById('idxcancel').onclick=function(){post('/api/index/cancel',{},function(){pollIndex()})};\n"
    "document.getElementById('qcsearch').onclick=function(){searchContent()};\n"
    "document.getElementById('qc').onkeydown=function(e){if(e.key==='Enter')searchContent()};\n"
    "document.getElementById('qcclear').onclick=function(){document.getElementById('qc').value='';CRES=[];CQUERY='';CSEL.clear();CREIMB=null;CCPACK=null;"
    "renderC();document.getElementById('ccount').textContent='';document.getElementById('ccsum').textContent=''};\n"
    'function searchContent(){\n'
    "  CQUERY=document.getElementById('qc').value.trim();\n"
    "  if(!CQUERY){CRES=[];CSEL.clear();CREIMB=null;CCPACK=null;renderC();document.getElementById('ccount').textContent='';document.getElementById('ccsum').textContent='';return}\n"
    "  api('/api/content/search?q='+encodeURIComponent(CQUERY),function(d){\n"
    '    CRES=d.results||[];CREIMB=d;\n'
    '    var eligible=(d.reimbursable&&d.reimbursable.paths)||[];\n'
    '    CSEL=new Set(eligible.filter(function(p){return CSEL.has(p)}));\n'
    "    document.getElementById('ccount').textContent=T('v2.content_count',{n:d.count||0});\n"
    '    renderC();\n'
    '  });\n'
    '}\n'
    "function ccPicked(){\n"
    "  if(CSEL.size)return Array.from(CSEL);\n"
    '  var has=(CREIMB&&CREIMB.reimbursable&&CREIMB.reimbursable.count)||0;\n'
    "  toast(has?T('v2.cc_pick_first'):T('v2.cc_no_eligible'));\n"
    '  return null;\n'
    '}\n'
    "document.getElementById('ccpack').onclick=function(){\n"
    '  var paths=ccPicked();if(paths)openInvPack(paths);\n'
    '};\n'
    "document.getElementById('ccexport').onclick=function(){\n"
    '  var paths=ccPicked();if(!paths)return;\n'
    "  var tid=TPLACTIVE&&TPLACTIVE.template?TPLACTIVE.template.id:'';\n"
    "  if(tid&&!(TPLACTIVE.candidates||[]).some(function(x){return paths.indexOf(x.path)>=0}))tid='';\n"
    "  downloadPostAPI('/api/invoice/checklist',{paths:paths,format:'html',template_id:tid},\n"
    "    function(fn){toast(T('v2.cc_export_done',{name:fn}))});\n"
    '};\n'
    "var ls=document.getElementById('langsel');ls.value=LANG;\n"
    "ls.onchange=function(){post('/api/lang',{lang:this.value},function(d){if(!d.ok){toast(T('web.err_request'));re"
    'turn}LANG=d.lang;applyI18n()})};\n'
    'setupSort();\n'
    "pageCtl('a');pageCtl('b');\n"
    '// ---- 大屏左侧统计区块折叠 ----\n'
    'function setAsideCollapsed(v){\n'
    "  document.body.classList.toggle('aside-collapsed',!!v);\n"
    "  try{localStorage.setItem('wdm_aside_collapsed',v?'1':'0')}catch(e){}\n"
    '}\n'
    '(function(){\n'
    "  var saved=false;try{saved=localStorage.getItem('wdm_aside_collapsed')==='1'}catch(e){}\n"
    '  setAsideCollapsed(saved);\n'
    "  document.getElementById('symcollapse').onclick=function(){setAsideCollapsed(true)};\n"
    "  document.querySelector('.sym-expand').onclick=function(){setAsideCollapsed(false)};\n"
    '})();\n'
    'mrInit();\n'
    '// ---- v2.6 加密保险箱 ----\n'
    'var VAULT=null;\n'
    'function renderVault(){\n'
    '  var unlocked=VAULT&&VAULT.unlocked;\n'
    "  var init=document.getElementById('vinit'),unlock=document.getElementById('vunlock'),\n"
    "      lock=document.getElementById('vlock'),addrow=document.getElementById('vaultaddrow'),\n"
)

_JS_V2_P7 = (
    "      pwd=document.getElementById('vpwd'),pwd2=document.getElementById('vpwd2');\n"
    "  var st=document.getElementById('vstat');\n"
    "  if(!VAULT||!VAULT.exists){st.textContent=T('v2.vault_uninitialized');init.style.display='';unlock.style.disp"
    "lay='none';lock.style.display='none';addrow.style.display='none';pwd2.style.display='';pwd2.value=''}\n"
    "  else if(unlocked){st.textContent=T('v2.vault_unlocked')+' · '+T('v2.vault_count',{n:VAULT.count});init.style"
    ".display='none';unlock.style.display='none';lock.style.display='';addrow.style.display='';pwd.value='';pwd2.va"
    "lue='';pwd2.style.display='none'}\n"
    "  else{st.textContent=T('v2.vault_locked');init.style.display='none';unlock.style.display='';lock.style.displa"
    "y='none';addrow.style.display='none';pwd2.value='';pwd2.style.display='none'}\n"
    '  var items=(VAULT&&VAULT.items)||[];\n'
    "  document.getElementById('vlist').innerHTML=items.map(function(x,i){\n"
    '    return \'<tr><td class="mut">\'+esc(x.added)+\'</td><td'
    ' class="name" title="\'+esc(x.origin||\'\')+\'">\'+esc(x.na'
    'me)+\'</td><td class="mut num">\'+fmt(x.size)+\'</td><td>\'+\n'
    '      \'<button data-vo="\'+i+\'">\'+esc(T(\'v2.vault_open\'))+\'</button> \'+\n'
    '      \'<button data-ve="\'+i+\'">\'+esc(T(\'v2.vault_export\'))+\'</button> \'+\n'
    '      \'<button data-vd="\'+i+\'">\'+esc(T(\'v2.vault_delete\'))+\'</button></td></tr>\'\n'
    "  }).join('');\n"
    "  document.getElementById('vempty').style.display=items.length?'none':'block';\n"
    '}\n'
    "function loadVault(){api('/api/vault/status',function(s){\n"
    '  VAULT=s;\n'
    "  if(s.unlocked){api('/api/vault/list',function(d){VAULT.items=d.items||[];renderVault()})}\n"
    '  else{VAULT.items=[];renderVault()}\n'
    '})}\n'
    "document.getElementById('vinit').onclick=function(){\n"
    "  var p=document.getElementById('vpwd').value;\n"
    "  var p2=document.getElementById('vpwd2').value;\n"
    "  if(p.length<6){toast(T('v2.vault_weak'));return}\n"
    "  if(p!==p2){toast(T('v2.vault_pwd_mismatch'));return}\n"
    "  post('/api/vault/init',{password:p},function(d){if(d.ok){toast(T('v2.vault_init_ok'));loadVault()}else toast"
    "(d.error||T('web.err_fail'))});\n"
    '};\n'
    "document.getElementById('vunlock').onclick=function(){\n"
    "  var p=document.getElementById('vpwd').value;\n"
    "  post('/api/vault/unlock',{password:p},function(d){if(d.ok){toast(T('v2.vault_unlock_ok',{n:d.count}));loadVa"
    "ult()}else toast(d.error||T('web.err_fail'))});\n"
    '};\n'
    "document.getElementById('vlock').onclick=function(){\n"
    "  post('/api/vault/lock',{},function(d){if(d.ok){toast(T('v2.vault_lock_ok'));loadVault()}});\n"
    '};\n'
    "document.getElementById('vaddsel').onclick=function(){\n"
    '  var paths=Array.from(SEL);\n'
    "  if(!paths.length){toast(T('web.toast_no_sel'));return}\n"
    "  post('/api/vault/add',{paths:paths},function(d){\n"
    "    if(d.ok){toast(T('v2.vault_added_n',{n:d.n}));SEL.clear();loadVault();renderA()}\n"
    "    else toast(d.error||T('web.err_fail'));\n"
    '  });\n'
    '};\n'
    "document.getElementById('vlist').addEventListener('click',function(e){\n"
    '  var items=(VAULT&&VAULT.items)||[];\n'
    "  var o=e.target.getAttribute('data-vo'),x=e.target.getAttribute('data-ve'),dl=e.target.getAttribute('data-vd'"
    ');\n'
    "  if(o!==null&&o!==undefined){post('/api/vault/open',{id:items[+o].id},function(d){if(!d.ok)toast(d.error||T('"
    "web.err_open'))});return}\n"
    '  if(x!==null&&x!==undefined){\n'
    "    var dest=prompt(T('v2.vault_select_dest'),'');\n"
    '    if(!dest)return;\n'
    "    post('/api/vault/export',{id:items[+x].id,dest:dest},function(d){if(d.ok)toast(d.path);else toast(d.error|"
    "|T('web.err_fail'))});\n"
    '    return;\n'
    '  }\n'
    '  if(dl!==null&&dl!==undefined){\n'
    '    var it=items[+dl];\n'
    "    if(!confirm(T('v2.vault_delete_confirm',{name:it.name})))return;\n"
    "    dangerConfirm('vault_delete',it.id,function(tok){\n"
    "      post('/api/vault/delete',{id:it.id,confirm_token:tok},function(d){if(d.ok)loadVault();else toast(d.error"
    "||T('web.err_fail'))});\n"
    '    });\n'
    '  }\n'
    '});\n'
    '// ---- v2.7 / v2.10 发票台账与一键报销包 ----\n'
    'var INVLIST=[],INVLEDGER={},INVSEL=new Set();\n'
    "var DOC_TYPE_KEYS={invoice:'v2.dt_invoice',receipt:'v2.dt_receipt',contract:'v2.dt_contract',statement:'v2.dt_"
    "statement',reimbursement:'v2.dt_reimbursement',other:'v2.dt_other'};\n"
    "function invMoney(v){return (typeof v==='number')?('¥'+v.toFixed(2)):''}\n"
    'function invFiltered(){\n'
    "  var mo=document.getElementById('invmonth').value;\n"
    "  var dt=document.getElementById('invdoctype').value;\n"
    "  var st=document.getElementById('invstatusf').value;\n"
    "  var dup=document.getElementById('invonlydup').checked;\n"
    "  var rev=document.getElementById('invonlyreview').checked;\n"
    '  return INVLIST.filter(function(x){\n'
    '    if(mo&&x.month!==mo)return false;\n'
    "    if(dt&&(x.doc_type||'other')!==dt)return false;\n"
    '    if(st&&x.status!==st)return false;\n'
    '    if(dup&&!x.dup_of)return false;\n'
    '    if(rev&&!x.needs_review)return false;\n'
    '    return true;\n'
    '  });\n'
    '}\n'
    'function invFillMonths(){\n'
    "  var sel=document.getElementById('invmonth'),cur=sel.value;\n"
    '  var ms=(INVLEDGER.by_month||[]).map(function(x){return x.month});\n'
    '  sel.innerHTML=\'<option value="">\'+esc(T(\'v2.inv_month_all\'))+\'</option>\'+ms.map(function(m){\n'
    '    return \'<option value="\'+esc(m)+\'">\'+esc(m)+\'</option>\';\n'
    "  }).join('');\n"
    "  sel.value=(ms.indexOf(cur)>=0)?cur:'';\n"
    '}\n'
    'function renderInvoices(){\n'
)

_JS_V2_P8 = (
    '  var led=INVLEDGER||{},rows=invFiltered();\n'
    '  var cards=[\n'
    "    [T('v2.inv_sum_due'),invMoney(led.reimbursable_amount||0),T('v2.inv_fcount',{n:led.reimbursable_count||0})"
    '],\n'
    "    [T('v2.inv_sum_total'),invMoney(led.total_amount||0),T('v2.inv_doc_count',{n:led.count||0})],\n"
    "    [T('v2.inv_sum_dup'),String(led.dup_count||0),invMoney(led.dup_waste||0)],\n"
    "    [T('v2.inv_sum_review'),String(led.review_count||0),'']\n"
    '  ];\n'
    "  document.getElementById('invsum').innerHTML=cards.map(function(c){\n"
    '    return \'<div class="card"><div class="k">\'+esc(c[0])+\'</div><div class="v">\'+esc(c[1])+\'</div>\'+\n'
    '      (c[2]?\'<div class="s">\'+esc(c[2])+\'</div>\':\'\')+\'</div>\';\n'
    "  }).join('');\n"
    '  var byPath={};INVLIST.forEach(function(x){if(x.path)byPath[x.path]=x});\n'
    "  var tb=document.getElementById('invtb');\n"
    "  document.getElementById('invempty').style.display=rows.length?'none':'';\n"
    "  document.getElementById('invcount').textContent=rows.length?T('v2.inv_doc_count',{n:rows.length}):'';\n"
    "  document.getElementById('invmonth').options[0].textContent=T('v2.inv_month_all');\n"
    '  var selectable=rows.filter(function(x){return !x.undone});\n'
    "  document.getElementById('invhdr').checked=selectable.length>0&&selectable.every(function(x){return INVSEL.ha"
    's(x.path)});\n'
    '  tb.innerHTML=rows.map(function(x){\n'
    '    var amt=invMoney(x.amount),conf=(x.confidence||0);\n'
    "    var cc=conf>=80?'t-documents':(conf>=60?'t-images':'t-videos');\n"
    '    var review=x.needs_review?\' <span class="tag t-videos">\'+esc(T(\'v2.inv_review\'))+\'</span>\':\'\';\n'
    '    var dup=x.dup_of?\'<span class="tag t-videos" title="\'+esc(byPath[x.dup_of]?byPath[x.dup_of].name:x.dup_of)'
    '+\'">\'+esc(T(\'v2.inv_dup\'))+\'</span>\':\'\';\n'
    "    var stOpts=[['pending','v2.inv_st_pending'],['submitted','v2.inv_st_submitted'],\n"
    "      ['reimbursed','v2.inv_st_reimbursed'],['excluded','v2.inv_st_excluded']].map(function(p){\n"
    '      return \'<option value="\'+p[0]+\'"\'+(x.status===p['
    '0]?\' selected\':\'\')+\'>\'+esc(T(p[1]))+\'</option>\';\n'
    "    }).join('');\n"
    "    var dt=x.doc_type||'other',bf=x.biz_fields||{};\n"
    "    var dtLabel=T(DOC_TYPE_KEYS[dt]||'v2.dt_other');\n"
    "    var party=x.seller||bf.party||'',bno=x.biz_number||x.number||'';\n"
    '    var undone=x.undone?\' <span class="tag t-videos">\'+esc(T(\'v2.inv_undone\'))+\'</span>\':\'\';\n'
    '    var stCell=x.undone?esc(T(\'v2.inv_undone\')):\'<select'
    ' data-ivstat="\'+esc(x.path)+\'">\'+stOpts+\'</select>\';\n'
    '    return \'<tr><td><input type="checkbox" data-ivsel="\''
    '+esc(x.path)+\'"\'+(INVSEL.has(x.path)&&!x.undone?\' chec'
    "ked':'')+'></td>'+\n"
    '      \'<td class="name" title="\'+esc(x.path)+\'">\'+esc(x.name)+\'</td>\'+\n'
    '      \'<td class="num">\'+esc(amt)+\'</td>\'+\n'
    "      '<td>'+esc(x.date||'')+'</td><td>'+esc(bno)+'</td>'+\n"
    '      \'<td title="\'+esc(party)+\'">\'+esc(party)+\'</td>\'+\n'
    '      \'<td title="\'+esc(x.type||\'\')+\'">\'+esc(dtLabel)+\'</td>\'+\n'
    '      \'<td><span class="tag \'+cc+\'">\'+conf+\'</span>\'+review+\'</td>\'+\n'
    "      '<td>'+stCell+'</td>'+\n"
    "      '<td>'+dup+undone+'</td>'+\n"
    '      \'<td class="act"><button data-il="\'+esc(x.path)+\'">\'+esc(T(\'v2.inv_located\'))+\'</button>\'+\n'
    '        (x.undone?\'\':\'<button data-iu="\'+esc(x.path)+\'"'
    '>\'+esc(T(\'v2.undo_row\'))+\'</button>\')+\'</td></tr>\';\n'
    "  }).join('');\n"
    '  var parts=[];\n'
    '  (led.by_month||[]).slice(0,6).forEach(function(m){\n'
    '    parts.push(\'<div class="card"><div class="k">\'+esc('
    'm.month)+\'</div><div class="v">\'+esc(invMoney(m.amount)'
    ')+\n'
    '      \'</div><div class="s">\'+esc(T(\'v2.inv_fcount\',{n:m.count}))+\'</div></div>\');\n'
    '  });\n'
    '  (led.by_seller||[]).slice(0,6).forEach(function(s){\n'
    '    parts.push(\'<div class="card"><div class="k" title='
    '"\'+esc(s.seller)+\'">\'+esc(s.seller)+\'</div><div class="'
    'v">\'+esc(invMoney(s.amount))+\n'
    '      \'</div><div class="s">\'+esc(T(\'v2.inv_fcount\',{n:s.count}))+\'</div></div>\');\n'
    '  });\n'
    "  document.getElementById('invbreakdown').innerHTML=parts.join('');\n"
    '}\n'
    'function setInvoiceLedger(d){\n'
    '  INVLEDGER=d||{};INVLIST=INVLEDGER.items||[];\n'
    '  var keep=new Set(INVLIST.map(function(x){return x.path}));\n'
    '  INVSEL.forEach(function(p){if(!keep.has(p))INVSEL.delete(p)});\n'
    '  invFillMonths();renderInvoices();\n'
    '}\n'
    "function loadInvoices(){api('/api/invoice/ledger',setInvoiceLedger)}\n"
    'function invPackPlan(){\n'
    "  var sel=INVLIST.filter(function(x){return (CCPACK?CCPACK.indexOf(x.path)>=0:INVSEL.has(x.path))&&!x.undone&&!x.dup_of&&x.status==='pending'&&(x"
    '.amount||0)>0});\n'
    "  if(sel.length)return {paths:sel.map(function(x){return x.path}),month:'',items:sel,from_search:!!CCPACK};\n"
    "  var mo=document.getElementById('invmonth').value;\n"
    '  var auto=INVLIST.filter(function(x){\n'
    "    return !x.undone&&x.status==='pending'&&!x.dup_of&&(x.amount||0)>0&&(!mo||x.month===mo);\n"
    '  });\n'
    '  return {paths:[],month:mo,items:auto};\n'
    '}\n'
    'function openInvPack(override){\n'
    '  CCPACK=Array.isArray(override)?override:null;\n'
    '  var ts=TPLACTIVE&&TPLACTIVE.submission;\n'
    '  if(ts){var to=ts.output||{};\n'
    "    document.getElementById('invpackcsv').checked=!!to.csv;\n"
    "    document.getElementById('invpackhtml').checked=to.print_html!==false;\n"
    "    document.getElementById('invpackxlsx').checked=to.xlsx!==false;\n"
    "    if(ts.output.print_pdf===false)document.getElementById('invpackpdf').checked=false;\n"
    "    if(!document.getElementById('invpacktitle').value&&ts.title)document.getElementById('invpacktitle').value=ts.title}\n"
    '  var plan=invPackPlan();\n'
    '  var sum=0;plan.items.forEach(function(x){sum+=(x.amount||0)});\n'
    "  var total=invMoney(Math.round(sum*100)/100);\n"
    "  document.getElementById('invpackhint').textContent=CCPACK?T('v2.cc_from_search',{n:plan.items.length,m:total}):\n"
    "    (plan.paths.length?T('v2.inv_pack_sel'):\n"
    "    (plan.month?T('v2.inv_pack_month',{m:plan.month}):T('v2.inv_pack_auto')));\n"
    "  document.getElementById('invpackpv').textContent=T('v2.inv_pack_pv',{n:plan.items.length,m:total});\n"
    "  var ev=document.getElementById('invpackevent');\n"
    "  if(CCPACK&&!ev.value&&CREIMB&&CREIMB.reimbursable&&CREIMB.reimbursable.groups&&CREIMB.reimbursable.groups.length===1)ev.value=CREIMB.reimbursable.groups[0].name;\n"
    "  document.getElementById('invpackmask').classList.add('on');\n"
    '}\n'
    "document.getElementById('invscan').onclick=function(){\n"
    "  var b=this;b.disabled=true;b.textContent=T('v2.inv_scanning');\n"
    "  function done(){b.disabled=false;b.textContent=T('v2.inv_scan')}\n"
    "  post('/api/invoice/scan',{},function(d){\n"
    '    done();\n'
    "    if(!d.ok){toast(d.error||T('web.err_request'));return}\n"
    '    loadInvoices();\n'
)

_JS_V2_P9 = (
    "    toast(d.truncated?T('v2.inv_scanned_trunc',{n:d.scanned,t:d.total,m:d.found}):T('v2.inv_scanned',{n:d.scan"
    'ned,m:d.found}));\n'
    '  },done);\n'
    '};\n'
    'function downloadAPI(u,fn){\n'
    '  API(u,{headers:authHeaders()}).then(function(r){\n'
    '    if(r.status===401||r.status===403)throw {status:r.status};\n'
    '    if(!r.ok)throw 0;return r.blob()}).then(function(b){\n'
    "    var a=document.createElement('a'),url=URL.createObjectURL(b);\n"
    '    a.href=url;a.download=fn;document.body.appendChild(a);a.click();\n'
    '    setTimeout(function(){try{URL.revokeObjectURL(url)}catch(e){}a.remove()},1500);\n'
    '  }).catch(function(e){toast(reqErr(e),4200)});\n'
    '}\n'
    'function downloadPostAPI(u,body,cb){\n'
    "  API(u,{method:'POST',headers:authHeaders({'Content-Type':'application/json',\n"
    "    'X-CSRF-Token':CSRF}),body:JSON.stringify(body||{})}).then(function(r){\n"
    '    if(r.status===401||r.status===403)throw {status:r.status};\n'
    '    if(!r.ok)throw 0;\n'
    "    var cd=r.headers.get('Content-Disposition')||'';\n"
    "    var tag='filename*=UTF-8'+String.fromCharCode(39,39),i=cd.indexOf(tag);\n"
    "    var fn=i>=0?decodeURIComponent(cd.slice(i+tag.length).split(';')[0]):'reimburse-checklist.html';\n"
    '    return r.blob().then(function(b){return {blob:b,name:fn}});\n'
    '  }).then(function(o){\n'
    "    var a=document.createElement('a'),url=URL.createObjectURL(o.blob);\n"
    '    a.href=url;a.download=o.name;document.body.appendChild(a);a.click();\n'
    '    setTimeout(function(){try{URL.revokeObjectURL(url)}catch(e){}a.remove()},1500);\n'
    '    if(cb)cb(o.name);\n'
    "  }).catch(function(e){toast(reqErr(e),4200)});\n"
    '}\n'
    "document.getElementById('invreport').onclick=function(){downloadAPI('/api/invoice/report','invoice-report.html')};\n"
    "document.getElementById('invledgercsv').onclick=function(){downloadAPI('/api/invoice/ledger.csv','ledger.csv')};\n"
    "document.getElementById('invclear').onclick=function(){\n"
    "  if(!confirm(T('v2.inv_clear_confirm')))return;\n"
    "  post('/api/invoice/clear',{},function(d){if(d.ok){INVSEL.clear();setInvoiceLedger({items:[]})}});\n"
    '};\n'
    "document.getElementById('invpack').onclick=openInvPack;\n"
    "document.getElementById('invpackcancel').onclick=function(){CCPACK=null;document.getElementById('invpackmask').classList.r"
    "emove('on')};\n"
    "document.getElementById('invpackgo').onclick=function(){\n"
    '  var plan=invPackPlan();\n'
    "  if(!plan.items.length){toast(T('v2.inv_pack_no_valid'));return}\n"
    "  var p1=document.getElementById('invpackpwd').value;\n"
    "  var p2=document.getElementById('invpackpwd2').value;\n"
    "  if(p1!==p2){toast(T('v2.vault_pwd_mismatch'));return}\n"
    "  var tid=TPLACTIVE&&TPLACTIVE.template?TPLACTIVE.template.id:'';\n"
    "  if(tid&&!(TPLACTIVE.candidates||[]).some(function(x){return plan.paths.indexOf(x.path)>=0}))tid='';\n"
    "  if(tid&&TPLACTIVE.submission&&TPLACTIVE.submission.output&&TPLACTIVE.submission.output.encrypt&&p1.length<6){toast(T('v2.tpl_enc_need'));return}\n"
    "  var b=this;b.disabled=true;b.textContent=T('v2.inv_pack_working');\n"
    "  function done(){b.disabled=false;b.textContent=T('v2.inv_pack_go')}\n"
    "  post('/api/invoice/pack',{\n"
    "    paths:plan.paths,month:plan.month,title:document.getElementById('invpacktitle').value,\n"
    "    password:p1,include_csv:document.getElementById('invpackcsv').checked,\n"
    "    event:document.getElementById('invpackevent').value,\n"
    "    include_print_html:document.getElementById('invpackhtml').checked,\n"
    "    include_xlsx:document.getElementById('invpackxlsx').checked,\n"
    "    include_print_pdf:document.getElementById('invpackpdf').checked,\n"
    "    mark_submitted:document.getElementById('invpackmark').checked,template_id:tid\n"
    '  },function(d){\n'
    '    done();\n'
    "    if(!d.ok){toast(d.error||T('web.err_request'));return}\n"
    "    document.getElementById('invpackmask').classList.remove('on');\n"
    "    document.getElementById('invpackpwd').value='';document.getElementById('invpackpwd2').value='';\n"
    '    if(plan.from_search){CSEL.clear();CCPACK=null;renderC()}else if(plan.paths.length)INVSEL.clear();\n'
    "    toast(T('v2.inv_pack_done',{name:d.name,n:d.n}));\n"
    "    if(d.pdf_warn)toast(d.pdf_warn);\n"
    "    loadInvoices();loadShareHist();\n"
    '  },function(){done()});\n'
    '};\n'
    "['invmonth','invstatusf','invonlydup','invonlyreview'].forEach(function(id){\n"
    "  document.getElementById(id).addEventListener('change',renderInvoices);\n"
    '});\n'
    "document.getElementById('invhdr').addEventListener('change',function(){\n"
    '  var rows=invFiltered();\n'
    '  rows.forEach(function(x){if(this.checked)INVSEL.add(x.path);else INVSEL.delete(x.path)},this);\n'
    '  renderInvoices();\n'
    '});\n'
    "document.getElementById('invtb').addEventListener('change',function(e){\n"
    "  var s=e.target.closest('[data-ivsel]');\n"
    '  if(s){if(s.checked)INVSEL.add(s.dataset.ivsel);else INVSEL.delete(s.dataset.ivsel);return}\n'
    "  var st=e.target.closest('[data-ivstat]');\n"
    "  if(st)post('/api/invoice/status',{path:st.dataset.ivstat,status:st.value},function(d){\n"
    "    if(!d.ok){toast(d.error||T('web.err_request'));loadInvoices();return}\n"
    '    setInvoiceLedger(d.ledger);\n'
    "    toast(T('v2.inv_status_done'));\n"
    '  },function(){loadInvoices()});\n'
    '});\n'
    "document.getElementById('invtb').onclick=function(e){\n"
    "  var u=e.target.closest('[data-iu]');\n"
    '  if(u){undoMany([u.dataset.iu]);return}\n'
    "  var l=e.target.closest('[data-il]');\n"
    "  if(l)post('/api/reveal',{path:l.dataset.il},function(z){if(!z.ok)toast(z.error||T('web.err_locate'))});\n"
    '};\n'
    'applyI18n();\n'
    'loadA();\n'
    'loadSources();\n'
    'loadSenders();\n'
    'loadTags();\n'
    'loadIndexStatus();\n'
    'loadBackup();\n'
    'loadShareHist();\n'
    'loadRules();\n'
    'loadVault();\n'
    'loadInvoices();\n'
    'initTemplates();\n'
    'initClose();\n'
    "document.getElementById('bakdest').textContent=BACKUPROOT;\n"
    '// 支持 #a~#h 直接打开对应标签页\n'
    "(function(){var h=location.hash.replace('#','');if(h){var t=document.querySelector('.tab[data-t='+h+']');if(t)"
    't.click()}})();\n'
)

_JS_V2_P10 = (
    '// ---- 事项模板（第一刀：口径定义、存取与命中预览）----\n'
    "var TPLS=[],TPLSUM=[],TPLEDIT=null,TPLACTIVE=null;\n"
    "function tplSplit(s){return String(s||'').split(/[,，]/).map(function(x){return x.trim()}).filter(Boolean)}\n"
    "function tplParseReq(s){\n"
    "  return tplSplit(s).map(function(x){var p=x.split(':');return {doc_type:(p[0]||'invoice').trim(),label:(p[1]||'').trim(),min:Math.max(1,parseInt(p[2]||'1',10)||1)}}).filter(function(x){return x.doc_type})\n"
    "}\n"
    "function tplFormData(){\n"
    "  var g=function(id){return document.getElementById(id)};\n"
    "  return {name:g('tplname').value.trim(),months:g('tplmonths').value,\n"
    "    keywords:tplSplit(g('tplkeywords').value),sellers:tplSplit(g('tplsellers').value),\n"
    "    doc_types:tplSplit(g('tpldoctypes').value),amount_min:g('tplamin').value,\n"
    "    amount_max:g('tplamax').value,required_docs:tplParseReq(g('tplrequired').value),\n"
    "    attach_mode:g('tplattach').value,buyer:g('tplbuyer').value.trim(),\n"
    "    project:g('tplproject').value.trim(),note_tpl:g('tplnotetpl').value.trim(),\n"
    "    title_tpl:g('tpltitletpl').value.trim(),\n"
    "    output:{print_html:g('tplouthtml').checked,xlsx:g('tploutxlsx').checked,\n"
    "      csv:g('tploutcsv').checked,encrypt:g('tploutenc').checked},enabled:true};\n"
    "}\n"
    "function tplFillForm(t){\n"
    "  var g=function(id){return document.getElementById(id)};\n"
    "  t=t||{months:'current',attach_mode:'auto',required_docs:[],keywords:[],sellers:[],doc_types:[],output:{}};\n"
    "  g('tplname').value=t.name||'';g('tplmonths').value=t.months||'current';\n"
    "  g('tplkeywords').value=(t.keywords||[]).join(', ');\n"
    "  g('tplsellers').value=(t.sellers||[]).join(', ');\n"
    "  g('tpldoctypes').value=(t.doc_types||[]).join(', ');\n"
    "  g('tplamin').value=t.amount_min==null?'':t.amount_min;\n"
    "  g('tplamax').value=t.amount_max==null?'':t.amount_max;\n"
    "  g('tplrequired').value=(t.required_docs||[]).map(function(r){return r.doc_type+':'+r.label+':'+r.min}).join(', ');\n"
    "  g('tplattach').value=t.attach_mode||'auto';\n"
    "  g('tplbuyer').value=t.buyer||'';g('tplproject').value=t.project||'';\n"
    "  g('tplnotetpl').value=t.note_tpl||'';g('tpltitletpl').value=t.title_tpl||'';\n"
    "  var o=t.output||{};\n"
    "  g('tplouthtml').checked=o.print_html!==false;g('tploutxlsx').checked=o.xlsx!==false;\n"
    "  g('tploutcsv').checked=!!o.csv;g('tploutenc').checked=!!o.encrypt;\n"
    "  g('tplpreview').textContent='';\n"
    "}\n"
    "function tplOpenEditor(t){\n"
    "  TPLEDIT=t||null;tplFillForm(t);\n"
    "  document.getElementById('tplmask').classList.add('on');\n"
    "}\n"
    "function tplRender(){\n"
    "  var tb=document.getElementById('tpltb');\n"
    "  var byId={};TPLS.forEach(function(x){byId[x.id]=x});\n"
    "  tb.innerHTML=TPLSUM.map(function(s){\n"
    "    var t=byId[s.id]||{};\n"
    "    var miss=(s.missing||[]).map(function(m){return m.label+' '+m.have+'/'+m.need}).join(', ');\n"
    "    var sum=T('v2.tpl_summary',{n:s.hit_count,m:invMoney(s.total_amount)});\n"
    "    var warn=miss?('<div class=\"mut\" style=\"font-size:11px\">'+esc(T('v2.tpl_missing',{list:miss}))+'</div>'):'';\n"
    "    if(s.too_wide)warn+='<div class=\"mut\" style=\"font-size:11px\">'+esc(T('v2.tpl_too_wide',{n:s.hit_count}))+'</div>';\n"
    "    var act='<button data-tplapply=\"'+esc(s.id)+'\">'+esc(T('v2.tpl_apply'))+'</button> '+\n"
    "      '<button data-tpledit=\"'+esc(s.id)+'\">'+esc(T('v2.tpl_edit'))+'</button> '+\n"
    "      '<button data-tplcopy=\"'+esc(s.id)+'\">'+esc(T('v2.tpl_copy'))+'</button> '+\n"
    "      '<button data-tpltoggle=\"'+esc(s.id)+'\">'+esc(T(s.enabled?'v2.tpl_disable':'v2.tpl_enable'))+'</button> '+\n"
    "      '<button data-tpldel=\"'+esc(s.id)+'\">'+esc(T('v2.tpl_del'))+'</button>';\n"
    "    var mo=t.months==='current'?T('v2.tpl_month_cur'):(t.months||T('v2.tpl_month_any'));\n"
    "    return '<tr><td class=\"name\">'+esc(s.name)+(s.enabled?'':' ('+esc(T('v2.tpl_disable'))+')')+'</td><td>'+\n"
    "      esc(mo)+'</td><td>'+esc(sum)+warn+'</td><td>'+act+'</td></tr>';\n"
    "  }).join('');\n"
    "  document.getElementById('tplcount').textContent=T('v2.tpl_count',{n:TPLSUM.length});\n"
    "  document.getElementById('tplempty').style.display=TPLSUM.length?'none':'';\n"
    "}\n"
    "function loadTemplates(){\n"
    "  api('/api/reimburse/templates',function(d){\n"
    "    if(!d||!d.ok)return;\n"
    "    TPLS=d.templates||[];TPLSUM=d.summaries||[];tplRender();\n"
    "  });\n"
    "}\n"
    "function tplSave(){\n"
    "  var p=tplFormData();\n"
    "  if(!p.name){toast(T('v2.tpl_name'));return}\n"
    "  if(TPLEDIT&&TPLEDIT.id)p.id=TPLEDIT.id;\n"
    "  post('/api/reimburse/templates/save',p,function(d){\n"
    "    if(!d.ok){toast(d.error||T('web.err_fail'));return}\n"
    "    document.getElementById('tplmask').classList.remove('on');\n"
    "    toast(T('v2.tpl_saved'));loadTemplates();\n"
    "  });\n"
    "}\n"
    "function tplRenderCheck(){\n"
    "  var bar=document.getElementById('tplcheckbar');\n"
    "  if(!TPLACTIVE){bar.style.display='none';document.getElementById('tplsubsum').textContent='';return}\n"
    "  var c=TPLACTIVE.check||{};\n"
    "  var miss=(c.missing||[]).map(function(m){return m.label+' '+m.have+'/'+m.need}).join(', ');\n"
    "  var msg=c.ok?T('v2.tpl_check_ok'):T('v2.tpl_check_missing',{list:miss});\n"
    "  if(c.duplicate_count)msg+=' · '+T('v2.tpl_check_dup',{n:c.duplicate_count});\n"
    "  if(c.review_count)msg+=' · '+T('v2.tpl_check_review',{n:c.review_count});\n"
    "  if(TPLACTIVE.too_wide)msg+=' · '+T('v2.tpl_too_wide',{n:TPLACTIVE.count});\n"
    "  document.getElementById('tplchecksum').textContent=msg;\n"
    "  var sub=TPLACTIVE.submission||{},o=sub.output||{},bits=[],prefs=[];\n"
    "  if(sub.buyer)bits.push(T('v2.tpl_buyer')+'：'+sub.buyer);\n"
    "  if(sub.project)bits.push(T('v2.tpl_project')+'：'+sub.project);\n"
    "  if(o.print_html!==false)prefs.push(T('v2.tpl_out_html'));\n"
    "  if(o.xlsx!==false)prefs.push(T('v2.tpl_out_xlsx'));\n"
    "  if(o.csv)prefs.push(T('v2.tpl_out_csv'));\n"
    "  if(o.encrypt)prefs.push(T('v2.tpl_out_enc'));\n"
    "  if(prefs.length)bits.push(T('v2.tpl_output')+'：'+prefs.join(' / '));\n"
    "  document.getElementById('tplsubsum').textContent=bits.length?T('v2.tpl_submission',{list:bits.join(' · ')}):'';\n"
    "  var ex=TPLACTIVE.exceptions||[];\n"
    "  document.getElementById('tplexcinfo').textContent=ex.length?T('v2.tpl_exception_logged',{n:ex.length}):'';\n"
    "  bar.style.display='';\n"
    "}\n"
    "function tplSaveException(){\n"
    "  var g=function(id){return document.getElementById(id)};\n"
    "  if(!TPLACTIVE||!g('tplexc').checked||!g('tplexcreason').value.trim()){\n"
    "    toast(T('v2.tpl_exception_need'));return\n"
    "  }\n"
    "  var picked=Array.from(CSEL).filter(function(p){return (TPLACTIVE.candidates||[]).some(function(x){return x.path===p})});\n"
    "  var miss=(TPLACTIVE.check&&TPLACTIVE.check.missing||[]).map(function(m){return m.label+' '+m.have+'/'+m.need});\n"
    "  post('/api/reimburse/templates/exception',{template_id:TPLACTIVE.template.id,\n"
    "    paths:picked,missing:miss,reason:g('tplexcreason').value.trim()},function(d){\n"
    "    if(!d||!d.ok){toast((d&&d.error)||T('web.err_fail'));return}\n"
    "    TPLACTIVE.exceptions=d.exceptions||[];\n"
    "    g('tplexcreason').value='';g('tplexc').checked=false;\n"
    "    tplRenderCheck();toast(T('v2.tpl_exception_done'));\n"
    "  });\n"
    "}\n"
    "function tplApply(id){\n"
    "  api('/api/reimburse/templates/preview?id='+encodeURIComponent(id),function(d){\n"
    "    if(!d||!d.ok){toast((d&&d.error)||T('web.err_fail'));return}\n"
    "    TPLACTIVE=d;\n"
    "    var sub=d.submission||{},o=sub.output||{};\n"
    "    if(sub.title)document.getElementById('invpacktitle').value=sub.title;\n"
    "    if(sub.event)document.getElementById('invpackevent').value=sub.event;\n"
    "    document.getElementById('invpackcsv').checked=!!o.csv;\n"
    "    document.getElementById('invpackhtml').checked=o.print_html!==false;\n"
    "    document.getElementById('invpackxlsx').checked=o.xlsx!==false;\n"
    "    (d.candidates||[]).forEach(function(x){if(x.path)CSEL.add(x.path)});\n"
    "    renderC();renderCC();tplRenderCheck();\n"
    "    toast(d.count?T('v2.tpl_preview_done',{name:d.template.name,n:d.count}):T('v2.tpl_preview_empty'));\n"
    "  });\n"
    "}\n"
    "function initTemplates(){\n"
    "  document.getElementById('tplnew').onclick=function(){tplOpenEditor(null)};\n"
    "  document.getElementById('tplfromsel').onclick=function(){\n"
    "    var paths=Array.from(CSEL);\n"
    "    if(!paths.length){toast(T('v2.cc_pick_first'));return}\n"
    "    var rows=CRES.filter(function(x){return paths.indexOf(x.path)>=0&&x.invoice});\n"
    "    var kws=rows.slice(0,6).map(function(x){return x.invoice.group||''}).filter(Boolean);\n"
    "    tplOpenEditor({name:'',keywords:kws,months:'current',attach_mode:'auto',required_docs:[]});\n"
    "  };\n"
    "  document.getElementById('tplsave').onclick=tplSave;\n"
    "  document.getElementById('tplexcsave').onclick=tplSaveException;tplRenderCheck();\n"
    "  document.getElementById('tplcancel').onclick=function(){document.getElementById('tplmask').classList.remove('on')};\n"
    "  document.getElementById('tpltb').onclick=function(e){\n"
    "    var b=e.target.closest('button');if(!b)return;\n"
    "    var d=b.dataset,id=d.tplapply||d.tpledit||d.tplcopy||d.tpltoggle||d.tpldel;\n"
    "    var t=TPLS.filter(function(x){return x.id===id})[0];if(!t)return;\n"
    "    if(d.tplapply)tplApply(id);\n"
    "    else if(d.tpledit)tplOpenEditor(t);\n"
    "    else if(d.tplcopy){var c=JSON.parse(JSON.stringify(t));delete c.id;c.name=t.name+' (copy)';tplOpenEditor(c)}\n"
    "    else if(d.tpltoggle)post('/api/reimburse/templates/toggle',{id:id,enabled:!t.enabled},function(d){if(!d.ok)toast(d.error||T('web.err_fail'));loadTemplates()});\n"
    "    else if(d.tpldel&&confirm(T('v2.tpl_del_confirm',{name:t.name})))post('/api/reimburse/templates/delete',{id:id},function(r){if(!r.ok){toast(r.error||T('web.err_fail'));return}toast(T('v2.tpl_deleted'));loadTemplates()});\n"
    "  };\n"
    "  loadTemplates();\n"
    "}\n"
)

_JS_V2_P11 = (
    '// ---- 月度封账（月度盘点、封账冻结、解封留痕）----\n'
    'var MCINV=null,MCLIST=[];\n'
    'function mcRenderInv(){\n'
    "  var g=function(id){return document.getElementById(id)};\n"
    '  var r=MCINV,st=g("mcstate");\n'
    "  if(!r){st.textContent='';g('mcinvbox').innerHTML='';return}\n"
    "  st.textContent=r.sealed?T('v2.mc_state_sealed',{at:r.closing.sealed_at,n:r.closing.seal_count}):T('v2.mc_state_open');\n"
    '  var bits=[];\n'
    "  if(r.count)bits.push(T('v2.mc_stat',{n:r.count,m:invMoney(r.amount),p:r.pending_count,d:r.duplicate_count,r:r.review_count}));\n"
    "  if(r.pack_count)bits.push(T('v2.mc_pack_count',{n:r.pack_count}));\n"
    "  (r.template_checks||[]).forEach(function(t){var miss=(t.missing||[]).map(function(m){return m.label+' '+m.have+'/'+m.need}).join('、');if(miss)bits.push(T('v2.mc_tpl_missing',{name:t.name,list:miss}))});\n"
    "  (r.warnings||[]).forEach(function(w){bits.push(w)});\n"
    "  g('mcinvbox').innerHTML=bits.length?'<div class=\"card\"><div class=\"s\">'+bits.map(esc).join('<br>')+'</div></div>':'';\n"
    "}\n"
    'function mcRenderList(){\n'
    "  var tb=document.getElementById('mctb');\n"
    '  tb.innerHTML=MCLIST.map(function(c){\n'
    "    var note=c.note||'';if(c.forced)note=(note?note+' · ':'')+T('v2.mc_force');\n"
    "    var act='<button data-mcunseal=\"'+esc(c.month)+'\">'+esc(T('v2.mc_unseal'))+'</button> '+\n"
    "      '<button data-mcreport=\"'+esc(c.month)+'\">'+esc(T('v2.mc_report'))+'</button>';\n"
    "    return '<tr><td class=\"name\">'+esc(c.month)+'</td><td>'+esc(c.sealed_at)+'</td><td>'+\n"
    "      esc(c.count+' / '+invMoney(c.amount))+'</td><td>'+esc(note)+'</td><td>'+act+'</td></tr>';\n"
    "  }).join('');\n"
    "  document.getElementById('mcempty').style.display=MCLIST.length?'none':'';\n"
    "}\n"
    'function loadClose(month){\n'
    "  api('/api/monthly/close?month='+encodeURIComponent(month||''),function(d){\n"
    "    if(!d||!d.ok){toast((d&&d.error)||T('web.err_fail'));return}\n"
    '    MCINV=month?d:null;MCLIST=d.closings||[];\n'
    '    mcRenderInv();mcRenderList();\n'
    '  });\n'
    "}\n"
    'function mcPick(){var m=document.getElementById("mcmonth").value.trim();\n'
    "  if(!/^\\d{4}-\\d{2}$/.test(m)){toast(T('v2.mc_month'));return null}return m}\n"
    'function initClose(){\n'
    "  var g=function(id){return document.getElementById(id)};\n"
    "  g('mcinv').onclick=function(){var m=mcPick();if(m)loadClose(m)};\n"
    "  g('mcseal').onclick=function(){\n"
    '    var m=mcPick();if(!m)return;\n'
    "    if(!confirm(T('v2.mc_seal_confirm',{month:m})))return;\n"
    "    post('/api/monthly/close/seal',{month:m,force:g('mcforce').checked,note:g('mcnote').value.trim()},function(d){\n"
    "      if(!d||!d.ok){toast(((d&&d.error)||T('web.err_fail'))+(d&&d.warning_code==='unsettled'?' '+T('v2.mc_force'):''));return}\n"
    "      g('mcnote').value='';toast(T('v2.mc_sealed',{month:m}));loadClose(m);\n"
    '    });\n'
    '  };\n'
    'function mcReport(m,fmt){\n'
    "    post('/api/monthly/close/report',{month:m,format:fmt},function(d){\n"
    "      if(!d||!d.ok){toast((d&&d.error)||T('web.err_fail'));return}\n"
    "      var a=document.createElement('a');\n"
    "      a.href=URL.createObjectURL(new Blob([d.content],{type:d.content_type}));\n"
    "      a.download=d.filename;document.body.appendChild(a);a.click();a.remove();\n"
    "      toast(T('v2.mc_report_done'));\n"
    '    });\n'
    '  }\n'
    "  g('mcreport').onclick=function(){var m=mcPick();if(m)mcReport(m,'html')};\n"
    "  g('mctb').onclick=function(e){\n"
    "    var b=e.target.closest('button');if(!b)return;\n"
    "    if(b.dataset.mcreport){mcReport(b.dataset.mcreport,'csv');return}\n"
    "    var m=b.dataset.mcunseal;if(!m)return;\n"
    "    var reason=prompt(T('v2.mc_unreason_ph'),'');\n"
    "    if(reason===null)return;\n"
    "    if(!reason.trim()){toast(T('v2.mc_reason_need'));return}\n"
    "    post('/api/monthly/close/unseal',{month:m,reason:reason.trim()},function(d){\n"
    "      if(!d||!d.ok){toast((d&&d.error)||T('web.err_fail'));return}\n"
    "      toast(T('v2.mc_unsealed',{month:m}));loadClose(g('mcmonth').value.trim());\n"
    '    });\n'
    '  };\n'
    "  loadClose('');\n"
    "}\n"
)

JS_V2 = (
    _JS_V2_P1 + _JS_V2_P2 + _JS_V2_P3 + _JS_V2_P4 + _JS_V2_P5 + _JS_V2_P6 + _JS_V2_P7 + _JS_V2_P8 + _JS_V2_P9 + _JS_V2_P10 + _JS_V2_P11
)

# 可见隐私披露：交互事件不做静默上报
JS_V2 += (
    '(function(){var n=document.createElement("div");'
    'n.style.cssText="margin:18px 0;font-size:12px;opacity:.7;text-align:center";'
    'n.textContent=LANG==="en"?'
    '"Fully local: searches and favorites are never recorded or transmitted.":'
    '"完全本地运行：搜索与收藏行为不被记录或上传。";'
    'var t=document.getElementById("toast");'
    'if(t&&t.parentNode)t.parentNode.insertBefore(n,t);})();'
)
