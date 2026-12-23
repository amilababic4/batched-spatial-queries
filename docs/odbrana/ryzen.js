(()=>{
const panel=$('zen'), buttons=[...document.querySelectorAll('.cpu-switch button')];
const heading=document.querySelector('h1'),original=heading.textContent;
let run=0,mode=0,pin=1,metric=1;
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
function drawRyzenCharts() {



    const kd = RYZEN.runs[run][pin];

    const bf = RYZEN.brute[pin];

    const fmt = n => n.toLocaleString('bs-BA',{maximumFractionDigits:2});

    const best = rows => rows.reduce((a,b) => a[1] < b[1] ? a : b);

    $('zbestTimes').textContent = ['KD-stablo','Brute force'].map((name,i) => {

        const [n,ms] = best([kd,bf][i]);

        return name + ' · najmanji medijan ' + fmt(ms) + ' ms (' + n + ' niti)';

    }).join('  |  ');

    $('zcharts').replaceChildren();

    for (const [col,title,help] of [[4,'Ubrzanje (×)','Svaki algoritam ima svoju osnovicu na jednoj niti.'],[5,'Efikasnost (%)','Ubrzanje podijeljeno brojem niti, u procentima.'],[1,'Medijan vremena (ms)','Kraća traka znači bržu obradu iste grupe.'],[6,'Propusnost (upita/s)','Duža traka znači više obrađenih upita u sekundi.']]) {

        const max = Math.max(col === 5 ? 100 : 0,...kd.concat(bf).map(r => r[col]));

        const card = document.createElement('article');

        card.innerHTML = '<h3>'+title+'</h3><p>'+help+'</p>';

        kd.forEach((row,i) => {

            const values = [row[col],bf[i][col]];

            const bars = values.map(x => '<i style="width:'+100*x/max+'%"></i>').join('');

            card.innerHTML += '<div class="plotrow"><b>'+row[0]+'</b><div class="track">'+bars+'</div><span>'+values.map(fmt).join('<br>')+'</span></div>';

        });

        $('zcharts').append(card);

    }

}
function nativeRyzen(id,pages){
 const graph=id==='grafikoni',brute=id==='brute';
 const articles=[...$(graph?'grafikoni':'niti').children];
 panel.replaceChildren(...articles.slice(0,graph?1:2).map(x=>x.cloneNode(true)));
 panel.querySelectorAll('[id]').forEach(x=>x.id='z'+x.id);
 const series='<option>MSVC · A</option><option>MSVC · B</option><option>MSVC · C</option>';
 if(graph){
  panel.querySelector('h2').textContent='Grafikoni · AMD Ryzen 5 2500U';
  $('zgraphPin').id='zpin';
  $('zpin').parentNode.insertAdjacentHTML('beforebegin','<label>Serija KD <select id="zseries"></select></label>');
  panel.insertAdjacentHTML('beforeend','<div class="plots" id="zcharts"></div>'+pages.workers);
 }else{
  $('zcaption').textContent='Skaliranje po broju niti · '+(brute?'Brute force':'KD-stablo')+' · Ryzen';
  $('zalgorithm').textContent=brute?'Brute force · AVX2':'PSI · list 64';
  $('zschedule').textContent=brute?'omp-static':'omp-dynamic';
  for(const key of ['chunk','seriesLabel','kdMethod'])$('z'+key).hidden=brute;
  $('zbfMethod').hidden=!brute;
  $('zbfMethod').textContent='Za 14 000 upita pretražujemo 200 000 tačaka po upitu. Priprema koordinata i provjera ID-jeva su izvan mjerenja.';
  panel.querySelector('#zbfDetails')?.remove();
  const rows=(brute?RYZEN.brute:RYZEN.runs[run])[pin];
  const win=rows.reduce((a,b)=>a[1]<b[1]?a:b);
  $('zresults').innerHTML=rows.map(([n,ms,q1,q3,s,e,q])=>'<tr class="'+(ms===win[1]?'best':'')+'">'+[n,decimal(ms),decimal(q1),decimal(q3),formats[0](s),formats[1](e),count(Math.round(q))].map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('');
  $('zfinding').textContent='Najkraći medijan je '+decimal(win[1])+' ms na '+win[0]+' niti. Ubrzanje je '+formats[0](win[4])+', a efikasnost '+formats[1](win[5])+'.';
  const update=()=>{
   const k=$('zmetric').selectedIndex,c=[4,5,1,6][k];
   const top=Math.max(k===1?100:0,...rows.map(r=>r[c]));
   $('zbars').innerHTML=rows.map(r=>'<div class="meter"><span>'+r[0]+(r[0]===1?' nit':' niti')+'</span><div class="track"><div style="width:'+100*r[c]/top+'%"></div></div><b>'+formats[k](k===3?Math.round(r[c]):r[c])+'</b></div>').join('');
  };
  $('zmetric').onchange=update;update();
  panel.insertAdjacentHTML('beforeend',brute?pages.rad:pages.control);
 }
 $('zseries').innerHTML=series;$('zseries').selectedIndex=run;
 $('zseries').onchange=e=>{run=e.target.selectedIndex;show()};
 $('zpin').selectedIndex=pin;$('zpin').onchange=e=>{pin=e.target.selectedIndex;show()};
 if(graph)drawRyzenCharts();
}
function show(){
 const hash=location.hash.slice(1),id=({psi:'baketi',uzivo:'rad',cpu:'rad',verzije:'upit'})[hash]||hash;
 buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(mode===j)));
 document.querySelector('nav a[href="#vtune"]').textContent=mode?"Verzije V0–V6":"VTune · uska grla";
 heading.textContent=mode?buttons[mode].textContent:original;
 document.title='P07 · '+heading.textContent;
 if(mode)document.body.dataset.cpu=mode;else delete document.body.dataset.cpu;
 panel.hidden=!mode||id==='upit';
 if(panel.hidden)return;
 const pages=RYZEN.pages[mode-1];
 const native=mode===1&&['niti','brute','grafikoni'].includes(id);
 panel.classList.toggle('zen',!native);
 if(native)return nativeRyzen(id,pages);
 if(['niti','brute','grafikoni'].includes(id)){
  panel.innerHTML='<div class="filters"><label>Vezivanje niti <select id="zpin"><option>Bez vezivanja</option><option>S vezivanjem</option></select></label><label>Mjera <select id="zmetric">'+metrics.slice(1).map(x=>'<option>'+x+'</option>').join('')+'</select></label></div>';
  if(id!=='brute'){
   panel.querySelector('.filters').insertAdjacentHTML('afterbegin','<label>Serija KD · Ryzen <select id="zrun"><option>MSVC · A</option><option>MSVC · B</option><option>MSVC · C</option></select></label>');
   $('zrun').selectedIndex=run;$('zrun').onchange=e=>{run=e.target.selectedIndex;show()};
  }
  $('zpin').selectedIndex=pin;$('zmetric').selectedIndex=metric-1;
  $('zpin').onchange=e=>{pin=e.target.selectedIndex;show()};
  $('zmetric').onchange=e=>{metric=e.target.selectedIndex+1;show()};
  for(const alg of id==='grafikoni'?['niti','brute']:[id]){
   const intel=(alg==='niti'?measurements:bruteRows).slice(pin*6,pin*6+6).map(r=>[...r,r[1]/14]);
   panel.insertAdjacentHTML('beforeend',pages[alg+pin+(alg==='niti'&&run?'_'+run:'')].replace('<!--plot-->',plot((alg==='niti'?RYZEN.runs[run]:RYZEN.brute)[pin],intel,metric)));
  }
  if(id==='grafikoni')panel.insertAdjacentHTML('beforeend',pages.workers);
  if(id==='niti')panel.insertAdjacentHTML('beforeend',pages.control);
 }else panel.innerHTML=pages[id]||pages.izvjestaj;
}
buttons.forEach((b,j)=>b.onclick=()=>{mode=j;show()});
window.addEventListener('hashchange',show);show();
})();
