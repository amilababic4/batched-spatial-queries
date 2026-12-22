(()=>{
const panel=$('zen'), buttons=[...document.querySelectorAll('.cpu-switch button')];
const heading=document.querySelector('h1'),original=heading.textContent;
let mode=0,pin=1,metric=1;
const fmt=(x,d=2)=>x.toLocaleString('bs-BA',{minimumFractionDigits:d,maximumFractionDigits:d});
const metrics=['Niti','Medijan (ms)','Q1 (ms)','Q3 (ms)','Ubrzanje (×)','Efikasnost (%)','Upita/s','µs/upit'];
function plot(a,i,k){
 const series=mode===2?[i,a]:[a],colors=mode===2?['#1966ab','#be4b23']:['#be4b23'];
 const max=Math.max(...series.flat().map(r=>r[k]))*1.08;
 let s='<svg viewBox="0 0 650 245" role="img" aria-label="'+metrics[k]+' prema broju niti">';
 for(let j=0;j<=4;j++){
  const y=202-j*43;
  s+='<path stroke="#d5e3e9" d="M90 '+y+'H630"/><text x="83" y="'+(y+5)+'" text-anchor="end">'+fmt(j*max/4,max>100?0:2)+'</text>';
 }
 const x=n=>90+35*n;
 for(const [n] of a)s+='<text x="'+x(n)+'" y="223" text-anchor="middle">'+n+'</text>';
 s+='<text x="350" y="242">Niti</text><text x="90" y="18">'+metrics[k]+'</text>';
 series.forEach((rows,j)=>{
  const points=rows.map(r=>[x(r[0]),202-172*r[k]/max]);
  s+='<polyline fill="none" stroke="'+colors[j]+'" stroke-width="3" points="'+points.join(' ')+'"/>';
  points.forEach(([u,v],l)=>s+='<circle cx="'+u+'" cy="'+v+'" r="5" fill="'+colors[j]+'"><title>'+rows[l][0]+' niti · '+fmt(rows[l][k])+' · '+metrics[k]+'</title></circle>');
 });
 return s+'</svg>';
}
function show(){
 const hash=location.hash.slice(1),id=({psi:'baketi',uzivo:'rad',cpu:'rad',verzije:'upit'})[hash]||hash;
 buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(mode===j)));
 document.querySelector('nav a[href="#vtune"]').textContent=mode?"Verzije i funkcije":"VTune · uska grla";
 heading.textContent=mode?buttons[mode].textContent:original;
 document.title='P07 · '+heading.textContent;
 if(mode)document.body.dataset.cpu=mode;else delete document.body.dataset.cpu;
 panel.hidden=!mode||id==='upit';
 if(panel.hidden)return;
 const pages=RYZEN.pages[mode-1];
 if(['niti','brute','grafikoni'].includes(id)){
  panel.innerHTML='<div class="filters"><label>Vezivanje niti <select id="zpin"><option>Bez vezivanja</option><option>S vezivanjem</option></select></label><label>Mjera <select id="zmetric">'+metrics.slice(1).map(x=>'<option>'+x+'</option>').join('')+'</select></label></div>';
  $('zpin').selectedIndex=pin;$('zmetric').selectedIndex=metric-1;
  $('zpin').onchange=e=>{pin=e.target.selectedIndex;show()};
  $('zmetric').onchange=e=>{metric=e.target.selectedIndex+1;show()};
  for(const alg of id==='grafikoni'?['niti','brute']:[id]){
   const intel=(alg==='niti'?measurements:bruteRows).slice(pin*6,pin*6+6).map(r=>[...r,r[1]/14]);
   panel.insertAdjacentHTML('beforeend',pages[alg+pin].replace('<!--plot-->',plot(RYZEN[alg][pin],intel,metric)));
  }
 }else panel.innerHTML=pages[id]||pages.izvjestaj;
}
buttons.forEach((b,j)=>b.onclick=()=>{mode=j;show()});
window.addEventListener('hashchange',show);show();
})();
