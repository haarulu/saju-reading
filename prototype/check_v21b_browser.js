// Real Chromium/Edge, local server, synthetic form only. No saved browser profile.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {chromium}=require('playwright');
const cards=JSON.parse(fs.readFileSync(path.join(__dirname,'../cards/flow-cards-draft-v0.1.json'),'utf8'));
const menu=JSON.parse(fs.readFileSync(path.join(__dirname,'../cards/menu-cards-draft-v0.1.json'),'utf8'));
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true});
 try {
  const page=await browser.newPage({viewport:{width:1440,height:1000}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const get=await page.goto('http://127.0.0.1:8765/');
  assert.equal(get.status(),200);assert.ok(get.headers()['cache-control'].split(',').map(s=>s.trim()).includes('no-store'));
  await page.locator('#category-menu button').nth(menu.tiles.findIndex(t=>t.id==='love')).click();
  await page.locator('#birth-date').fill('1990-05-17');
  await page.locator('#birth-time').fill('12:00');
  await page.locator('#gender').selectOption('male');
  await page.locator('#city').selectOption('custom');
  await page.locator('#longitude').fill('126.978');
  await page.locator('#reference-date').fill('2026-10-03');
  const pending=page.waitForResponse(r=>r.url().endsWith('/api/reading')&&r.request().method()==='POST',{timeout:240000});
  await page.locator('#submit').click();
  const post=await pending;assert.equal(post.status(),200);assert.ok(post.headers()['cache-control'].split(',').map(s=>s.trim()).includes('no-store'));
  const data=await post.json();
  await page.locator('#tabs button').filter({hasText:'올해 2026년'}).waitFor();
  const observed=[];
  for(const viewport of [{width:1440,height:1000},{width:390,height:844}]){
   await page.setViewportSize(viewport);
   for(const [category,topics] of [['love',['love']],['money_work',['money','work']]]){
    await page.locator('#menu-back').click();
    await page.locator('#category-menu button').nth(menu.tiles.findIndex(t=>t.id===category)).click();
    const rows=data.category_years[category];
    assert.deepEqual(rows.map(r=>r.year),[2026,2027]);
    assert.equal(rows.length,2);
    for(const [i,row] of rows.entries()){
     const tab=page.locator('#tabs button').filter({hasText:row.label});
     await tab.click();
     assert.equal(await tab.getAttribute('aria-selected'),'true');
     const visible=await page.locator('#topic-body').innerText();
     assert.equal(row.display_fragments.length,topics.length);
     for(const f of row.display_fragments){
      assert.ok(visible.includes(f.text));
      const parts=f.card_id.split('.');
      assert.equal(parts.length,i===0?4:5);
      if(i===1)assert.equal(parts[4],'alt');
      assert.equal(f.text,cards.year[i===0?'topic':'topic_alt'][parts[2]][parts[3]]);
     }
     assert.ok(await page.locator('#tabs button').filter({hasText:'올해 2026년'}).isVisible());
     assert.ok(await page.locator('#tabs button').filter({hasText:'내년 2027년'}).isVisible());
    }
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    // Frame the two year tabs and approved output; all inputs are synthetic.
    await page.locator('#tabs').evaluate(el=>el.scrollIntoView({block:'start'}));
    await page.screenshot({path:path.join(__dirname,`../v21b-${category}-${viewport.width}.png`)});
    observed.push({category,width:viewport.width,years:rows.map(r=>r.year),ids:rows.flatMap(r=>r.display_fragments.map(f=>f.card_id))});
   }
  }
  await page.locator('#menu-back').click();
  await page.locator('#category-menu button').nth(menu.tiles.findIndex(t=>t.id==='newyear')).click();
  assert.equal(await page.locator('#tabs button').count(),2);
  for(const [i,tab] of data.newyear.tabs.entries()){
   await page.locator('#tabs button').nth(i).click();
   const visible=await page.locator('#topic-body').innerText();
   for(const section of tab.sections.filter(s=>['summary','love','money','work'].includes(s.id)))assert.ok(visible.includes(section.body));
  }
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({get:get.status(),post:post.status(),cache:'no-store',observed,newyearTabs:2,browserErrors:errors},null,2));
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
