(() => {
  const {paths,sources,method} = P07_GUIDE;
  const names = ['Sekvencijalna obrada','OpenMP · statički raspored','OpenMP · dinamički raspored',
    'Grupni upis ID-jeva','SIMD','Lokalni podaci','Uniformna mreža','KD bez baketa','KD s baketima','Brute Force'];
  const flags = ['--mode seq --threads 1','--mode omp-static --threads 4','--mode omp-dynamic --threads 4 --chunk 16'];
  const marks = ['if (mode == Mode::seq) {','schedule(static)','schedule(dynamic, chunk)','out.insert(',
    '_mm256','p07_obidji_cvorove','class Grid','parallelRun{"direct"', 'parallelRun{"buckets"','_mm256_set1_pd'];
  const bar = document.createElement('div');
  bar.className = 'guide-bar';
  bar.innerHTML = '<button type="button" id="how">Kako je računato?</button><span>Kod verzija</span>';
  document.querySelector('header nav').before(bar);
  const modal = document.createElement('dialog');
  modal.id = 'guide';
  modal.setAttribute('aria-labelledby','guide-title');
  modal.innerHTML = '<div class="guide-top"><h2 id="guide-title"></h2><button type="button" autofocus>Zatvori ×</button></div><div class="guide-content"></div>';
  document.body.append(modal);
  const content = modal.lastElementChild;
  modal.querySelector('button').onclick = () => modal.close();
  function open(title) {
    content.replaceChildren();
    modal.querySelector('h2').textContent = title;
    modal.showModal();
    content.scrollTop = 0;
  }
  bar.querySelector('#how').onclick = () => {
    open('Kako je računato?');
    for(const part of method.trim().split(/\n\n+/).slice(1)) {
      const el = document.createElement(part.startsWith('## ')?'h3':'p');
      el.textContent = part.replace(/^## /,'');
      content.append(el);
    }
  };
  function code(i) {
    open('V'+i+' · '+names[i]);
    const path = paths[i], src = sources[path];
    const note = document.createElement('p');
    note.textContent = i<3 ? 'V0–V2 dijele psi_parallel.h. Postavke za V'+i+' su --variant buffer '+flags[i] : path.split('/').pop()+' · C++';
    const link = document.createElement('a');
    link.href = 'https://github.com/amilababic4/batched-spatial-queries/blob/main/'+path;
    link.textContent = 'Otvori fajl na GitHubu ↗';
    link.target = '_blank';
    link.rel = 'noopener';
    const pre = document.createElement('pre');
    pre.tabIndex = 0;
    const lines = src.split('\n'), first = lines.findIndex(line=>line.includes(marks[i]));
    lines.forEach((text,j)=>{
      const row = document.createElement('span');
      row.textContent = text+'\n';
      if(j===first)row.className='focus-line';
      pre.append(row);
    });
    content.append(note,link,pre);
    pre.scrollTop = Math.max(0,first-3)*21;
  }
  function button(i){
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'version-code';
    b.title = 'Prikaži kod V'+i+' · '+names[i];
    b.textContent = 'V'+i;
    b.dataset.version = i;
    return b;
  }
  document.addEventListener('click',event=>{
    const b=event.target.closest('button.version-code');
    if(b)code(Number(b.dataset.version));
  });
  names.forEach((_,i)=>bar.append(button(i)));
  const main = document.querySelector('main');
  function decorate(root) {
    if(root.nodeType===1) {
      for(const p of root.querySelectorAll('p')){
        const a=p.querySelector('a');
        if(a && (a.hash && a.getAttribute('href').startsWith('#') || a.href.endsWith('/V7.cpp')))p.remove();
      }
    }
    const walk = document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
    const nodes = root.nodeType===3?[root]:[];
    while(walk.nextNode())nodes.push(walk.currentNode);
    for(const t of nodes){
      if(!t.parentElement || t.parentElement.closest('button,select,svg,a,script,style,label,pre,code,canvas'))continue;
      const re=/\bV([0-9])\b/g;
      if(!re.test(t.data))continue;
      re.lastIndex=0;
      const frag=document.createDocumentFragment();
      let last=0;
      for(const match of t.data.matchAll(re)){
        frag.append(t.data.slice(last,match.index),button(Number(match[1])));
        last=match.index+2;
      }
      frag.append(t.data.slice(last));
      t.replaceWith(frag);
    }
  }
  decorate(main);
  new MutationObserver(changes=>{
    for(const change of changes)for(const node of change.addedNodes)
      if(node.isConnected && /\bV\d\b|Skaliranje i grafikoni|Trošak pripreme/.test(node.textContent))decorate(node);
  }).observe(main,{childList:true,subtree:true});
})();
