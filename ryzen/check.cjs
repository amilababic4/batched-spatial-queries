const {chromium}=require('playwright');
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../docs/odbrana');
const build=path.resolve(__dirname,'../build/ryzen');
const http=require('node:http');
const server=http.createServer((req,res)=>{
 const n=path.basename(req.url);
 if(!n||!fs.existsSync(path.join(dir,n)))return res.writeHead(404).end();
 res.setHeader('Content-Type',({'js':'text/javascript','css':'text/css','html':'text/html','pdf':'application/pdf'})[n.split('.').pop()]||'application/octet-stream');
 fs.createReadStream(path.join(dir,n)).pipe(res);
});
(async()=>{
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const browser=await chromium.launch({channel:'msedge',headless:true});
 try{
  const page=await browser.newPage();page.setDefaultTimeout(3000);
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const root='http://127.0.0.1:'+server.address().port+'/';
  await page.goto(root+'index.html');
  const hashes=await page.locator('nav a').evaluateAll(as=>as.map(a=>a.hash));
  for(const width of [390,1366]){
   await page.setViewportSize({width,height:850});
   await page.click('#how');
   assert((await page.innerText('#guide')).includes('252 mjerenja'));
   await page.keyboard.press('Escape');
   for(let i=0;i<10;i++){
    await page.locator('.guide-bar .version-code').nth(i).click();
    assert((await page.innerText('#guide-title')).startsWith('V'+i+' ·'));
    assert((await page.textContent('#guide pre')).length>400);
    assert.equal(await page.locator('#guide .focus-line').count(),1);
    await page.click('#guide button');
   }
   for(let m=0;m<3;m++){
    await page.locator('.cpu-switch button').nth(m).click();
    for(const hash of hashes){
     await page.locator('nav a[href="'+hash+'"]').click();
     await page.waitForTimeout(80);
     assert(await page.locator(m&&hash!=='#upit'?'#zen article':'main section:visible').count(),hash);
     if(m===1&&hash==='#vtune'){
       await page.locator('#zen td .version-code').filter({hasText:/^V1$/}).first().click();
       assert((await page.innerText('#guide .focus-line')).includes('schedule(static)'));
       await page.keyboard.press('Escape');
     }
     if(m===2&&['#niti','#brute','#grafikoni'].includes(hash)){
      for(const pin of [0,1])for(const metric of [0,1,2,3,4,5,6]){
       await page.selectOption('#zpin',{index:pin});
       await page.selectOption('#zmetric',{index:metric});
       assert.equal(await page.locator('#zen svg').first().locator('circle').count(),m*6);
      }
     }
     if(m===1&&['#niti','#brute','#grafikoni'].includes(hash)){
      for(const j of [0,1]){
       await page.selectOption('#zpin',{index:j});
       if(hash!=='#brute')for(const k of [2,1,0])await page.selectOption('#zseries',{index:k});
       if(hash==='#grafikoni')assert(await page.locator('#zcharts article').count()>=4);
       else{
        assert.equal(await page.locator('#zresults tr').count(),6);
        assert.equal(await page.locator('#zresults tr.best').count(),1);
        for(let k=0;k<4;k++)await page.selectOption('#zmetric',{index:k});
       }
      }
     }
     if(m&&hash!=='#upit'){
      assert(!/NaN|undefined|Infinity/.test(await page.innerText('#zen')));
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),hash+' overflow '+width);
     }
     if(m&&['#grafikoni','#rad'].includes(hash))assert.equal(await page.locator('#zen .worker-time:visible').count(),12);
     if(m===2&&hash==='#niti')await page.screenshot({path:path.join(build,width+'.png')});
    }
   }
  }
  for(const link of await page.locator('a[href]').evaluateAll(as=>as.map(a=>a.getAttribute('href')))){
   if(/^[^:#]+\.(pdf|html)$/.test(link))assert(fs.existsSync(path.join(dir,link)),link);
  }
  await page.goto(root+'P07-zavrsni-izvjestaj.html#ryzen');
  assert(await page.locator('#ryzen article').count()>=14);
  await page.goto(root+'P07-Intel.html');
  assert.equal(await page.locator('#ryzen').count(),0);
  assert.deepEqual(errors,[]);
  console.log('OK',hashes.length,'routes, 3 modes, 2 widths');
  await page.goto(require('node:url').pathToFileURL(path.join(build,'appendix.html')).href);
  await page.pdf({path:path.join(build,'appendix.pdf'),preferCSSPageSize:true,printBackground:true});
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>server.close());
