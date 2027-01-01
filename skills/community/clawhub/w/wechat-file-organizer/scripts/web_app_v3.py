# -*- coding: utf-8 -*-
"""P2 前端交互脚本（追加于 web_app.JS + web_app_v2.JS_V2 之后，单一 <script> 内）。

覆盖：源-副本腾空间向导、官方发送人映射 CSV 导入、PDF 引擎状态/逐页复核、
      到期提醒与项目自定义视图。全部复用既有 api/post/toast/esc/fmt/T。
"""

JS_V3 = r"""
// 文案键映射（静态检查要求 T() 使用字面量键，动态原因码经映射表取值）
var P2_SW_R={ready:'v2.sw_r_ready',dst_missing:'v2.sw_r_dst_missing',dst_changed:'v2.sw_r_dst_changed',src_changed:'v2.sw_r_src_changed',unauthorized:'v2.sw_r_unauthorized',copy_denied:'v2.sw_r_copy_denied'};
var P2_PS_R={no_renderer:'v2.ps_no_renderer',no_font:'v2.ps_no_font',no_ocr:'v2.ps_no_ocr'};
var P2_PS_SRC={text:'v2.ps_src_text',ocr:'v2.ps_src_ocr',empty:'v2.ps_scanned'};
var P2_DR_LV={overdue:'v2.dr_level_overdue',due_soon:'v2.dr_level_due_soon',upcoming:'v2.dr_level_upcoming'};

// ---- P2: 源-副本腾空间向导 ----
var P2SW={keys:{}};
function loadSpaceWizard(){
  api('/api/p2/space/preview',function(d){
    var box=document.getElementById('swlist');
    var items=d.items||[], ready=(d.summary||{}).ready||0;
    P2SW.keys={};
    items.forEach(function(x){P2SW.keys[x.key]=x});
    document.getElementById('swstat').textContent=ready?T('v2.sw_ready',{n:ready,s:fmt((d.summary||{}).bytes||0)}):T('v2.sw_none');
    document.getElementById('swrecycle').disabled=!ready;
    if(!items.length){box.innerHTML='';return}
    var h='<div class="tw"><table><thead><tr><th style="width:30px"></th><th data-i18n="col.name">文件名</th><th data-i18n="v2.sw_title">源-副本腾空间向导</th><th data-i18n="col.size">大小</th></tr></thead><tbody>';
    items.forEach(function(x){
      h+='<tr><td><input type="checkbox" class="swsel" data-k="'+esc(x.key)+'"'+(x.ready?'':' disabled')+'></td>'
        +'<td>'+esc(x.src.split(/[\\/]/).pop())+'</td>'
        +'<td>'+T(P2_SW_R[x.reason]||'v2.sw_r_unauthorized')+'</td><td>'+fmt(x.size||0)+'</td></tr>';
    });
    box.innerHTML=h+'</tbody></table></div>';
    var sels=box.querySelectorAll('.swsel');
    for(var i=0;i<sels.length;i++)sels[i].onchange=function(){
      var any=false;for(var j=0;j<sels.length;j++)if(sels[j].checked)any=true;
      document.getElementById('swrecycle').disabled=!any;
    };
  });
}
function p2RecycleSources(){
  var box=document.getElementById('swlist'), keys=[];
  var sels=box.querySelectorAll('.swsel');
  for(var i=0;i<sels.length;i++)if(sels[i].checked)keys.push(sels[i].getAttribute('data-k'));
  if(!keys.length)return;
  if(!window.confirm(T('v2.sw_confirm',{n:keys.length})))return;
  post('/api/p2/space/confirm',{keys:keys},function(c){
    if(!c.ok){toast(c.error||T('web.err_fail'));return}
    post('/api/p2/space/recycle',{keys:keys,confirm_token:c.confirm_token},function(r){
      toast(T('v2.sw_done',{n:r.recycled||0,r:(r.failed||[]).length}));
      loadSpaceWizard();
    });
  });
}

// ---- P2: 官方导出发送人映射 CSV 导入 ----
function p2ImportCsv(){
  var f=document.getElementById('aifile').files&&document.getElementById('aifile').files[0];
  if(!f)return;
  var rd=new FileReader();
  rd.onload=function(){
    post('/api/p2/aliases/import',{csv:rd.result,mode:'merge'},function(d){
      if(d.ok){toast(T('v2.ai_done',{a:d.added||0,m:d.merged||0,s:d.skipped||0}));loadAliases()}
      else toast(T('v2.ai_error',{e:d.error||''}));
    });
  };
  rd.readAsText(f);
  document.getElementById('aifile').value='';
}

// ---- P2: PDF 引擎状态与逐页只读复核 ----
function loadP2PdfStatus(){
  api('/api/p2/pdf/status',function(d){
    var el=document.getElementById('pdfstatus');
    if(d.ready){el.textContent=T('v2.ps_ready',{r:d.renderer||'OCR'});return}
    var rs=(d.reasons||[]).map(function(r){return T(P2_PS_R[r]||'v2.ps_no_renderer')});
    el.textContent=rs.join(' ｜ ');
  });
}
function p2PdfReview(){
  var p=document.getElementById('pdfrevpath').value.trim();
  if(!p){toast(T('v2.ps_path_ph'));return}
  api('/api/p2/pdf/pages?path='+encodeURIComponent(p),function(d){
    var el=document.getElementById('pdfrevout');
    if(!d.ok){el.textContent=d.error||T('web.err_fail');return}
    var h='';
    (d.pages||[]).forEach(function(x){
      h+='<div class="hint"><b>'+T('v2.ps_page',{n:x.page})+'</b> · '+T(P2_PS_SRC[x.source]||'v2.ps_src_text')+'</div>'
        +'<pre style="white-space:pre-wrap;max-height:180px;overflow:auto">'+esc(x.text||'')+'</pre>';
    });
    el.innerHTML=h||T('v2.ps_scanned');
  });
}

// ---- P2: 到期提醒与项目自定义视图 ----
function loadDueReminders(){
  api('/api/p2/due/list',function(d){
    var s=d.summary||{}, el=document.getElementById('drlist');
    document.getElementById('drstat').textContent=s.total?T('v2.dr_overdue',{n:s.overdue})+' · '+T('v2.dr_soon',{n:s.due_soon}):T('v2.dr_none');
    if(!(d.items||[]).length){el.innerHTML='';return}
    var h='<div class="tw"><table><thead><tr><th data-i18n="v2.dr_title">到期提醒与项目视图</th><th data-i18n="v2.inv_date">日期</th><th data-i18n="v2.dr_days">剩余</th><th data-i18n="v2.inv_amount">金额</th></tr></thead><tbody>';
    (d.items||[]).forEach(function(x){
      var days=x.days<0?T('v2.dr_past',{n:-x.days}):T('v2.dr_days',{n:x.days});
      h+='<tr><td>'+esc(x.title||x.project||x.path)+'</td><td>'+esc(x.due)+'</td><td>'+esc(days)+' · '+T(P2_DR_LV[x.level]||'v2.dr_level_upcoming')+'</td><td>'+esc(x.amount||'')+'</td></tr>';
    });
    el.innerHTML=h+'</tbody></table></div>';
  });
  api('/api/p2/views',function(d){
    var el=document.getElementById('drviews'), vs=d.views||[];
    if(!vs.length){el.innerHTML='<div class="empty" data-i18n="v2.dr_view_empty"></div>';return}
    var h='';
    vs.forEach(function(v){
      h+='<div class="cfg-row"><b>'+esc(v.name)+'</b>'
        +'<button data-p2view="'+esc(v.id)+'" data-p2act="apply">'+T('v2.dr_view_apply')+'</button>'
        +'<button data-p2view="'+esc(v.id)+'" data-p2act="delete">'+T('v2.dr_view_del')+'</button></div>';
    });
    el.innerHTML=h;
    var bs=el.querySelectorAll('button[data-p2view]');
    for(var i=0;i<bs.length;i++)bs[i].onclick=function(){
      var id=this.getAttribute('data-p2view'), act=this.getAttribute('data-p2act');
      if(act==='delete'){post('/api/p2/views/delete',{id:id},function(){loadDueReminders()});return}
      post('/api/p2/views/apply',{id:id},function(r){
        if(!r.ok){toast(r.error||T('web.err_fail'));return}
        toast(r.name+' / '+r.count+' · '+(r.due?JSON.stringify(r.due):''));
      });
    };
  });
}
function p2SaveView(){
  var d={name:document.getElementById('drvname').value.trim(),
         projects:document.getElementById('drvprojects').value,
         months:document.getElementById('drvmonths').value,
         doc_types:document.getElementById('drvtypes').value,
         due_window:document.getElementById('drvwindow').value};
  if(!d.name){toast(T('v2.dr_view_name'));return}
  post('/api/p2/views/save',d,function(r){
    if(r.ok){['drvname','drvprojects','drvmonths','drvtypes','drvwindow'].forEach(function(id){document.getElementById(id).value=''});loadDueReminders()}
    else toast(r.error||T('web.err_fail'));
  });
}

function p2Init(){
  var el;
  if((el=document.getElementById('swload')))el.onclick=loadSpaceWizard;
  if((el=document.getElementById('swrecycle')))el.onclick=p2RecycleSources;
  if((el=document.getElementById('aiimport')))el.onclick=function(){document.getElementById('aifile').click()};
  if((el=document.getElementById('aifile')))el.onchange=p2ImportCsv;
  if((el=document.getElementById('pdfrev')))el.onclick=p2PdfReview;
  if((el=document.getElementById('drload')))el.onclick=loadDueReminders;
  if((el=document.getElementById('drvsave')))el.onclick=p2SaveView;
  if(typeof loadDash==='function'){
    var _oldDash=loadDash;
    loadDash=function(){_oldDash();loadSpaceWizard()};
  }
  loadP2PdfStatus();
  loadDueReminders();
}
p2Init();
"""
