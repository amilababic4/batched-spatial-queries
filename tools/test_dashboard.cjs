const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const directory = path.resolve(__dirname, '../docs/odbrana');
const html = fs.readFileSync(path.join(directory, 'index.html'), 'utf8');
const sections = [...html.matchAll(/<section[^>]*id="([^"]+)"/g)].map(match => match[1]);
assert.equal(sections[0], 'izvjestaj');
assert.match(html, /Intel Core i5-1145G7/);
for (const id of ['niti','baketi','stablo','poredjenje','rad','upit']) {
    assert.ok(sections.includes(id));
}
for (const file of ['P07-zavrsni-izvjestaj.pdf','P07-zavrsni-izvjestaj.html']) {
    assert.ok(html.includes('href="'+file+'"'));
    assert.ok(fs.statSync(path.join(directory, file)).size > 0);
}
assert.deepEqual(fs.readFileSync(path.join(directory,'P07.pdf')),
                 fs.readFileSync(path.join(directory,'P07-zavrsni-izvjestaj.pdf')));
console.log('OK');
const vm=require('node:vm');
const data=vm.runInNewContext(fs.readFileSync(path.join(directory,'ryzen-data.js'),'utf8')+';RYZEN');
assert.equal((html.match(/<button aria-pressed=/g)||[]).length,3);
for(const name of ['P07-Intel.pdf','P07-Intel.html','ryzen.js','ryzen.css'])assert(fs.existsSync(path.join(directory,name)));
for(const pages of data.pages){
 for(const id of ['izvjestaj','poredjenje','baketi','stablo','rad','vtune','mikro','niti0','niti1','brute0','brute1']){
  assert.match(pages[id],/<article>/);
  assert.doesNotMatch(pages[id],/NaN|undefined|Infinity/);
 }
}
for(const [key,file] of [['niti','pin16/affinity16'],...['pin16/','B/','C/'].map((path,i)=>[i,path+'affinity16']),['brute','scale/brute_scaling']]){
 const rows=fs.readFileSync(path.resolve(__dirname,'../ryzen/msvc/'+file+'.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(s=>s.split(',').map(Number));
 assert.equal(rows.length,264);
 (typeof key==="number"?data.runs[key]:data[key]).forEach((set,pin)=>{
  assert.equal(set.length,6);
  for(const [n,m,l,h,s,e,q,u] of set){
   const t=rows.filter(r=>r[0]>=0&&r[1]===pin&&r[2]===n).map(r=>r[3]).sort((x,y)=>x-y);
   assert.equal(t.length,21);
   assert.deepEqual([l,m,h],[t[5],t[10],t[15]]);
   assert(Math.abs(s-set[0][1]/m)<1e-8&&Math.abs(e-100*s/n)<1e-8);
   assert(Math.abs(q*m-14e6)<1e-6&&Math.abs(u*14-m)<1e-8);
  }
 });
}
console.log('OK · tri prikaza, kvartili, ubrzanje, efikasnost, propusnost');
