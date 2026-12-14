const {chromium}=require('playwright');
const {pathToFileURL,fileURLToPath}=require('url');
const path=require('path'), fs=require('fs');
const file=path.join(__dirname,'..','docs','odbrana','index.html');
(async()=>{
 let server, base=pathToFileURL(file).href;
 if(process.env.P07_WEB_DIR){
  const root=path.resolve(process.env.P07_WEB_DIR);
  server=require('http').createServer((req,res)=>{
   const item=path.resolve(root,'.'+decodeURIComponent(new URL(req.url,'http://localhost').pathname));
   if(!item.startsWith(root+path.sep)){res.writeHead(403).end();return}
   try{const types={'.html':'text/html; charset=utf-8','.png':'image/png','.pdf':'application/pdf','.csv':'text/csv; charset=utf-8','.md':'text/plain; charset=utf-8'};res.setHeader('Content-Type',types[path.extname(item)]||'text/plain');res.end(fs.readFileSync(item));}catch{res.writeHead(404).end()}
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));base=`http://127.0.0.1:${server.address().port}/index.html`;
 }
 const browser=await chromium.launch({executablePath:process.env.P07_CHROME || undefined,headless:true});
 for(const width of [1200,390]){
  const page=await browser.newPage({viewport:{width,height:900}}), errors=[];
  page.on('pageerror',e=>errors.push(e.stack||e.message));
  await page.goto(base);
  const buttons=['Projekat i upit','Performanse','Opterećenje','VTune','Izvještaji'];
  if(await page.locator('nav button').count()!==5)throw Error('Broj kartica');
  for(const label of buttons){await page.getByRole('button',{name:label,exact:true}).click(); if(await page.locator('nav button.active').innerText()!==label)throw Error('Navigacija '+label);}
  await page.goto(base+'#upit');
  if(!(await page.getByRole('heading',{name:'Koje tačke pripadaju upitu?'}).isVisible()))throw Error('Stara poveznica #upit');
  for(const kind of ['KD-stablo','Mreža 8 × 8'])for(const dist of ['Grupisana','Uniformna']){
   await page.locator('#kind').selectOption({label:kind});await page.locator('#dist').selectOption({label:dist});
   const c=page.locator('canvas'),box=await c.boundingBox();await page.mouse.move(box.x+box.width*.2,box.y+box.height*.2);await page.mouse.down();await page.mouse.move(box.x+box.width*.7,box.y+box.height*.7);await page.mouse.up();
   if(!(await page.locator('#result').innerText()).includes('provjera svih 220 tačaka prošla'))throw Error('Prostorni upit');
  }
  await page.getByRole('button',{name:'Projekat i upit',exact:true}).click();
  for(const metric of ['query','total','build','prep','wall']){await page.locator('#metric').selectOption(metric);if(!(await page.locator('#versions').innerText()).includes('V6'))throw Error('Filter mjera');}
  await page.getByRole('button',{name:'Performanse',exact:true}).click();
  for(const value of await page.locator('#team option').allTextContents()){await page.locator('#team').selectOption({label:value});await page.locator('#group').selectOption('7');await page.locator('#field').selectOption({index:2});if(!(await page.locator('#share').innerText()).includes('Aktivne niti'))throw Error('Raspodjela');}
  for(const id of ['sel0','sel1','sel2','sel3','sel4','sel5']){const sel=page.locator('#'+id);for(const value of await sel.locator('option').allTextContents()){await sel.selectOption({label:value});if(!(await page.locator('#scale').innerText()).includes('Medijan'))throw Error('Filter skaliranja '+id)}}
  await page.getByRole('button',{name:'Opterećenje',exact:true}).click();
  for(const mode of ['omp-dynamic','omp-guided','omp-static','seq']){await page.locator('#cmode').selectOption(mode);for(const n of await page.locator('#cthreads option').allTextContents()){await page.locator('#cthreads').selectOption(n);await page.locator('#cgroup').selectOption('7');await page.locator('#crep').selectOption('3');if(!(await page.locator('#details').innerText()).includes('Radnik'))throw Error('CPU filter');}}
  await page.getByRole('button',{name:'VTune',exact:true}).click();
  if(!(await page.getByRole('heading',{name:'Hotspots paralelnog PSI-ja · Intel i7-1355U'}).isVisible()))throw Error('Hotspots');
  if(!(await page.locator('section:not([hidden])').allTextContents()).join(' ').includes('25,0%'))throw Error('VTune vrijednost');
  await page.getByRole('button',{name:'Izvještaji',exact:true}).click();await page.locator('details summary').click();
  for(const img of await page.locator('#gallery img').all()){await img.scrollIntoViewIfNeeded();await img.waitFor({state:'visible'});await img.evaluate(el=>el.decode());if(!await img.evaluate(el=>el.naturalWidth>0))throw Error('Grafikon '+await img.getAttribute('src'));}
  const hrefs=await page.locator('a[href]').evaluateAll(as=>as.map(a=>a.href));
  for(const href of hrefs.filter(h=>h.startsWith('file:')&&!h.includes('#'))){if(!fs.existsSync(fileURLToPath(href)))throw Error('Ne postoji link '+href)}
  for(const href of hrefs.filter(h=>server&&h.startsWith(base.replace('/index.html',''))&&!h.includes('#'))){const response=await page.request.get(href);if(!response.ok())throw Error('HTTP link '+href+': '+response.status())}
  if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw Error('Horizontalni preljev dokumenta '+width);
  if(errors.length)throw Error(errors.join('\n'));
  await page.goto(base+'#mikroarhitektura');
  if(process.env.P07_SCREENSHOT_DIR){fs.mkdirSync(process.env.P07_SCREENSHOT_DIR,{recursive:true});await page.screenshot({path:path.join(process.env.P07_SCREENSHOT_DIR,'prikaz-'+width+'.png'),fullPage:true});}
  console.log('PASS',width,'navigacija, filteri, upit, grafikoni, linkovi, VTune i raspored');await page.close();
 }
 await browser.close();
 if(server)await new Promise(resolve=>server.close(resolve));
})().catch(e=>{console.error(e);process.exit(1)});
