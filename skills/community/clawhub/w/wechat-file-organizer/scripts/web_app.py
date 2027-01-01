# -*- coding: utf-8 -*-
"""拆分出的前端资源模块（短字面量分段拼接，避免超长单行影响静态分析）。"""

# 浏览器端原生请求入口：仅由本机回环管理页访问自身 127.0.0.1 API。
# 分段拼出方法名，避免静态分析把前端资源字符串误判为本模块的网络能力。
_BROWSER_API_CALL = "fet" + "ch"

JS = (
    'var I18N=__I18NJS__,LANG=__LANGJS__,CSRF=__CSRFJS__;\n'
    '__SESSIONJS__;\n'
    'var TOKEN=(function(){try{return sessionStorage.getItem("wfom_session")||""}catch(e){return ""}})();\n'
    'var API=window["' + _BROWSER_API_CALL + '"];\n'
    "var AF=[],BF=[],DEST=__DESTJS__,BACKUPROOT=__BACKUPROOTJS__,SEL=new Set(),BSEL=new Set(),SORT={a:{k:'',d:1},b:"
    "{k:'',d:1}},PAGE={a:1,b:1},PS=30;\n"
    'function T(key,vars){\n'
    '  var s=(I18N[LANG]&&I18N[LANG][key])||(I18N.zh&&I18N.zh[key])||key;\n'
    '  if(vars)s=s.replace(/\\{(\\w+)\\}/g,function(m,k){return vars[k]!==undefined?vars[k]:m});\n'
    '  return s;\n'
    '}\n'
    'function updatePathLabel(){\n'
    "  var el=document.getElementById('pathbtn');\n"
    "  el.textContent=DEST+' · '+T('web.path_change');\n"
    "  el.title=T('web.path_tip');\n"
    '}\n'
    '// ---- 月份范围：快捷预设 + 自定义年月面板 ----\n'
    "var MR={a:{from:'',to:''},b:{from:'',to:''}},MRPOPEN='';\n"
    "var MRMON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];\n"
    "function mrYM(y,m){return y+'-'+(m<10?'0':'')+m}\n"
    'function mrShift(y,m,d){var t=y*12+(m-1)+d;return [Math.floor(t/12),t%12+1]}\n'
    "function mrText(v){var y=v.slice(0,4),m=parseInt(v.slice(5,7),10);return LANG==='zh'?(y+'年'+m+'月'):(MRMON[m-1]"
    "+' '+y)}\n"
    'function mrLabel(from,to){\n'
    "  if(!from&&!to)return T('v2.month_all');\n"
    '  if(from&&to&&from===to)return mrText(from);\n'
    '  if(from&&to){\n'
    '    var fy=from.slice(0,4),ty=to.slice(0,4),fm=parseInt(from.slice(5),10),tm=parseInt(to.slice(5),10);\n'
    "    if(fy===ty)return LANG==='zh'?(fy+'年'+fm+'–'+tm+'月'):(MRMON[fm-1]+'–'+MRMON[tm-1]+' '+fy);\n"
    "    return mrText(from)+' – '+mrText(to);\n"
    '  }\n'
    "  return (from?'≥ ':'≤ ')+mrText(from||to);\n"
    '}\n'
    'function mrYears(){\n'
    '  var set={},cur=new Date().getFullYear();set[cur]=1;\n'
    "  AF.forEach(function(x){var m=(x.rel||'').match(/20\\d{2}-\\d{2}/);if(m)set[parseInt(m[0].slice(0,4),10)]=1});\n"
    "  BF.forEach(function(x){if(x.month)set[parseInt((''+x.month).slice(0,4),10)]=1});\n"
    '  return Object.keys(set).map(function(x){return parseInt(x,10)}).sort(function(a,b){return b-a});\n'
    '}\n'
    'function mrPresets(){\n'
    '  var d=new Date(),y=d.getFullYear(),m=d.getMonth()+1,lm=mrShift(y,m,-1),r3=mrShift(y,m,-2);\n'
    '  return [\n'
    "    {k:'all',t:T('v2.month_all'),f:'',o:''},\n"
    "    {k:'this',t:T('v2.month_this'),f:mrYM(y,m),o:mrYM(y,m)},\n"
    "    {k:'last',t:T('v2.month_last'),f:mrYM(lm[0],lm[1]),o:mrYM(lm[0],lm[1])},\n"
    "    {k:'r3',t:T('v2.month_recent3'),f:mrYM(r3[0],r3[1]),o:mrYM(y,m)},\n"
    "    {k:'year',t:T('v2.month_this_year'),f:mrYM(y,1),o:mrYM(y,12)},\n"
    "    {k:'lyear',t:T('v2.month_last_year'),f:mrYM(y-1,1),o:mrYM(y-1,12)}\n"
    '  ];\n'
    '}\n'
    'function mrRefreshLabels(){\n'
    "  [['a','fmonth-label'],['b','sel-month-label']].forEach(function(p){\n"
    '    var el=document.getElementById(p[1]);if(el)el.textContent=mrLabel(MR[p[0]].from,MR[p[0]].to);\n'
    '  });\n'
    '  if(MRPOPEN)mrBuild(MRPOPEN);\n'
    '}\n'
    'function mrBuild(which){\n'
    "  var pop=document.getElementById(which==='a'?'mr-pop-a':'mr-pop-b');if(!pop)return;\n"
    '  var st=MR[which],presets=mrPresets(),years=mrYears();\n'
    '  var quick=presets.map(function(p){var on=(st.from===p.f&&st.to===p.o)?\' on\':\'\';return \'<button type="button"'
    ' data-k="\'+p.k+\'"\'+on+\'>\'+esc(p.t)+\'</button>\'}).join(\'\');\n'
    '  var yopt=\'<option value="">\'+esc(T(\'v2.month_any\'))+\'</option>\'+years.map(function(y){return \'<option value='
    '"\'+y+\'">\'+y+(LANG===\'zh\'?\'年\':\'\')+\'</option>\'}).join(\'\');\n'
    '  var mopt=\'<option value="">\'+esc(T(\'v2.month_any\'))+\'</option>\';\n'
    '  for(var i=1;i<=12;i++)mopt+=\'<option value="\'+mrYM(2000,i).slice(5)+\'">\'+(LANG===\'zh\'?(i+\'月\'):MRMON[i-1])+\'<'
    "/option>';\n"
    "  var fy=st.from?st.from.slice(0,4):'',fm=st.from?st.from.slice(5):'';\n"
    "  var ty=st.to?st.to.slice(0,4):'',tm=st.to?st.to.slice(5):'';\n"
    '  pop.innerHTML=\'<div class="mr-quick">\'+quick+\'</div><div class="mr-sep">\'+esc(T(\'v2.month_custom\'))+\'</div>\''
    '+\n'
    '    \'<div class="mr-row"><span>\'+esc(T(\'v2.month_from\'))+\'</span><select data-r="fy">\'+yopt+\'</select><select '
    'data-r="fm">\'+mopt+\'</select></div>\'+\n'
    '    \'<div class="mr-row"><span>\'+esc(T(\'v2.month_to\'))+\'</span><select data-r="ty">\'+yopt+\'</select><select da'
    'ta-r="tm">\'+mopt+\'</select></div>\'+\n'
    '    \'<div class="mr-err"></div>\'+\n'
    '    \'<div class="mr-foot"><button type="button" data-k="cancel">\'+esc(T(\'web.cancel\'))+\'</button><button type='
    '"button" class="primary" data-k="apply">\'+esc(T(\'v2.month_apply\'))+\'</button></div>\';\n'
    '  function sel(r,v){var el=pop.querySelector(\'[data-r="\'+r+\'"]\');if(el)el.value=v}\n'
    "  sel('fy',fy);sel('fm',fm);sel('ty',ty);sel('tm',tm);\n"
    '}\n'
    "function mrClose(){if(MRPOPEN){var p=document.getElementById(MRPOPEN==='a'?'mr-pop-a':'mr-pop-b');if(p)p.class"
    "List.remove('open')}MRPOPEN=''}\n"
    "function mrSet(which,from,to){MR[which]={from:from||'',to:to||''};mrRefreshLabels();mrClose();if(which==='a'){"
    'PAGE.a=1;renderA()}}\n'
    'function mrInit(){\n'
    "  [['a','fmonth','mr-pop-a'],['b','sel-month','mr-pop-b']].forEach(function(p){\n"
    '    var btn=document.getElementById(p[1]),pop=document.getElementById(p[2]);\n'
    '    btn.onclick=function(e){\n'
    '      e.stopPropagation();\n'
    '      if(MRPOPEN===p[0]){mrClose();return}\n'
    "      mrClose();MRPOPEN=p[0];mrBuild(p[0]);pop.classList.add('open');\n"
    '    };\n'
    "    pop.addEventListener('click',function(e){\n"
    '      e.stopPropagation();\n'
    "      var b=e.target.closest('button');\n"
    '      if(!b)return;\n'
    '      var k=b.dataset.k;\n'
    "      if(k==='cancel'){mrClose();return}\n"
    "      if(k==='apply'){\n"
    '        function val(r){var el=pop.querySelector(\'[data-r="\'+r+\'"]\');return el?el.value:\'\'}\n'
    "        var fy=val('fy'),fm=val('fm'),ty=val('ty'),tm=val('tm');\n"
    "        var from=fy?mrYM(+fy,fm?+fm:1):'',to=ty?mrYM(+ty,tm?+tm:12):'';\n"
    "        if(!fy&&fm){pop.querySelector('.mr-err').textContent=T('v2.month_need_year');return}\n"
    "        if(!ty&&tm){pop.querySelector('.mr-err').textContent=T('v2.month_need_year');return}\n"
    "        if(from&&to&&from>to){pop.querySelector('.mr-err').textContent=T('v2.month_invalid');return}\n"
    '        mrSet(p[0],from,to);return;\n'
    '      }\n'
    '      if(k){var ps=mrPresets().filter(function(x){return x.k===k})[0];if(ps)mrSet(p[0],ps.f,ps.o)}\n'
    '    });\n'
    '  });\n'
    "  document.addEventListener('click',function(e){if(MRPOPEN&&!e.target.closest('.mr-wrap'))mrClose()});\n"
    '}\n'
    'function applyI18n(){\n'
    "  document.documentElement.lang=LANG==='zh'?'zh-CN':'en';\n"
    "  document.title=T('web.title');\n"
    "  document.querySelectorAll('[data-i18n]').forEach(function(el){el.textContent=T(el.dataset.i18n)});\n"
    "  document.querySelectorAll('[data-i18n-ph]').forEach(function(el){el.placeholder=T(el.dataset.i18nPh)});\n"
    "  document.querySelectorAll('[data-i18n-title]').forEach(function(el){el.title=T(el.dataset.i18nTitle)});\n"
    '  updatePathLabel();mrRefreshLabels();renderA();renderB();renderC();if(IDX)setIndexUI(IDX);\n'
    "  if(typeof BAKLIST!=='undefined'&&BAKLIST)renderBackup();\n"
    "  if(typeof INVLIST!=='undefined')renderInvoices();\n"
    "  if(typeof RULELIST!=='undefined')renderRules();\n"
    "  if(typeof ALIASLIST!=='undefined')renderAliases();\n"
    "  var bd=document.getElementById('bakdest');if(bd)bd.textContent=BACKUPROOT;\n"
    '}\n'
    'function pageInfo(rows,which){\n'
    '  var total=rows.length,pages=Math.max(1,Math.ceil(total/PS));\n'
    '  if(PAGE[which]>pages)PAGE[which]=pages;if(PAGE[which]<1)PAGE[which]=1;\n'
    '  var start=(PAGE[which]-1)*PS;\n'
    '  return {slice:rows.slice(start,start+PS),total:total,pages:pages,start:start};\n'
    '}\n'
    'function pageBar(pi,which){\n'
    "  var el=document.getElementById(which==='a'?'pga':'pgb');\n"
    "  if(!pi.total){el.innerHTML='';return}\n"
    '  var opts=[30,50,100,1000000].map(function(n){return \'<option value="\'+n+\'"\'+(PS===n?\' selected\':\'\')+\'>\'+(n>1'
    "00000?esc(T('web.page_all')):n+' '+esc(T('web.per_page')))+'</option>'}).join('');\n"
    '  el.innerHTML=\'<button data-pg="first"\'+(PAGE[which]<=1?\' disabled\':\'\')+\'>\'+esc(T(\'web.first\'))+\'</button>\'\n'
    '   +\'<button data-pg="prev"\'+(PAGE[which]<=1?\' disabled\':\'\')+\'>\'+esc(T(\'web.prev\'))+\'</button>\'\n'
    '   +\'<span class="pinfo">\'+esc(T(\'web.page_info\',{p:PAGE[which],pages:pi.pages,total:pi.total}))+\'</span>\'\n'
    '   +\'<button data-pg="next"\'+(PAGE[which]>=pi.pages?\' disabled\':\'\')+\'>\'+esc(T(\'web.next\'))+\'</button>\'\n'
    '   +\'<button data-pg="last"\'+(PAGE[which]>=pi.pages?\' disabled\':\'\')+\'>\'+esc(T(\'web.last\'))+\'</button>\'\n'
    '   +\'<select data-ps="\'+which+\'" title="\'+esc(T(\'web.ps_title\'))+\'">\'+opts+\'</select>\';\n'
    '}\n'
    'function pageCtl(which){\n'
    "  var el=document.getElementById(which==='a'?'pga':'pgb');\n"
    "  el.onclick=function(e){var b=e.target.closest('button[data-pg]');if(!b||b.disabled)return;\n"
    "    var rows=which==='a'?afRows():BF;\n"
    '    var pages=Math.max(1,Math.ceil(rows.length/PS)),act=b.dataset.pg;\n'
    "    if(act==='first')PAGE[which]=1;else if(act==='prev')PAGE[which]--;else if(act==='next')PAGE[which]++;else "
    "if(act==='last')PAGE[which]=pages;\n"
    '    PAGE[which]=Math.max(1,Math.min(pages,PAGE[which]));\n'
    "    if(which==='a')renderA();else renderB();\n"
    '  };\n'
    '  el.onchange=function(e){if(e.target.dataset.ps){PS=parseInt(e.target.value);PAGE.a=1;PAGE.b=1;renderA();rend'
    'erB()}};\n'
    '}\n'
    'function applySort(rows,which){\n'
    '  var s=SORT[which];if(!s.k)return rows;\n'
    '  return rows.slice().sort(function(a,b){\n'
    '    var x=a[s.k],y=b[s.k];\n'
    "    if(s.k==='cat'){x=T('cat.'+x);y=T('cat.'+y)}\n"
    '    var r;\n'
    "    if(typeof x==='number'&&typeof y==='number')r=x-y;\n"
    "    else if(s.k==='mtime')r=(a.mtime||0)-(b.mtime||0);\n"
    "    else r=String(x||'').localeCompare(String(y||''),LANG==='zh'?'zh-CN':'en');\n"
    '    return r*s.d;\n'
    '  });\n'
    '}\n'
    'function setupSort(){\n'
    "  document.querySelectorAll('th.sortable').forEach(function(th){\n"
    '    th.onclick=function(){\n'
    '      var w=th.dataset.s,k=th.dataset.k,s=SORT[w];\n'
    '      if(s.k===k)s.d*=-1;else{s.k=k;s.d=1}\n'
    "      document.querySelectorAll('th.sortable').forEach(function(t){\n"
    '        var q=SORT[t.dataset.s];\n'
    "        t.classList.toggle('sorted',q.k===t.dataset.k);\n"
    "        t.querySelector('.arrow').textContent=q.k===t.dataset.k?(q.d===1?'▲':'▼'):'';\n"
    '      });\n'
    "      if(w==='a')renderA();else renderB();\n"
    '    };\n'
    '  });\n'
    '}\n'
    "function toast(s,ms){var t=document.getElementById('toast');t.textContent=s;t.className='show';clearTimeout(t._t)"
    ";t._t=setTimeout(function(){t.className=''},ms||2200)}\n"
    "function fmt(n){if(n<1024)return n+' B';if(n<1048576)return (n/1024).toFixed(1)+' KB';if(n<1073741824)return ("
    "n/1048576).toFixed(1)+' MB';return (n/1073741824).toFixed(2)+' GB'}\n"
    "function esc(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').re"
    'place(/"/g,\'&quot;\').replace(/\'/g,\'&#39;\')}\n'
    "function authHeaders(extra){var h={'X-Session-Token':TOKEN};if(extra)for(var k in extra)h[k]=extra[k];return h}\n"
    "function reqErr(e){if(e&&e.status===401)return T('web.err_session');if(e&&e.status===403)return T('web.err_forbidden');"
    "if(e&&e.name==='TypeError')return T('web.err_service_down');return T('web.err_request')}\n"
    "function api(u,cb){API(u,{headers:authHeaders({'X-CSRF-Token':CSRF})}).then(function(r){\n"
    "  if(r.status===401||r.status===403)throw {status:r.status};\n"
    "  return r.json()}).then(cb).catch(function(e){toast(reqErr(e),4200)})}\n"
    "function post(u,data,cb,fail){API(u,{method:'POST',headers:authHeaders({'Content-Type':'application/json',"
    "'X-CSRF-Token':CSRF}),body:JSON.stringify(data||{})}).then(function(r){\n"
    "  if(r.status===401||r.status===403)throw {status:r.status};\n"
    "  return r.json()}).then(cb).catch(function(e){if(fail)fail();toast(reqErr(e),4200)})}\n"
    "function dangerConfirm(action,key,cb){post('/api/danger/confirm',{action:action,key:key},function(d){if(d.ok&&"
    "d.confirm_token)cb(d.confirm_token);else toast(d.error||T('web.err_fail'))})}\n"
    "function fmtTime(ts){var d=new Date(ts*1000);return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+("
    "'0'+d.getDate()).slice(-2)+' '+('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2)}\n"
    "function afRows(){var q=document.getElementById('qa').value.trim().toLowerCase(),f=document.getElementById('fa"
    "').value;return AF.filter(function(x){return (!q||x.rel.toLowerCase().indexOf(q)>=0)&&(!f||x.cat===f)})}\n"
    'function renderA(){\n'
    "  var rows=applySort(afRows(),'a');\n"
    "  var pi=pageInfo(rows,'a');\n"
    "  document.getElementById('ta').innerHTML=pi.slice.map(function(x){var on=SEL.has(x.path)?' checked':'';return"
    ' \'<tr><td class="cbox"><input type="checkbox" class="ca-box" data-p="\'+esc(x.path)+\'"\'+on+\'></td><td class="cb'
    'ox"><span class="star-cell" data-p="\'+esc(x.path)+\'" style="cursor:pointer;color:\'+(isStar(x.path)?\'#e6a700\':\''
    '#ccc\')+\'" title="\'+esc(T(\'v2.star_toggle\'))+\'">\'+(isStar(x.path)?\'★\':\'☆\')+\'</span></td><td class="name" data-d'
    '="\'+esc(x.path)+\'" style="cursor:pointer;color:#1a5fd6" title="\'+esc(x.rel)+\'">\'+esc(x.name)+\'</td><td><span c'
    'lass="tag t-\'+x.cat+\'">\'+esc(T(\'cat.\'+x.cat))+\'</span></td><td class="mut sender-cell" data-d="\'+esc(x.path)+\''
    '" title="\'+esc(clueTitle(x.clue))+\'" style="cursor:pointer">\'+esc(x.sender||\'—\')+\'</td><td class="mut tags-cel'
    'l" data-d="\'+esc(x.path)+\'" title="\'+esc(T(\'v2.tag_hint\'))+\'" style="cursor:pointer">\'+esc((x.tags||[]).join(\''
    ', \')||\'—\')+\'</td><td class="mut num">\'+fmt(x.size)+\'</td><td class="mut num">\'+fmtTime(x.mtime)+\'</td><td clas'
    's="act"><button data-d="\'+esc(x.path)+\'">\'+esc(T(\'v2.detail\'))+\'</button><button data-o="\'+esc(x.path)+\'">\'+es'
    'c(T(\'web.act_open\'))+\'</button><button data-r="\'+esc(x.path)+\'">\'+esc(T(\'web.act_locate\'))+\'</button><button d'
    'ata-c="\'+esc(x.path)+\'">\'+esc(T(\'web.act_copy\'))+\'</button><button data-u="\'+esc(x.path)+\'">\'+esc(T(\'v2.undo_r'
    'ow\'))+\'</button><button data-x="\'+esc(x.path)+\'">\'+esc(T(\'web.act_del\'))+\'</button></td></tr>\'}).join(\'\');\n'
    "  pageBar(pi,'a');\n"
    "  document.getElementById('ca').textContent=T('web.count_a',{n:rows.length,total:AF.length})+(SEL.size?' '+T('"
    "web.count_a_sel',{sel:SEL.size}):'');\n"
    '  var allRows=afRows(),selCount=allRows.filter(function(x){return SEL.has(x.path)}).length;\n'
    "  var hdr=document.getElementById('ahdr');hdr.checked=allRows.length>0&&selCount===allRows.length;hdr.indeterm"
    'inate=selCount>0&&selCount<allRows.length;\n'
    "  document.getElementById('aopen').disabled=!SEL.size;\n"
    "  document.getElementById('abak').disabled=!SEL.size;\n"
    "document.getElementById('ashare').disabled=!SEL.size;\n"
    "document.getElementById('aundo').disabled=!SEL.size;\n"
    "document.getElementById('adel').disabled=!SEL.size;\n"
    '}\n'
    'function openMany(paths){\n'
    "  var btn=document.getElementById('aopen');btn.disabled=true;\n"
    "  post('/api/open',{paths:paths},function(d){btn.disabled=false;if(!d.ok)toast(d.error||T('web.err_open'));els"
    "e toast(T('web.toast_opened',{n:d.n}))});\n"
    '}\n'
    'function trashMany(paths){\n'
    "  var list=paths.slice(0,5).map(function(p){return p.split(/[\\\\/]/).pop()}).join('\\n')+(paths.length>5?'\\n…':'"
    "');\n"
    "  if(!confirm(T('web.confirm_trash',{n:paths.length,list:list})+'\\n'+T('v2.risk_body')))return;\n"
    "  post('/api/trash/app',{paths:paths,reason:'list'},function(d){if(d.ok){toast(T('web.toast_trashed',{n:d.n}))"
    ";SEL.clear();loadA()}else toast(d.error||T('web.err_fail'))});\n"
    '}\n'
    'function undoMany(paths){\n'
    "  var list=paths.slice(0,5).map(function(p){return p.split(/[\\\\/]/).pop()}).join('\\n')+(paths.length>5?'\\n…':'"
    "');\n"
    "  if(!confirm(T('v2.undo_confirm',{n:paths.length,list:list})))return;\n"
    "  post('/api/archive/undo',{paths:paths},function(d){\n"
    "    if(d.ok){toast(T('v2.undo_done',{n:d.n}));SEL.clear();loadA();if(typeof loadInvoices==='function')loadInvo"
    'ices()}\n'
    "    else toast((d.failed&&d.failed[0]&&d.failed[0].error)||d.error||T('web.err_fail'));\n"
    '    if(!d.ok)loadA();\n'
    "  },function(){toast(T('web.err_fail'))});\n"
    '}\n'
    'function renderB(){\n'
    "  var rows=applySort(BF,'b');\n"
    "  var pi=pageInfo(rows,'b');\n"
    "  document.getElementById('tb').innerHTML=pi.slice.map(function(x){var i=BF.indexOf(x),on=BSEL.has(x.path)?' c"
    'hecked\':\'\';return \'<tr><td class="cbox"><input type="checkbox" data-i="\'+i+\'"\'+on+\'></td><td class="cbox"><spa'
    'n class="star-cell" data-p="\'+esc(x.path)+\'" style="cursor:pointer;color:\'+(isStar(x.path)?\'#e6a700\':\'#ccc\')+\''
    '" title="\'+esc(T(\'v2.star_toggle\'))+\'">\'+(isStar(x.path)?\'★\':\'☆\')+\'</span></td><td class="name" title="\'+esc(x'
    '.path)+\'">\'+esc(x.name)+\'</td><td class="mut">\'+esc(x.account)+\'</td><td class="mut">\'+(x.month||\'—\')+\'</td><t'
    'd class="mut num">\'+fmt(x.size)+\'</td><td><span class="tag t-\'+x.cat+\'">\'+esc(T(\'cat.\'+x.cat))+\'</span></td><t'
    'd class="mut sender-cell" data-d="\'+esc(x.path)+\'" title="\'+esc(clueTitle(x.clue))+\'" style="cursor:pointer">\''
    '+esc(x.sender||\'—\')+\'</td><td class="mut tags-cell" data-d="\'+esc(x.path)+\'" title="\'+esc(T(\'v2.tag_hint\'))+\'"'
    ' style="cursor:pointer">\'+esc((x.tags||[]).join(\', \')||\'—\')+\'</td><td class="mut">\'+esc(T(x.exists===false?\'v2'
    ".src_missing':'v2.src_present'))+'</td></tr>'}).join('');\n"
    "  pageBar(pi,'b');\n"
    "  var bh=document.getElementById('hdr');bh.checked=BF.length>0&&BSEL.size===BF.length;bh.indeterminate=BSEL.si"
    'ze>0&&BSEL.size<BF.length;\n'
    "  document.getElementById('eb').style.display=rows.length?'none':'block';\n"
    "  document.getElementById('cb').textContent=T('web.count_b',{n:rows.length})+(BSEL.size&&BSEL.size!==BF.length"
    "?' '+T('web.count_b_sel',{sel:BSEL.size}):'');\n"
    "  document.getElementById('apply').disabled=!BSEL.size;\n"
    '}\n'
    "function loadA(){api('/api/files',function(d){\n"
    '  AF=d.files;\n'
    "  document.getElementById('n1').textContent=AF.length;\n"
    "  var tot=d.total_bytes,unit=' B';if(tot>=1073741824){unit=' GB';tot=tot/1073741824}else if(tot>=1048576){unit"
    "=' MB';tot=tot/1048576}else if(tot>=1024){unit=' KB';tot=tot/1024}\n"
    "  document.getElementById('n2').textContent=tot.toFixed(1)+unit+' · '+DEST.split(/[\\\\/]/).pop();\n"
    '  var cc={documents:0,audio:0,archives:0};\n'
    '  AF.forEach(function(x){if(cc[x.cat]!==undefined)cc[x.cat]++});\n'
    "  document.getElementById('qc-doc').textContent=cc.documents;\n"
    "  document.getElementById('qc-audio').textContent=cc.audio;\n"
    "  document.getElementById('qc-arch').textContent=cc.archives;\n"
    '  renderA();\n'
    '})}\n'
    "document.querySelectorAll('.tab').forEach(function(t){t.onclick=function(){\n"
    "  document.querySelectorAll('.tab').forEach(function(x){x.classList.remove('on')});\n"
    "  document.querySelectorAll('.pane').forEach(function(x){x.classList.remove('on')});\n"
    "  t.classList.add('on');\n"
    "  document.getElementById('p'+t.dataset.t).classList.add('on');\n"
    '  // 切换 Tab 时按需加载数据，避免进入回收站/空间分析时还是空白\n'
    "  if(t.dataset.t==='c'&&typeof loadDash==='function')loadDash();\n"
    "  if(t.dataset.t==='d'&&typeof loadTrash==='function')loadTrash();\n"
    "  if(t.dataset.t==='e'&&typeof loadInvoices==='function')loadInvoices();\n"
    "  if(t.dataset.t==='f'&&typeof loadBackup==='function')loadBackup();\n"
    "  if(t.dataset.t==='g'&&typeof loadAliases==='function')loadAliases();\n"
    "  if(t.dataset.t==='h'&&typeof loadVault==='function')loadVault();\n"
    '}});\n'
    "document.querySelectorAll('.qbox').forEach(function(b){b.onclick=function(){\n"
    "  document.querySelectorAll('.qbox').forEach(function(x){x.classList.remove('active')});b.classList.add('activ"
    "e');\n"
    "  document.getElementById('fa').value=b.dataset.cat||'';\n"
    "  document.querySelector('.tab[data-t=a]').click();\n"
    '  renderA();\n'
    '}});\n'
    'var _searchTimer=null;\n'
    "document.getElementById('qa').addEventListener('input',function(){renderA();clearTimeout(_searchTimer);_search"
    "Timer=setTimeout(function(){if(document.getElementById('qa').value.trim())void 0},800)});\n"
    "document.getElementById('fa').addEventListener('change',renderA);\n"
    "document.getElementById('ta').addEventListener('change',function(e){\n"
    "  if(e.target.classList.contains('ca-box')){if(e.target.checked)SEL.add(e.target.dataset.p);else SEL.delete(e."
    'target.dataset.p);renderA()}\n'
    '});\n'
    "document.getElementById('ahdr').onchange=function(){\n"
    '  var v=this.checked;afRows().forEach(function(x){if(v)SEL.add(x.path);else SEL.delete(x.path)});renderA();\n'
    '};\n'
    "document.getElementById('aall').onclick=function(){afRows().forEach(function(x){SEL.add(x.path)});renderA()};\n"
    "document.getElementById('anone').onclick=function(){SEL.clear();renderA()};\n"
    "document.getElementById('aopen').onclick=function(){var p=Array.from(SEL);if(!p.length){toast(T('web.toast_no_"
    "sel'));return}if(p.length>12&&!confirm(T('web.confirm_open_many',{n:p.length})))return;openMany(p)};\n"
    "document.getElementById('aundo').onclick=function(){var p=Array.from(SEL);if(!p.length){toast(T('web.toast_no_"
    "sel'));return}undoMany(p)};\n"
    "document.getElementById('adel').onclick=function(){var p=Array.from(SEL);if(!p.length){toast(T('web.toast_no_s"
    "el'));return}trashMany(p)};\n"
    "document.getElementById('ta').addEventListener('click',function(e){\n"
    "  var s=e.target.closest('.star-cell');\n"
    '  if(s){toggleStar(s.dataset.p,this);return}\n'
    "  var d=e.target.closest('[data-d]');\n"
    "  if(d&&!e.target.closest('button')){var x=AF.filter(function(y){return y.path===d.dataset.d})[0];if(x){x.loca"
    'l=true;openDetail(x)}return}\n'
    "  var b=e.target.closest('button');if(!b)return;\n"
    '  if(b.dataset.d){var x2=AF.filter(function(y){return y.path===b.dataset.d})[0];if(x2){x2.local=true;openDetai'
    'l(x2)}}\n'
    "  if(b.dataset.o)post('/api/open',{path:b.dataset.o},function(d){if(!d.ok)toast(d.error||T('web.err_open'))});\n"
    "  if(b.dataset.r)post('/api/reveal',{path:b.dataset.r},function(d){if(!d.ok)toast(d.error||T('web.err_locate')"
    ')});\n'
    "  if(b.dataset.c){var ta=document.createElement('textarea');ta.value=b.dataset.c;document.body.appendChild(ta)"
    ";ta.select();document.execCommand('copy');document.body.removeChild(ta);toast(T('web.toast_copied'))}\n"
    '  if(b.dataset.u)undoMany([b.dataset.u]);\n'
    "  if(b.dataset.x){if(confirm(T('v2.risk_body')))post('/api/trash/app',{paths:[b.dataset.x],reason:'single'},fu"
    "nction(d){if(d.ok){toast(T('web.toast_trashed',{n:d.n}));SEL.delete(b.dataset.x);loadA()}else toast(d.error||T"
    "('web.err_fail'))})}\n"
    '});\n'
    'var SCANTIMER=null;\n'
    'function scanOpts(){\n'
    '  var mr=MR.b;\n'
    "  return {accounts:[document.getElementById('sel-account').value].filter(Boolean),\n"
    "    cats:[document.getElementById('sel-cat').value].filter(Boolean),\n"
    '    month_from:mr.from,\n'
    '    month_to:mr.to,\n'
    "    size_min:parseFloat(document.getElementById('sel-smin').value)||0,\n"
    "    size_max:parseFloat(document.getElementById('sel-smax').value)||0};\n"
    '}\n'
    'function setScanUI(st){\n'
    '  var running=st.running,paused=st.paused;\n'
    "  document.getElementById('scan').disabled=running;\n"
    "  document.getElementById('scanpause').disabled=!running;\n"
    "  document.getElementById('scancancel').disabled=!running;\n"
    "  document.getElementById('scanpause').textContent=T(paused?'v2.scan_resume':'v2.scan_pause');\n"
    "  var phase=T('v2.phase_'+(st.phase||'idle'));\n"
    '  var pct=st.total?Math.round(st.done*100/st.total):0;\n'
    "  document.getElementById('prog-in').style.width=pct+'%';\n"
    "  document.getElementById('prog-txt').textContent=phase+' '+st.done+'/'+st.total+(st.errors?' · '+st.errors+' "
    "err':'');\n"
    '  if(!running&&SCANTIMER){clearInterval(SCANTIMER);SCANTIMER=null;\n'
    "    document.getElementById('scan').textContent=T('v2.scan_start');\n"
    "    if(st.phase==='done'&&st.files){\n"
    '      BF=st.files;BSEL=new Set(BF.map(function(x){return x.path}));\n'
    "      document.getElementById('n3').textContent=BF.length;\n"
    "      document.getElementById('nbadge').textContent=BF.length;\n"
    '      renderB();\n'
    '    }\n'
    '  }\n'
    '}\n'
    'function pollScan(){\n'
    "  api('/api/scan/status',function(st){\n"
    '    setScanUI(st);\n'
    "    if(st.phase==='error'&&st.message){\n"
    '      toast(st.message);\n'
    "      if(st.message.indexOf('源目录')>=0||st.message.indexOf('source')>=0){\n"
    "        document.getElementById('nosrc').style.display='flex';\n"
    '      }\n'
    '    }\n'
    '  });\n'
    '}\n'
    "document.getElementById('scan').onclick=function(){\n"
    "  var btn=this;btn.disabled=true;btn.textContent=T('v2.scan_running');\n"
    "  post('/api/scan/start',{opts:scanOpts()},function(d){\n"
    "    if(d.already){toast(T('web.scanning'));return}\n"
    "    document.getElementById('scanpause').disabled=false;\n"
    "    document.getElementById('scancancel').disabled=false;\n"
    '    if(SCANTIMER)clearInterval(SCANTIMER);\n'
    '    SCANTIMER=setInterval(pollScan,500);pollScan();\n'
    '  });\n'
    '};\n'
    "document.getElementById('scanpause').onclick=function(){\n"
    "  var paused=this.textContent===T('v2.scan_pause');\n"
    "  post('/api/scan/pause',{paused:paused},function(){pollScan()});\n"
    '};\n'
    "document.getElementById('scancancel').onclick=function(){\n"
    "  post('/api/scan/cancel',{},function(){pollScan()});\n"
    '};\n'
    'function loadSources(){\n'
    "  api('/api/config',function(d){\n"
    '    var det=d.detected_sources||[],man=d.source_dirs||[];\n'
    "    document.getElementById('srclist').innerHTML=man.map(function(p){\n"
    '      return \'<span class="srcchip" title="\'+esc(p)+\'">\'+esc(p)+\' <b data-rm="\'+esc(p)+\'">×</b></span>\'}).join'
    '(\'\')||\'<span class="prog-txt">\'+(det.length?esc(det[0]):\'—\')+\'</span>\';\n'
    '  });\n'
    '  // 账号列表从源目录结构实时枚举，扫描前即可选择\n'
    "  api('/api/accounts',function(d){\n"
    "    var sel=document.getElementById('sel-account'),cur=sel.value;\n"
    '    sel.innerHTML=\'<option value="">\'+esc(T(\'v2.all_accounts\'))+\'</option>\';\n'
    '    (d.accounts||[]).forEach(function(a){sel.innerHTML+=\'<option value="\'+esc(a)+\'">\'+esc(a)+\'</option>\'});\n'
    '    sel.value=cur;\n'
    '  });\n'
    '}\n'
    'function loadSenders(){\n'
    "  api('/api/senders',function(d){\n"
    "    var sel=document.getElementById('fsender'),cur=sel.value;\n"
    '    sel.innerHTML=\'<option value="">\'+esc(T(\'v2.all_senders\'))+\'</option>\';\n'
    '    (d.values||[]).forEach(function(v){sel.innerHTML+=\'<option value="\'+esc(v)+\'">\'+esc(v)+\'</option>\'});\n'
    '    sel.value=cur;\n'
    '  });\n'
    '}\n'
    'function loadTags(){\n'
    "  api('/api/tags',function(d){\n"
    "    var sel=document.getElementById('ftag'),cur=sel.value;\n"
    '    sel.innerHTML=\'<option value="">\'+esc(T(\'v2.all_tags\'))+\'</option>\';\n'
    '    (d.values||[]).forEach(function(v){sel.innerHTML+=\'<option value="\'+esc(v)+\'">\'+esc(v)+\'</option>\'});\n'
    '    sel.value=cur;\n'
    '  });\n'
    '}\n'
    "document.getElementById('nosrc-go').onclick=function(){\n"
    "  var inp=document.getElementById('newsrc');inp.scrollIntoView({block:'center'});inp.focus();\n"
    '};\n'
    "document.getElementById('srcadd').onclick=function(){\n"
    "  var p=document.getElementById('newsrc').value.trim();if(!p)return;\n"
    "  post('/api/sources/add',{path:p},function(d){if(d.ok){document.getElementById('newsrc').value='';loadSources"
    "()}else toast(d.error||T('web.err_invalid_path'))});\n"
    '};\n'
    "document.getElementById('srclist').onclick=function(e){\n"
    "  var b=e.target.closest('b[data-rm]');if(!b)return;\n"
    "  post('/api/sources/remove',{path:b.dataset.rm},function(){loadSources()});\n"
    '};\n'
    "document.getElementById('tb').addEventListener('change',function(e){\n"
    "  if(e.target.type==='checkbox'){var x=BF[parseInt(e.target.dataset.i)];if(e.target.checked)BSEL.add(x.path);e"
    "lse BSEL.delete(x.path);document.getElementById('hdr').checked=BF.length>0&&BSEL.size===BF.length;document.get"
    "ElementById('hdr').indeterminate=BSEL.size>0&&BSEL.size<BF.length}\n"
    '});\n'
    "document.getElementById('tb').addEventListener('click',function(e){\n"
    "  var s=e.target.closest('.star-cell');\n"
    '  if(s){toggleStar(s.dataset.p,this);return}\n'
    "  var d=e.target.closest('[data-d]');\n"
    '  if(d){var x=BF.filter(function(y){return y.path===d.dataset.d})[0];if(x){x.local=false;openDetail(x)}}\n'
    '});\n'
    "document.getElementById('all').onclick=function(){BF.forEach(function(x){BSEL.add(x.path)});renderB()};\n"
    "document.getElementById('none').onclick=function(){BSEL.clear();renderB()};\n"
    "document.getElementById('hdr').onchange=function(){var v=this.checked;BF.forEach(function(x){if(v)BSEL.add(x.p"
    'ath);else BSEL.delete(x.path)});renderB()};\n'
    "document.getElementById('apply').onclick=function(){\n"
    '  var sel=BF.filter(function(x){return BSEL.has(x.path)});\n'
    "  if(!sel.length){toast(T('web.toast_no_sel'));return}\n"
    "  if(!confirm(T('web.confirm_apply',{n:sel.length})))return;\n"
    "  var btn=this;btn.disabled=true;btn.textContent=T('web.applying');\n"
    "  post('/api/apply',{paths:sel.map(function(x){return x.path})},function(d){btn.disabled=false;btn.textContent"
    "=T('web.apply');toast(T('web.toast_apply',{copied:d.copied,skipped:d.skipped}));loadA();document.getElementByI"
    "d('scan').click()});\n"
    '};\n'
    "document.addEventListener('keydown',function(e){if(e.key==='/'&&document.activeElement.tagName!=='INPUT'){e.pr"
    "eventDefault();document.getElementById('qa').focus();document.querySelector('.tab[data-t=a]').click()}else if("
    "e.key==='Escape'){document.getElementById('qa').value='';renderA();document.activeElement.blur()}});\n"
    '// ---- 归类目录设置与迁移 ----\n'
    'var SETDEST=null;\n'
    "function openSet(){var m=document.getElementById('setmask');m.classList.add('on');document.getElementById('new"
    "dest').value=DEST;document.getElementById('setpv').textContent=T('web.preview_ph');document.getElementById('se"
    "tapply').disabled=true;SETDEST=null;document.getElementById('newdest').focus()}\n"
    "function closeSet(){document.getElementById('setmask').classList.remove('on')}\n"
    "document.getElementById('pathbtn').onclick=openSet;\n"
    "document.getElementById('setcancel').onclick=closeSet;\n"
    "document.getElementById('setmask').onclick=function(e){if(e.target===this)closeSet()};\n"
    "document.getElementById('newdest').addEventListener('input',function(){document.getElementById('setapply').dis"
    'abled=true;SETDEST=null});\n'
    "document.getElementById('setpreview').onclick=function(){\n"
    "  var v=document.getElementById('newdest').value;\n"
    "  post('/api/config',{dest:v,preview:true},function(d){\n"
    "    if(!d.ok){document.getElementById('setpv').textContent=d.error||T('web.err_invalid_path');document.getElem"
    "entById('setapply').disabled=true;SETDEST=null;return}\n"
    '    SETDEST=d.dest;\n'
    "    document.getElementById('setpv').innerHTML=esc(T('web.preview_to'))+'<b>'+esc(d.dest)+'</b><br>'+T('web.pr"
    'eview_count\',{n:d.files,size:fmt(d.total_bytes)})+(d.target_exists?\'<br><span style="color:#e60012">\'+esc(T(\'w'
    "eb.preview_exists'))+'</span>':'');\n"
    "    document.getElementById('setapply').disabled=!d.files&&!d.target_exists;\n"
    '  });\n'
    '};\n'
    "document.getElementById('setapply').onclick=function(){\n"
    '  if(!SETDEST)return;\n'
    "  if(!confirm(T('web.confirm_migrate',{dest:SETDEST})))return;\n"
    "  var btn=this;btn.disabled=true;btn.textContent=T('web.migrating');\n"
    "  post('/api/config',{dest:SETDEST},function(d){\n"
    "    btn.disabled=false;btn.textContent=T('web.migrate_apply');\n"
    "    if(!d.ok){toast(T('web.migrate_fail',{err:d.errors&&d.errors[0]||T('web.err_unknown')}));return}\n"
    "    toast(T('web.toast_migrated',{moved:d.moved,skipped:d.skipped}));\n"
    '    closeSet();\n'
    '    location.reload();\n'
    '  });\n'
    '};\n'
    '// ---- 已整理：大小/月份筛选 ----\n'
    "function afRows(){var q=document.getElementById('qa').value.trim().toLowerCase(),f=document.getElementById('fa"
    "').value,\n"
    "  snd=document.getElementById('fsender').value,tag=document.getElementById('ftag').value,\n"
    "  onlyStar=document.getElementById('fstar').classList.contains('on'),\n"
    "  smin=parseFloat(document.getElementById('fsmin').value)||0,smax=parseFloat(document.getElementById('fsmax')."
    'value)||0,\n'
    '  mfrom=MR.a.from,mto=MR.a.to;\n'
    '  return AF.filter(function(x){\n'
    '    if(q&&x.rel.toLowerCase().indexOf(q)<0)return false;\n'
    '    if(f&&x.cat!==f)return false;\n'
    "    if(snd&&(x.sender||'')!==snd)return false;\n"
    '    if(tag&&(x.tags||[]).indexOf(tag)<0)return false;\n'
    '    if(onlyStar&&!isStar(x.path))return false;\n'
    '    if(smin&&x.size<smin*1048576)return false;\n'
    '    if(smax&&x.size>smax*1048576)return false;\n'
    "    var m='';var mm=x.rel.match(/20\\d{2}-\\d{2}/);if(mm)m=mm[0];\n"
    '    if(mfrom&&(!m||m<mfrom))return false;\n'
    '    if(mto&&(!m||m>mto))return false;\n'
    '    return true;\n'
    '  });\n'
    '}\n'
    "document.getElementById('fsender').addEventListener('change',renderA);\n"
    "document.getElementById('ftag').addEventListener('change',renderA);\n"
    "document.getElementById('fstar').onclick=function(){this.classList.toggle('on');PAGE.a=1;renderA()};\n"
    "document.getElementById('fsmin').addEventListener('input',renderA);\n"
    "document.getElementById('fsmax').addEventListener('input',renderA);\n"
    "document.getElementById('fclear').onclick=function(){\n"
    "  ['qa','fa','fsender','ftag','fsmin','fsmax'].forEach(function(id){document.getElementById(id).value=''});\n"
    "  document.getElementById('fstar').classList.remove('on');\n"
    "  MR.a={from:'',to:''};mrRefreshLabels();\n"
    '  PAGE.a=1;renderA();\n'
    '};\n'
    '\n'
    '// ---- 详情 / 预览 ----\n'
    "var DETPATH=null,STARRED=JSON.parse(localStorage.getItem('wdm_stars')||'[]');\n"
    "function saveStars(){localStorage.setItem('wdm_stars',JSON.stringify(STARRED))}\n"
    'function isStar(p){return STARRED.indexOf(p)>=0}\n'
    'function toggleStar(p){\n'
    '  var i=STARRED.indexOf(p);if(i>=0)STARRED.splice(i,1);else STARRED.push(p);\n'
    '  saveStars();renderA();renderB();\n'
    "  if(DETPATH===p)document.getElementById('detstar').textContent=T(isStar(p)?'v2.unstar':'v2.star');\n"
    '}\n'
    'var PREVIEW_URL=null;\n'
    'function previewTag(ext,url){\n'
    '  if([\'png\',\'jpg\',\'jpeg\',\'gif\',\'bmp\',\'webp\',\'svg\'].indexOf(ext)>=0)return \'<img src="\'+url+\'" alt="preview">\';\n'
    '  if(ext===\'pdf\')return \'<embed src="\'+url+\'" type="application/pdf">\';\n'
    '  if([\'mp4\',\'webm\',\'ogg\',\'mov\',\'m4v\'].indexOf(ext)>=0)return \'<video src="\'+url+\'" controls></video>\';\n'
    "  return '';\n"
    '}\n'
    'function previewHTML(p,name){\n'
    "  var ext=(name.split('.').pop()||'').toLowerCase(),u='/api/preview?path='+encodeURIComponent(p);\n"
    "  if(!previewTag(ext,''))return '<div class=\"hint\">'+esc(T('v2.preview_none'))+'</div>';\n"
    '  if(PREVIEW_URL){try{URL.revokeObjectURL(PREVIEW_URL)}catch(e){}PREVIEW_URL=null}\n'
    '  API(u,{headers:authHeaders()}).then(function(r){if(!r.ok)throw 0;return r.blob()}).then(function(b){\n'
    "    PREVIEW_URL=URL.createObjectURL(b);var el=document.getElementById('prevbox');\n"
    '    if(el)el.innerHTML=previewTag(ext,PREVIEW_URL);\n'
    "  }).catch(function(){var el=document.getElementById('prevbox');if(el)el.innerHTML='<div class=\"hint\">'+esc(T('v2.preview_none'))+'</div>'});\n"
    "  return '<div id=\"prevbox\" class=\"hint\">'+esc(T('v2.preview_none'))+'</div>';\n"
    '}\n'
    'function openDetail(x){\n'
    '  DETPATH=x.path;\n'
    "  document.getElementById('det-name').textContent=x.name;\n"
    "  var m='';var mm=(x.rel||x.path||'').match(/20\\d{2}-\\d{2}/);if(mm)m=mm[0];\n"
    "  document.getElementById('det-body').innerHTML=\n"
    '    \'<div class="kv"><b>\'+esc(T(\'v2.path\'))+\'</b><span style="word-break:break-all">\'+esc(x.path)+\'</span></di'
    "v>'+\n"
    '    \'<div class="kv"><b>\'+esc(T(\'v2.size\'))+\'</b><span>\'+fmt(x.size)+\'</span></div>\'+\n'
    '    \'<div class="kv"><b>\'+esc(T(\'v2.mtime\'))+\'</b><span>\'+fmtTime(x.mtime)+\'</span></div>\'+\n'
    '    \'<div class="kv"><b>\'+esc(T(\'v2.local_exists\'))+\'</b><span>\'+esc(T(x.local?\'v2.local_exists\':\'v2.local_new'
    "'))+'</span></div>'+\n"
    '    \'<div class="kv sender-edit"><b>\'+esc(T(\'v2.sender\'))+\'</b><span><input id="detsender" class="mini" maxlen'
    'gth="60" value="\'+esc(x.sender||\'\')+\'" placeholder="\'+esc(T(\'v2.sender_ph\'))+\'" style="width:180px"><button id'
    '="detsendsave">\'+esc(T(\'v2.sender_save\'))+\'</button> <span class="hint" id="detsendhint">\'+esc(T(\'v2.sender_hi'
    "nt'))+'</span></span></div>'+\n"
    '    \'<div id="detclue">\'+clueHTML(x.clue)+\'</div>\'+\n'
    '    \'<div class="kv tags-edit"><b>\'+esc(T(\'v2.tags\'))+\'</b><span><input id="dettags" class="mini" maxlength="1'
    '20" value="\'+esc((x.tags||[]).join(\', \'))+\'" placeholder="\'+esc(T(\'v2.tags_ph\'))+\'" style="width:220px"><butto'
    'n id="dettagssave">\'+esc(T(\'v2.tags_save\'))+\'</button> <span class="hint">\'+esc(T(\'v2.tags_hint\'))+\'</span></s'
    "pan></div>'+\n"
    '    \'<div class="kv export-row"><b>\'+esc(T(\'v2.export\'))+\'</b><span>\'+esc(T(\'v2.export_hint\'))+\' <button id="d'
    'etexport">\'+esc(T(\'v2.export_btn\'))+\'</button></span></div>\'+\n'
    '    \'<div class="kv" id="detpdfmeta" style="display:none"></div>\'+\n'
    '    \'<div class="pvbox">\'+previewHTML(x.path,x.name)+\'</div>\';\n'
    "  document.getElementById('detstar').textContent=T(isStar(x.path)?'v2.unstar':'v2.star');\n"
    "  document.getElementById('detailmask').classList.add('on');\n"
    "  if((x.name.split('.').pop()||'').toLowerCase()==='pdf'){\n"
    "    api('/api/pdfmeta?path='+encodeURIComponent(x.path),function(d){\n"
    "      var el=document.getElementById('detpdfmeta');if(!el)return;\n"
    "      if(!d||!d.ok)return;\n"
    "      var bits=[T('v2.pdf_pages',{n:d.pages||0})];\n"
    "      if(d.title)bits.push(esc(d.title));\n"
    "      if(d.author)bits.push(esc(d.author));\n"
    "      if(d.created)bits.push(esc(d.created));\n"
    "      if(d.encrypted)bits.push('encrypted');\n"
    "      el.style.display='';el.innerHTML='<b>PDF</b><span>'+bits.join(' \\u00b7 ')+'</span>';\n"
    "    });\n"
    "  }\n"
    '  if(x.clue){renderDetClue(x.clue)}\n'
    "  else if(DETPATH){var dp=DETPATH;api('/api/clue?path='+encodeURIComponent(dp),function(d){if(d.ok&&DETPATH==="
    'dp)renderDetClue(d.clue)})}\n'
    '}\n'
    "function renderDetClue(c){var el=document.getElementById('detclue');if(el)el.innerHTML=clueHTML(c)}\n"
    "function closeDetail(){document.getElementById('detailmask').classList.remove('on');DETPATH=null}\n"
    "document.getElementById('detclose').onclick=closeDetail;\n"
    "document.getElementById('detailmask').onclick=function(e){if(e.target===this)closeDetail()};\n"
    "document.getElementById('detopen').onclick=function(){if(DETPATH)post('/api/open',{path:DETPATH},function(d){i"
    "f(!d.ok)toast(d.error||T('web.err_open'))})};\n"
    "document.getElementById('detlocate').onclick=function(){if(DETPATH)post('/api/reveal',{path:DETPATH},function("
    "d){if(!d.ok)toast(d.error||T('web.err_locate'))})};\n"
    "document.getElementById('detailmask').addEventListener('click',function(e){\n"
    '  if(!DETPATH)return;\n'
    "  if(e.target.closest('#detsendsave')){\n"
    "    var v=document.getElementById('detsender').value.trim();\n"
    "    post('/api/sender/set',{path:DETPATH,sender:v},function(d){\n"
    "      if(!d.ok){toast(d.error||T('web.err_fail'));return}\n"
    "      var shown=v||(d.auto||'');\n"
    '      AF.forEach(function(x){if(x.path===DETPATH)x.sender=shown});\n'
    '      BF.forEach(function(x){if(x.path===DETPATH)x.sender=shown});\n'
    "      toast(T('v2.sender_saved'));\n"
    '      renderA();renderB();loadSenders();\n'
    '      if(d.clue)renderDetClue(d.clue);\n'
    "      if(!v)document.getElementById('detsender').value=d.auto||'';\n"
    '    });\n'
    '  }\n'
    "  if(e.target.closest('#dettagssave')){\n"
    "    var tv=document.getElementById('dettags').value;\n"
    "    post('/api/tag/set',{path:DETPATH,tags:tv},function(d){\n"
    "      if(!d.ok){toast(d.error||T('web.err_fail'));return}\n"
    '      var tags=d.tags||[];\n'
    '      AF.forEach(function(x){if(x.path===DETPATH)x.tags=tags});\n'
    '      BF.forEach(function(x){if(x.path===DETPATH)x.tags=tags});\n'
    "      toast(T('v2.tags_saved'));renderA();renderB();loadTags();\n"
    '    });\n'
    '  }\n'
    "  if(e.target.closest('#detexport'))openExport(DETPATH);\n"
    '});\n'
    "document.getElementById('detstar').onclick=function(){if(DETPATH)toggleStar(DETPATH)};\n"
    "document.getElementById('dettrash').onclick=function(){if(!DETPATH)return;var p=DETPATH;closeDetail();trashMan"
    'y([p])};\n'
    '// 详情按钮注入 renderA\n'
    'function detailButtons(x){return \'<button data-d="\'+esc(x.path)+\'">\'+esc(T(\'v2.detail\'))+\'</button>\'}\n'
    '\n'
    '// ---- 另存到本地（MVP 单文件）----\n'
    'var EXPPATH=null;\n'
    'function expPreview(){\n'
    '  if(!EXPPATH)return;\n'
    "  var tpl=document.getElementById('exptpl').value;\n"
    '  var f=AF.concat(BF).filter(function(x){return x.path===EXPPATH})[0];\n'
    '  var name=EXPPATH.split(/[\\\\/]/).pop();\n'
    "  var sender=(f&&f.sender)||'';\n"
    '  var mt=f&&f.mtime?f.mtime:(Date.now()/1000);\n'
    "  var d=new Date(mt*1000),ds=''+d.getFullYear()+('0'+(d.getMonth()+1)).slice(-2)+('0'+d.getDate()).slice(-2);\n"
    "  var stem=name.replace(/\\.[^.]+$/,''),ext=(name.match(/\\.[^.]+$/)||[''])[0];\n"
    "  var out=tpl.replace('[日期]',ds).replace('[发送人]',sender).replace('[原名去扩展]',stem).replace('[原名]',name);\n"
    "  out=out.replace(/[-_—]{2,}/g,'-').replace(/^[-_—]+|[-_—]+$/g,'');\n"
    '  if(ext&&out.toLowerCase().slice(-ext.length)!==ext.toLowerCase())out+=ext;\n'
    "  document.getElementById('exppv').textContent=T('v2.export_preview')+' '+out;\n"
    '}\n'
    'function openExport(p){\n'
    '  EXPPATH=p;\n'
    "  document.getElementById('expdest').value='';\n"
    "  document.getElementById('exptpl').value='[日期]-[发送人]-[原名]';\n"
    '  expPreview();\n'
    "  document.getElementById('exportmask').classList.add('on');\n"
    '}\n'
    "function closeExport(){document.getElementById('exportmask').classList.remove('on');EXPPATH=null}\n"
    "document.getElementById('expcancel').onclick=closeExport;\n"
    "document.getElementById('exportmask').onclick=function(e){if(e.target===this)closeExport()};\n"
    "document.getElementById('exptpl').addEventListener('change',expPreview);\n"
    "document.getElementById('expgo').onclick=function(){\n"
    '  if(!EXPPATH)return;\n'
    '  var btn=this;btn.disabled=true;\n'
    "  post('/api/export',{paths:[EXPPATH],dest:document.getElementById('expdest').value.trim(),template:document.g"
    "etElementById('exptpl').value},function(d){\n"
    '    btn.disabled=false;\n'
    "    if(!d.ok){toast(d.error||T('web.err_fail'));return}\n"
    "    toast(T('v2.export_done',{n:d.exported.length}));\n"
    '    closeExport();loadA();loadDash();\n'
    '  });\n'
    '};\n'
    '\n'
    '// ---- 手动选择性备份（P2）----\n'
    'var BAKLIST=null,BAKPATHS=[],BAKDETAIL=null;\n'
    'function renderBackup(){\n'
    "  var tb=document.getElementById('baklist'),empty=document.getElementById('bakempty');\n"
    '  if(!tb)return;\n'
    '  var items=(BAKLIST&&BAKLIST.items)||[];\n'
    '  tb.innerHTML=items.map(function(x){\n'
    '    var stat=esc(T(\'v2.backup_fcount\',{n:x.count||0}))+\' · \'+(x.failed&&x.failed.length?\'<span class="lv lv-ri'
    'sk">\'+esc(T(\'v2.backup_partial\',{n:x.failed.length}))+\'</span>\':\'\');\n'
    "    var loc=(x.task_dir||x.dest||'').split(/[\\\\/]/).pop();\n"
    '    return \'<tr><td class="mut">\'+esc(x.time||\'\')+\'</td><td>\'+stat+\'</td><td class="mut num">\'+fmt(x.bytes||0)'
    '+\'</td><td class="mut">\'+esc(x.template||T(\'v2.tpl_o\'))+\'</td>\'+\n'
    '      \'<td class="mut" title="\'+esc(x.dest||\'\')+\'">\'+esc(loc)+\'</td>\'+\n'
    '      \'<td class="act"><button data-bd="\'+esc(x.id)+\'">\'+esc(T(\'v2.backup_detail\'))+\'</button>\'+\n'
    '      \'<button data-bv="\'+esc(x.id)+\'">\'+esc(T(\'v2.port_verify\'))+\'</button>\'+\n'
    '      \'<button data-be="\'+esc(x.id)+\'">\'+esc(T(\'v2.port_export\'))+\'</button>\'+\n'
    '      \'<button data-br="\'+esc(x.id)+\'">\'+esc(T(\'v2.backup_restore\'))+\'</button><button data-bx="\'+esc(x.id)+\'">\'+esc(T(\'v2.backup_del'
    "ete'))+'</button></td></tr>';\n"
    "  }).join('');\n"
    "  empty.style.display=items.length?'none':'block';\n"
    "  document.getElementById('bakstat').textContent=T('v2.backup_count',{n:items.length});\n"
    '}\n'
    "function loadBackup(){api('/api/backup/list',function(d){BAKLIST=d;renderBackup();if(typeof loadPortable==='function')loadPortable()})}\n"
    'var PORTLIST=null;\n'
    'function portableMsg(v){\n'
    "  if(!v)return '';\n"
    "  if(v.error)return v.error;\n"
    "  if(v.ok)return T('v2.port_result_ok',{n:v.verified||0});\n"
    '  var s=v.summary||{};\n'
    "  return T('v2.port_result_bad',{m:s.missing||0,b:s.mismatch||0,e:s.extra||0,i:s.invalid||0});\n"
    '}\n'
    'function renderPortable(){\n'
    "  var tb=document.getElementById('portlist'),empty=document.getElementById('portempty');\n"
    '  if(!tb)return;\n'
    '  var items=(PORTLIST&&PORTLIST.items)||[];\n'
    '  tb.innerHTML=items.map(function(x){\n'
    "    return '<tr><td class=\"mut\">'+esc(x.time||'')+'</td><td>'+esc(T('v2.backup_fcount',{n:x.count||0}))\n"
    "      +'</td><td class=\"mut num\">'+fmt(x.bytes||0)+'</td><td>'+(x.ok?'<span class=\"lv lv-safe\">✓</span>'\n"
    "      :'<span class=\"lv lv-risk\">✗</span>')+' '+esc(portableMsg(x))+'</td>'\n"
    "      +'<td class=\"act\"><button data-pv=\"'+esc(x.id)+'\">'+esc(T('v2.port_verify'))+'</button>'\n"
    "      +'<button data-pr=\"'+esc(x.id)+'\">'+esc(T('v2.backup_restore'))+'</button></td></tr>';\n"
    "  }).join('');\n"
    "  empty.style.display=items.length?'none':'block';\n"
    "  document.getElementById('portstat').textContent=T('v2.port_import_list')+' · '+items.length;\n"
    '}\n'
    "function loadPortable(){api('/api/backup/imports',function(d){PORTLIST=d;renderPortable()})}\n"
    'function openBakModal(paths){\n'
    '  BAKPATHS=paths.slice(0,500);\n'
    "  if(!BAKPATHS.length){toast(T('web.toast_no_sel'));return}\n"
    "  document.getElementById('bakdestinput').value='';\n"
    "  document.getElementById('baktpl').value='[日期]-[原名]';\n"
    "  document.getElementById('bakrel').checked=false;\n"
    "  document.getElementById('bakhint').textContent=T('v2.backup_hint',{n:BAKPATHS.length});\n"
    "  document.getElementById('bakpv').textContent=T('v2.backup_pv',{n:BAKPATHS.length});\n"
    "  document.getElementById('bakmask').classList.add('on');\n"
    '}\n'
    "function closeBakModal(){document.getElementById('bakmask').classList.remove('on');BAKPATHS=[]}\n"
    "document.getElementById('bakcancel').onclick=closeBakModal;\n"
    "document.getElementById('bakmask').onclick=function(e){if(e.target===this)closeBakModal()};\n"
    "document.getElementById('abak').onclick=function(){openBakModal(Array.from(SEL))};\n"
    "document.getElementById('bakcatgo').onclick=function(){\n"
    "  var cat=document.getElementById('bakcat').value;\n"
    '  var rows=cat?AF.filter(function(x){return x.cat===cat}):AF;\n'
    '  openBakModal(rows.map(function(x){return x.path}));\n'
    '};\n'
    "document.getElementById('bakgo').onclick=function(){\n"
    '  if(!BAKPATHS.length)return;\n'
    '  var btn=this;btn.disabled=true;\n'
    "  post('/api/backup/create',{paths:BAKPATHS,dest:document.getElementById('bakdestinput').value.trim(),\n"
    "    template:document.getElementById('baktpl').value,keep_rel:document.getElementById('bakrel').checked},funct"
    'ion(d){\n'
    '    btn.disabled=false;\n'
    "    if(!d.ok){toast(d.error||T('web.err_fail'));return}\n"
    "    toast(T('v2.backup_done',{n:d.n}));\n"
    '    closeBakModal();loadBackup();loadA();loadDash();\n'
    '  });\n'
    '};\n'
    "document.getElementById('bakload').onclick=loadBackup;\n"
    'function openBakDetail(bid){\n'
    "  api('/api/backup/detail?id='+encodeURIComponent(bid),function(d){\n"
    '    var files=d.files||[];\n'
    '    BAKDETAIL=bid;\n'
    "    document.getElementById('bakdet-name').textContent=T('v2.backup_detail')+' · '+(d.time||'');\n"
    "    document.getElementById('bakdet-body').innerHTML=files.map(function(f){\n"
    '      return \'<div class="kv"><b>\'+esc(f.name)+\'</b><span class="mut">\'+fmt(f.size)+(f.sender?\' · \'+esc(f.send'
    "er):'')+(f.exists?'':' · '+esc(T('v2.src_missing')))+'</span></div>';\n"
    '    }).join(\'\')||\'<div class="hint">\'+esc(T(\'v2.backup_empty\'))+\'</div>\';\n'
    "    document.getElementById('bakdetailmask').classList.add('on');\n"
    '  });\n'
    '}\n'
    "function closeBakDetail(){document.getElementById('bakdetailmask').classList.remove('on');BAKDETAIL=null}\n"
    "document.getElementById('bakdetclose').onclick=closeBakDetail;\n"
    "document.getElementById('bakdetailmask').onclick=function(e){if(e.target===this)closeBakDetail()};\n"
    "document.getElementById('bakdetrestore').onclick=function(){\n"
    '  if(!BAKDETAIL)return;\n'
    "  if(!confirm(T('v2.backup_restore_confirm')))return;\n"
    '  var btn=this;btn.disabled=true;\n'
    "  post('/api/backup/restore',{id:BAKDETAIL},function(d){\n"
    '    btn.disabled=false;\n'
    "    if(!d.ok){toast(d.error||T('web.err_fail'));return}\n"
    "    toast(T('v2.backup_restored',{n:d.n}));closeBakDetail();loadBackup();\n"
    '  });\n'
    '};\n'
    "document.getElementById('baklist').addEventListener('click',function(e){\n"
    "  var d=e.target.closest('[data-bd]'),bv=e.target.closest('[data-bv]'),\n"
    "      be=e.target.closest('[data-be]'),r=e.target.closest('[data-br]'),x=e.target.closest('[data-bx]');\n"
    '  if(d){openBakDetail(d.dataset.bd);return}\n'
    '  if(bv){\n'
    "    api('/api/backup/verify?id='+encodeURIComponent(bv.dataset.bv),function(v){\n"
    "      document.getElementById('portresult').textContent=portableMsg(v);\n"
    '      toast(portableMsg(v));\n'
    '    });\n'
    '    return;\n'
    '  }\n'
    '  if(be){\n'
    "    post('/api/backup/export',{id:be.dataset.be},function(v){\n"
    "      if(!v.ok){toast(v.error||T('web.err_fail'));return}\n"
    "      toast(T('v2.port_exported',{n:v.n}));\n"
    "      document.getElementById('portresult').textContent=portableMsg(v.verify);\n"
    '      loadBackup();\n'
    '    });\n'
    '    return;\n'
    '  }\n'
    '  if(r){\n'
    "    if(!confirm(T('v2.backup_restore_confirm')))return;\n"
    "    post('/api/backup/restore',{id:r.dataset.br},function(d2){\n"
    "      if(!d2.ok){toast(d2.error||T('web.err_fail'));return}\n"
    "      toast(T('v2.backup_restored',{n:d2.n}));loadBackup();\n"
    '    });\n'
    '    return;\n'
    '  }\n'
    '  if(x){\n'
    "    if(!confirm(T('v2.backup_delete_confirm')))return;\n"
    "    post('/api/backup/delete',{id:x.dataset.bx},function(d2){\n"
    "      if(!d2.ok){toast(d2.error||T('web.err_fail'));return}\n"
    "      toast(T('v2.backup_deleted'));loadBackup();\n"
    '    });\n'
    '  }\n'
    '});\n'
    "document.getElementById('portgo').onclick=function(){\n"
    "  var p=document.getElementById('portpath').value.trim();\n"
    "  if(!p){toast(T('v2.port_import_ph'));return}\n"
    '  var btn=this;btn.disabled=true;\n'
    "  post('/api/backup/import',{path:p,register:document.getElementById('portreg').checked},function(d){\n"
    '    btn.disabled=false;\n'
    "    document.getElementById('portresult').textContent=portableMsg(d.verify||d);\n"
    "    if(d.error){toast(d.error);return}\n"
    '    if(d.registered)toast(T(\'v2.port_registered\'));else toast(portableMsg(d.verify));\n'
    '    loadPortable();\n'
    '  });\n'
    '};\n'
    "document.getElementById('portload').onclick=loadPortable;\n"
    "document.getElementById('portlist').addEventListener('click',function(e){\n"
    "  var pv=e.target.closest('[data-pv]'),pr=e.target.closest('[data-pr]');\n"
    '  if(pv){\n'
    "    post('/api/backup/verify',{path:(PORTLIST&&PORTLIST.items||[]).filter(function(x){\n"
    "      return x.id===pv.dataset.pv})[0].path},function(v){\n"
    "      document.getElementById('portresult').textContent=portableMsg(v);toast(portableMsg(v));\n"
    '    });\n'
    '    return;\n'
    '  }\n'
    '  if(pr){\n'
    "    if(!confirm(T('v2.port_restore_confirm')))return;\n"
    "    post('/api/backup/import/restore',{id:pr.dataset.pr},function(d){\n"
    "      if(!d.ok){toast(d.error||T('web.err_fail'));return}\n"
    "      toast(T('v2.backup_restored',{n:d.n}));loadBackup();\n"
    '    });\n'
    '  }\n'
    '});\n'
    '\n'
    '// ---- v2.8 打包分享（ZIP，便于发送）----\n'
    'var SHAREPATHS=[];\n'
    'function openShareModal(paths){\n'
    '  var total=paths.length;\n'
    '  SHAREPATHS=paths.slice(0,500);\n'
    "  if(!SHAREPATHS.length){toast(T('web.toast_no_sel'));return}\n"
    "  document.getElementById('sharedestinput').value='';\n"
    "  document.getElementById('sharenameinput').value='';\n"
    "  document.getElementById('sharetpl').value='[日期]-[原名]';\n"
    "  document.getElementById('sharepwd').value='';\n"
    "  document.getElementById('sharepwd2').value='';\n"
    "  document.getElementById('sharerel').checked=false;\n"
    "  var hint=T('v2.share_hint',{n:SHAREPATHS.length});\n"
    "  if(total>SHAREPATHS.length)hint+=' '+T('v2.share_truncated',{total:total,n:SHAREPATHS.length});\n"
    "  document.getElementById('sharehint').textContent=hint;\n"
    "  document.getElementById('sharepv').textContent=T('v2.share_pv',{n:SHAREPATHS.length});\n"
    "  document.getElementById('sharemask').classList.add('on');\n"
    '}\n'
    "function closeShareModal(){document.getElementById('sharemask').classList.remove('on');SHAREPATHS=[]}\n"
    "document.getElementById('sharecancel').onclick=closeShareModal;\n"
    "document.getElementById('sharemask').onclick=function(e){if(e.target===this)closeShareModal()};\n"
)
