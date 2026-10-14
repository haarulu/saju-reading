// Real local browser, disposable profile, synthetic input only.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {chromium}=require('playwright');
const cards=JSON.parse(fs.readFileSync(path.join(__dirname,'../cards/alias-cards-draft-v0.1.json'),'utf8'));
const menu=JSON.parse(fs.readFileSync(path.join(__dirname,'../cards/menu-cards-draft-v0.1.json'),'utf8'));
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true});
 try {
  const page=await browser.newPage({viewport:{width:1440,height:1000}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const get=await page.goto('http://127.0.0.1:8765/');assert.equal(get.status(),200);
  assert.ok(get.headers()['cache-control'].includes('no-store'));
  async function select(id){await page.locator('#category-menu button').nth(menu.tiles.findIndex(t=>t.id===id)).click();}
  await select('manse');
  await page.locator('#birth-date').fill('1990-05-17');
  await page.locator('#birth-time').fill('12:00');
  await page.locator('#gender').selectOption('male');
  await page.locator('#city').selectOption('custom');
  await page.locator('#longitude').fill('126.978');
  await page.locator('#reference-date').fill('2026-10-14');
  const pending=page.waitForResponse(r=>r.url().endsWith('/api/reading')&&r.request().method()==='POST',{timeout:240000});
  const start=Date.now();await page.locator('#submit').click();const post=await pending;
  const postSeconds=(Date.now()-start)/1000;
  assert.equal(post.status(),200);assert.ok(post.headers()['cache-control'].includes('no-store'));
  const data=await post.json();assert.equal(data.me.alias.line,'**일주 별칭:** 검은 말');
  await page.locator('[data-copy="alias.labels.manse_line"]').waitFor();
  const observed=[];
  for(const viewport of [{width:1440,height:1000},{width:390,height:844}]){
   await page.setViewportSize(viewport);
   if(viewport.width===390){await page.locator('#menu-back').click();await select('manse');}
   const chart=page.locator('[data-manse-section="chart"]');
   assert.equal(await chart.locator('[data-copy="alias.labels.manse_line"]').innerText(),'일주 별칭: 검은 말');
   assert.deepEqual(await chart.evaluate(el=>{
    const table=el.querySelector('.table-wrap');let n=table.nextElementSibling;const out=[];
    for(let i=0;i<3;i++,n=n.nextElementSibling)out.push([n.tagName,n.dataset.copy]);return out;
   }),[['P','alias.labels.manse_line'],['SMALL','alias.help.what'],['SMALL','alias.help.vs_zodiac']]);
   assert.ok(await chart.evaluate(el=>parseFloat(getComputedStyle(el.querySelector('small[data-copy="alias.help.what"]')).fontSize)<parseFloat(getComputedStyle(el.querySelector('[data-copy="alias.labels.manse_line"]')).fontSize)));
   await chart.screenshot({path:path.join(__dirname,`../v22-manse-${viewport.width}.png`)});
   await page.locator('#menu-back').click();await select('me');
   const body=page.locator('#topic-body');
   assert.deepEqual(await body.evaluate(el=>[...el.children].slice(0,4).map(n=>n.tagName)),['P','P','SMALL','SECTION']);
   assert.equal(await body.locator(':scope > p').nth(1).innerText(),data.me.alias.line.replaceAll('**',''));
   assert.equal(await body.locator(':scope > small').innerText(),cards.help.vs_zodiac);
   assert.ok(await body.evaluate(el=>parseFloat(getComputedStyle(el.children[2]).fontSize)<parseFloat(getComputedStyle(el.children[1]).fontSize)));
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   await body.evaluate(el=>el.scrollIntoView({block:'start'}));
   await page.screenshot({path:path.join(__dirname,`../v22-me-${viewport.width}.png`)});
   observed.push({width:viewport.width,manse:'after_table_before_elements',me:'after_headline_before_sections',helpSmaller:true});
  }
  for(const id of ['love','money_work','newyear','zodiac']){
   await page.locator('#menu-back').click();await select(id);
   assert.ok(!(await page.locator('body').innerText()).includes(cards.labels.alias));
   assert.ok(!(await page.locator('body').innerText()).includes(cards.help.vs_zodiac));
  }
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({get:get.status(),post:post.status(),postSeconds,cache:'no-store',observed,otherCategories:'alias_and_help_absent',browserErrors:errors},null,2));
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
