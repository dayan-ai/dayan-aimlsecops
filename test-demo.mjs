import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const html = fs.readFileSync('dist/demo.html','utf8');
const data = JSON.parse(fs.readFileSync('demo-data.json','utf8'));
const element = () => ({children:[],dataset:{},append(x){this.children.push(x)},setAttribute(k,v){this[k]=v}});
const dom = Object.fromEntries(Array.from(html.matchAll(/ id="([^"]+)"/g),m=>[m[1],element()]));
dom.pattern.value='random';
dom.rates.children=[0,5,10,20].map(t=>({...element(),textContent:t+'%'}));
dom.timing.children=[0,1].map(t=>({...element(),dataset:{case:t}}));
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{document:{getElementById:id=>dom[id],createElement:element}});
for(const i of [0,1]){
 dom.timing.children[i].onclick();
 for(let m=0;m<64;m++){
  dom.reset.onclick();
  dom.records.children.forEach((el,j)=>{if(!(m&(1<<j))) el.onclick()});
  assert.deepEqual([dom.early.textContent,dom.late.textContent],data.variants[i].outcomes[m]);
 }
}
for(const pattern of ['random','burst','authority']){
 dom.pattern.value=pattern;dom.pattern.onchange();
 for(const el of dom.rates.children){
  el.onclick();
  const n=parseInt(el.textContent),r=data.totals[n?pattern+n:'none'];
  assert.equal(dom.pct.textContent,(100*r.supported/21600).toFixed(2)+'%');
  assert.equal(r.supported+r.unknown+r.unseen,21600);
 }
}
assert.equal(decodeURIComponent(dom.csv.href).trim().split('\n').length,11);
console.log('Passed 128 verdict pairs, 12 chart selections and CSV row count');
