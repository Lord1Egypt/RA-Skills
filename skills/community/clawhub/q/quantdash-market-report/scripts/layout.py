CSS = """
*{box-sizing:border-box}body{margin:0;background:#f1f5f6;color:#192f43;font:16px/1.83 system-ui,"PingFang SC","Microsoft Yahei",sans-serif; font-variant-numeric:tabular-nums}header{background:#102d40;color:#fff;padding:17px 5%;letter-spacing:1px;font-weight:650}header span{color:#8ce1cb;float:right;font-size:14px}main{display:grid;grid-template-columns:208px minmax(0,1fr);max-width:1260px;margin:auto;gap:24px;padding:26px 20px 90px}article{min-width:0}aside{position:sticky;top:20px;align-self:start;max-height:94vh;overflow:auto}a{color:#006e69;text-underline-offset:4px}aside a{display:block;text-decoration:none;color:#355164;font-size:14px;padding:6px 11px;border-radius:6px}aside a:hover,aside a.active{background:#d7ece8;color:#065954}hr{border:0;border-top:1px solid #dae6eb}aside b{font-size:13px;color:#617789;padding:11px}
section,details{background:white;border:1px solid #dbe5e9;margin-bottom:16px;border-radius:14px;padding:26px 32px;scroll-margin-top:14px}
.hero{background:#113448;color:#edf7fa;border:none}.hero h1{margin:0;font-size:32px;letter-spacing:2px}.hero em{font-size:13px;color:#8de2ce;font-style:normal;letter-spacing:1px}.hero blockquote{margin:0;padding:0 0 0 14px;border-left:3px solid #78dcc2}.hero p:first-of-type strong{font-size:19px}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:16px 0}.metrics div{padding:12px;background:#204459;border-radius:9px;font-size:13px;color:#bed2de}.metrics b{display:block;font-size:23px;color:white}.metrics div:first-child b{color:#ffb39e}.metrics div:nth-child(2) b{color:#7de0c5}
h2,h3{line-height:1.5}h2{font-size:22px;margin:0 0 16px}small{font-size:13px;color:#007467;background:#e1f5ef;padding:6px 9px;margin-right:12px;border-radius:6px;vertical-align:middle}h3{font-size:18px;margin:22px 0 12px;color:#086d6b}p,li{margin:12px 0}ul{padding-left:21px}section>:last-child{margin-bottom:0}
.wrap{overflow:auto;margin:12px 0;border:1px solid #dce6ea;border-radius:9px}table{width:100%;border-collapse:separate;border-spacing:0;font-size:14px;line-height:1.6}th,td{padding:10px 12px;white-space:nowrap;background:white;text-align:right}th{background:#eaf2f5;color:#385465}td{border-top:1px solid #e5edf0}td:first-child,th:first-child{text-align:left;position:sticky;left:0;box-shadow:1px 0 #e3ecee}td:last-child{white-space:normal;text-align:left;min-width:102px}tr:hover td{background:#edf9f7}#sec7 td,#sec4 td:last-child{text-align:left;white-space:normal;min-width:156px}#sec7 td:first-child{min-width:108px}figure{color:#446072;font-size:14px}svg{display:block;max-width:740px;margin:auto}
.news{border-bottom:1px solid #dbe5e9;padding:8px 0 14px}.news p:first-child strong{display:block;font-size:18px}.news a{font-size:14px}.news a:after{content:" ↗"}.news p:last-child{background:#eff7f6;color:#205254;padding:12px 15px;border-radius:8px}.news:last-child{border:none}summary{cursor:pointer;font-weight:650}details{padding:16px 24px}input{padding:11px 14px;border-radius:8px;border:1px solid #afc6cf;font:inherit;width:100%;margin:10px 0}label{font-size:19px;font-weight:700}output{display:block;font-size:14px}output a{display:block;padding:9px 0;border-bottom:1px solid #dee9ed}nav{display:none}mark{background:#ffe4a7}
@media(max-width:860px){main{display:block;padding:10px 9px 90px}aside{display:none}header{font-size:14px}header span{font-size:12px}section,details{padding:18px 15px;margin-bottom:10px;border-radius:12px}.hero h1{font-size:26px}.metrics{grid-template-columns:1fr 1fr}.metrics b{font-size:20px}.metrics div{padding:9px 12px}h2{font-size:19px}h3,.news p:first-child strong{font-size:17px}td,th{padding:9px 10px}td:first-child,th:first-child{min-width:86px;max-width:123px;white-space:normal}nav{position:fixed;bottom:0;left:0;right:0;display:flex;justify-content:space-around;background:#fff;border-top:1px solid #d8e4e8;padding-bottom:env(safe-area-inset-bottom);z-index:5}nav a{color:#0b5d59;text-decoration:none;font-size:14px;padding:14px 6px;font-weight:600}#sec7 table,#sec7 tbody,#sec7 tr,#sec7 td{display:block}#sec7 thead{display:none}#sec7 td{border:none;padding:6px 12px;box-shadow:none;max-width:none}#sec7 td:first-child{background:#eaf2f5;font-weight:700}#sec7 td:last-child{padding-bottom:12px}#sec7 td:nth-child(2){color:#007367}}
@media print{nav,aside,#lookup{display:none}main{display:block;padding:0}section,details{padding:0;border:0}.hero,.hero em,.metrics div,.metrics div b{color:#111!important;background:white}tr,.news{break-inside:avoid}td,th{font-size:10px;white-space:normal;padding:4px;min-width:0!important}details::details-content{content-visibility:visible}}

#sec5 a{overflow-wrap:anywhere} td:last-child{text-align:right} #sec4 td:last-child,#sec7 td:last-child,details td:last-child{text-align:left}
"""
JS = """
function showSection(){
 let t=document.getElementById(location.hash.slice(1));if(!t)return;
 let d=t.closest('details');if(d)d.open=true;
 requestAnimationFrame(()=>t.scrollIntoView())
}
window.addEventListener('hashchange',showSection);showSection()
document.addEventListener('click',e=>{if(e.target.hash===location.hash&&location.hash)setTimeout(showSection)})
const q=document.querySelector('#query'),out=document.querySelector('output')
const rows=[...document.querySelectorAll('details tr,details li,details h3')].filter(el=>!el.querySelector('th'))
rows.forEach((r,i)=>{r.id='row'+i;r.style.scrollMarginTop='50px'})
q.addEventListener('input',()=>{
 out.replaceChildren()
 const term=q.value.trim().toLowerCase();if(!term)return
 const hits=rows.filter(r=>r.textContent.toLowerCase().includes(term))
 out.textContent='匹配 '+hits.length+' 条'+(hits.length>40?'，显示前 40 条':'')
 hits.slice(0,40).forEach(r=>{let link=document.createElement('a');link.href='#'+r.id;link.textContent=r.closest('details').querySelector('summary').textContent+' · '+(r.cells?[...r.cells].map(c=>c.textContent).join(' / '):r.textContent).slice(0,78);out.append(link)})
})
let anchors=[...document.querySelectorAll('aside a')];window.addEventListener('scroll',()=>{let a=anchors.filter(x=>document.querySelector(x.hash).getBoundingClientRect().top<100).pop();anchors.forEach(x=>x.classList.toggle('active',x===a))},{passive:true})
"""
