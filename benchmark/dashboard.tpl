<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AIMLSecOps · Audit laboratory</title>
<style>
*{box-sizing:border-box}body{--ink:#122f39;--teal:#037b72;background:#f4f5f0;color:var(--ink);margin:0;font:15px/1.5 system-ui,sans-serif;font-variant-numeric:tabular-nums}
header{background:#11363c;color:white}main,header>div{max-width:1230px;margin:auto;padding:26px 4vw}h1{font:normal clamp(28px,4vw,44px)/1.1 Georgia;margin:16px 0}h2{font-size:19px;letter-spacing:-.45px;margin:0 0 10px}small,label,b.tag{font:600 11px/1.4 system-ui;letter-spacing:1.25px;text-transform:uppercase}small{color:#88e4c9}header p{color:#d7eae6;margin:0}
.filters,.metrics,.charts,nav{display:flex;gap:12px;flex-wrap:wrap}.filters{align-items:end;margin-bottom:20px}label{flex:auto;color:#40595c}
select,button{display:block;font:500 14px system-ui;padding:11px 10px;border:1px solid #bdcfca;border-radius:6px;color:var(--ink);background:white;margin-top:6px;width:100%}button{background:var(--ink);color:white;cursor:pointer;width:auto;padding:11px 17px}
.card,section{background:white;border:1px solid #dde3dc;border-radius:12px;padding:20px;min-width:0}.card{flex:1 0 150px}.card strong{display:block;font-size:30px;letter-spacing:-1.4px}.tag{color:var(--teal)}p,.hint{color:#52696c;font-size:14px}.charts>section{flex:1 1 340px}section{margin-top:16px}
.row{display:grid;grid-template-columns:116px 1fr 58px;gap:9px;align-items:center;font-size:13px;margin:14px 0}.row strong{text-align:right}.track{background:#eef1ef;height:16px;border-radius:4px;overflow:hidden;display:flex}.track i{display:block;background:#6a9994}.row.sel{color:#006860;font-weight:700}.sel .track i{background:#007568}.privacy .track i{background:#be7940}.privacy .sel .track i{background:#a64b22}
.scroll{overflow:auto}table{border-collapse:collapse;width:100%;white-space:nowrap;font-size:13px}td,th{padding:10px 9px;text-align:right;border-bottom:1px solid #dce6e0}td:first-child,th:first-child{text-align:left}th{color:#506060}tr.chosen{background:#e7f4ed}
aside{border-left:4px solid #b9773a;background:#fff3dd;margin:18px 0 0;padding:14px 18px}#stack{height:23px;display:flex;border-radius:6px;overflow:hidden}.legend{display:flex;flex-wrap:wrap;gap:16px;margin:14px 0;font-size:13px}.legend b{display:inline-block;height:10px;width:10px;border-radius:2px;margin-right:5px}
details{margin-top:20px}summary{cursor:pointer;font-weight:bold}footer{margin:26px 0;font-size:13px;color:#496062}a{color:#096458}
@media(max-width:600px){main{padding:16px 3vw}.card,section{padding:13px}.card{flex-basis:130px}.filters label{width:45%}.row{grid-template-columns:105px 1fr 49px}}
@media print{button{display:none}section,.metrics{break-inside:avoid}*{print-color-adjust:exact}body{font-size:11pt}.scroll{overflow:visible}table{font-size:10px}td,th{padding:4px}}
</style>
<header><div><small>AIMLSecOps &nbsp; / &nbsp; Phase 03 &nbsp; · &nbsp; Muhammad Dayan</small><h1>Who still had permission at commit?</h1><p id="intro"></p></div></header>
<main>
<noscript>Open this file in a browser with JavaScript enabled. The same data is in summary.csv in the project archive.</noscript>
<div class="filters"><label>Dataset<select id="split"></select></label><label>Evidence loss<select id="loss"></select></label><label>Byte cap<select id="budget"></select></label><label>Packing<select id="packing"></select></label><label>Focus method<select id="arm"></select></label><button id="download">Save view CSV</button><button onclick="print()">Print</button></div>
<div id="cards" class="metrics"></div>
<section><h2 id="outcomes"></h2><div id="stack"></div><div id="legend" class="legend"></div><div class="hint" id="note"></div></section>
<div class="charts"><section><h2>Supported decisions</h2><div class="hint">Higher is better · all committed writes</div><div id="coverage"></div></section><section class="privacy"><h2>Identity linkage</h2><div class="hint">Visible pairs · AUC of 0.50 means chance ranking</div><div id="link"></div></section></div>
<aside id="caution"></aside>
<section><h2>Effect of the export budget</h2><p>Supported coverage for the selected method, loss and packing order.</p><div id="curve"></div></section>
<section><h2>Audit and linkage checks</h2><div class="scroll"><table id="grid"></table></div><p>FV is the share of invalid writes called valid. FA is the share of valid writes called invalid. Blind AUC excludes alias comparisons. A dash means no eligible observations. Costs include the export header.</p></section>
<section><h2>Predefined contrasts · fixed settings</h2><p id="explain"></p><div class="scroll"><table id="contrasts"></table></div>
<p>H1 compares admission and commit on withdrawn grants. H2 compares stable and scoped aliases and requires both margins. H3 subtracts authority-burst coverage from uniform-loss coverage. H4 subtracts full-budget coverage from half-budget coverage. All use 10% record loss and priority packing.</p></section>
<details><summary>Interpretation and limitations</summary><p>B0 matches recent admissions by time. B1 checks the linked admission. B2 checks the grant at commit with persistent aliases. M1 resets aliases for every case. M2 relies on trusted comparison facts. B0–B2 share the same exports and linkage results. An absent commit receipt is unseen. An observed write with incomplete evidence can be unknown.</p><p>All data is synthetic. Each condition reuses the same effects. Percentages are means across cohorts, never pooled across repeated conditions. The budget is relative to the complete stable export before loss. A row may fit below the cap. Bundle packing is tested only at 10% uniform loss. Identity AUC uses different-input pairs. A constant classifier can score 0.50 even when other approaches could link cases. The results do not establish anonymity, real-world reliability or journal novelty.</p></details>
<footer>Local report · no external scripts or network calls · view the underlying per-cohort values in metrics.csv</footer>
</main>
<script>
const data=DATA_HERE,stats=STATS_HERE;
const $=id=>document.getElementById(id), arms={B0:'Time match',B1:'Admission',B2:'Stable aliases',M1:'Case aliases',M2:'Facts'}, names={none:'No loss',toolOff:'Tool outage',gatewayOff:'Gateway outage',authorityOff:'Authority outage'};
const pct=x=>x==null?'—':(100*x).toFixed(1)+'%', num=x=>x==null?'—':x.toFixed(3);
function choices(id,items,value){$(id).innerHTML=items.map(([v,t])=>'<option value="'+v+'">'+t+'</option>').join('');$(id).value=value}
const unique=k=>Array.from(new Set(data.map(d=>d[k])));
choices('split',unique('split').map(v=>[v,v]),data[0].split);
choices('loss',unique('loss').map(v=>[v,names[v]||v.replace(/(\d+)/,' $1%')]),'random10');
choices('arm',Object.entries(arms),'M1');choices('budget',[25,50,75,100].map(v=>[v,v+'%']),'100');
choices('packing',[['priority','Priority'],['bundle','Bundles']],'priority');
const table=(head,rows)=>'<thead><tr>'+head.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr class="'+(r[0]===arms[$('arm').value]?'chosen':'')+'">'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody>';
const bar=(name,value,selected,format=pct)=>'<div class="row '+(selected?'sel':'')+'"><span>'+name+'</span><div class="track"><i style="width:'+100*(value||0)+'%"></i></div><strong>'+format(value)+'</strong></div>';
let current;
function draw(){
 const split=$('split').value,loss=$('loss').value,arm=$('arm').value,b=+$('budget').value;
 $('packing').disabled=loss!=='random10';if($('packing').disabled)$('packing').value='priority';
 const set=data.filter(x=>x.split===split&&x.loss===loss&&x.packing===$('packing').value);
 current=set.filter(d=>d.budget===b);const x=current.find(d=>d.arm===arm);
 $('intro').textContent=split.toUpperCase()+'  /  '+x.cohorts+' independent cohorts · '+x.cases*x.cohorts+' synthetic cases · '+x.n*x.cohorts+' committed writes';
 $('cards').innerHTML=[['Supported',pct(x.sc)],['False validation',pct(x.fv)],['Linkage AUC',num(x.auc)],['Bytes per write',Math.round(x.bytes_effect)]].map(([k,v])=>'<div class="card"><b class="tag">'+k+'</b><strong>'+v+'</strong></div>').join('');
 $('outcomes').textContent=arms[arm]+' · all writes';
 const items=[['Supported',x.sc,'#02786b'],['Wrong',(x.false_validations+x.false_accusations)/x.n,'#b84538'],['Unsupported match',x.unsupported,'#c99b2f'],['Unknown',x.unknown,'#8aa6c4'],['Unseen',x.unseen,'#cdd5d6']];
 $('stack').innerHTML=items.map(([l,v,c])=>'<div style="background:'+c+';width:'+v*100+'%"></div>').join('');
 $('legend').innerHTML=items.map(([l,v,c])=>'<span><b style="background:'+c+'"></b>'+l+' '+pct(v)+'</span>').join('');
 $('note').textContent=Math.round(x.supported*x.cohorts)+' supported decisions. Mean export '+Math.round(x.used)+' of '+Math.round(x.cap)+' allowed bytes per cohort. Visible pair share '+pct(x.pair_fraction)+'.';
 $('coverage').innerHTML=current.map(d=>bar(arms[d.arm],d.sc,d===x)).join('');
 $('link').innerHTML=current.map(d=>bar(arms[d.arm],d.auc,d===x,num)).join('');
 $('curve').innerHTML=set.filter(d=>d.arm===arm).sort((a,b)=>a.budget-b.budget).map(d=>bar(d.budget+'% cap',d.sc,d===x)).join('');
 $('caution').textContent=(split==='test'?'Check paired intervals and all conditions before drawing conclusions. ':'Descriptive run only. ')+(x.sc<.1?'Very few supported decisions. Low error rates can reflect missing evidence. ':'Stable identifiers make direct matching easy by design. Compare blind AUC before interpreting the privacy difference.')+(arm==='M2'?' This arm trusts exporter comparisons.':'');
 $('grid').innerHTML=table(['Method','FV','FA','Unknown','Unseen','Blind AUC','AUC cohorts','Bytes/write'],current.map(d=>[arms[d.arm],pct(d.fv),pct(d.fa),pct(d.unknown),pct(d.unseen),num(d.blind),d.auc_cohorts,Math.round(d.bytes_effect)]));
 $('explain').textContent='These values follow the dataset selector only. '+(split==='test'?'Paired cohort bootstrap, 10,000 draws.':'No confirmatory hypothesis decisions in this split.');
 $('contrasts').innerHTML=table(['Contrast','Cohorts','Difference','Margin','Lower bound','Status'],stats[split].map(d=>[d.label,d.n,num(d.delta),num(d.margin),num(d.lower),d.status]));
}
for(const key of ['split','loss','budget','packing','arm'])$(key).onchange=draw;
$('download').onclick=()=>{const a=document.createElement('a'),keys=Object.keys(current[0]);a.href=URL.createObjectURL(new Blob([[keys.join(','),...current.map(d=>keys.map(k=>d[k]).join(','))].join('\r\n')],{type:'text/csv'}));a.download='audit-view.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)};
draw();
</script></html>
