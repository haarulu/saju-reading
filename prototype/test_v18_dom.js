// Run the actual inline script with a dependency-free DOM. Synthetic data only.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Element {
 constructor(tag){this.tagName=tag;this.children=[];this.attrs={};this.hidden=false;this.value='';this.checked=false;this.listeners={};this._text='';}
 append(e){this.children.push(e);} replaceChildren(){this.children=[];this._text='';}
 set textContent(v){this._text=String(v);this.children=[];} get textContent(){return this._text+this.children.map(e=>e.textContent).join('');}
 setAttribute(k,v){this.attrs[k]=v;} removeAttribute(k){delete this.attrs[k];}
 addEventListener(k,f){this.listeners[k]=f;} focus(){this.focused=true;} reset(){} reportValidity(){return true;}
}
const html=fs.readFileSync(__dirname+'/local_web.html','utf8');
const menu=JSON.parse(fs.readFileSync(__dirname+'/../cards/menu-cards-draft-v0.1.json','utf8'));
const ui=JSON.parse(fs.readFileSync(__dirname+'/../cards/zodiac-cards-draft-v0.1.json','utf8')).ui_text;
const nodes=new Map([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element('div')]));
const context=vm.createContext({document:{getElementById:id=>nodes.get(id),createElement:tag=>new Element(tag)},window:{addEventListener(){}},location:{reload(){}},AbortController});
vm.runInContext(html.match(/<script nonce="__TOKEN__">([\s\S]*?)<\/script>/)[1].replace('__ZODIAC_UI__',JSON.stringify(ui)).replace('__MENU_UI__',JSON.stringify(menu)),context);
context.result=JSON.parse(fs.readFileSync(0,'utf8'));
const run=code=>vm.runInContext(code,context),walk=e=>[e,...e.children.flatMap(walk)];
const text=id=>nodes.get(id).textContent;
run('showMenu()');
assert.equal(nodes.get('category-menu').children.length,9);
assert.equal(nodes.get('input-section').hidden,true);
menu.tiles.forEach((t,i)=>{const e=nodes.get('category-menu').children[i];assert.ok(e.textContent.includes(t.title));assert.ok(e.textContent.includes(t.desc));assert.ok(e.textContent.includes(menu.ui['badge_'+t.access]));});
run("openCategory('manse')");assert.equal(nodes.get('input-section').hidden,false);
run('show(result)');assert.equal(nodes.get('summary-section').hidden,false);assert.equal(nodes.get('panel').hidden,true);
for(const id of menu.tiles.map(t=>t.id)){
 run('showMenu()');nodes.get('category-menu').children[menu.tiles.findIndex(t=>t.id===id)].listeners.click();
 assert.equal(nodes.get('category-menu').hidden,true);
 assert.equal(nodes.get('category-nav').hidden,false);
 const tile=menu.tiles.find(t=>t.id===id);
 if(id==='newyear'){
  assert.equal(nodes.get('tabs').children.length,2);
  assert.equal(nodes.get('tabs').children[1].attrs['aria-selected'],'true');
  assert.equal(text('topic-body').split(menu.ui.local_test_note).length-1,1);
  assert.equal(text('topic-body').split(menu.ui.paywall).length-1,1);
  assert.equal(walk(nodes.get('topic-body')).filter(e=>e.tagName==='tr').length,12);
  for(const row of context.result.newyear.tabs[1].months)assert.ok(text('topic-body').includes(row.period_label));
  assert.ok(text('category-title').includes(String(context.result.newyear.tabs[1].year)));
  const content=context.result.newyear.tabs[1].sections;
  assert.ok(text('topic-body').indexOf(content.find(s=>s.id==='why').body)<text('topic-body').indexOf(menu.ui.paywall));
  nodes.get('tabs').children[0].listeners.click();assert.equal(nodes.get('tabs').children[0].attrs['aria-selected'],'true');
 }else if(tile.access==='paid'){
  assert.equal(nodes.get('paid-preview').hidden,false);
  assert.equal(text('category-paywall').split(menu.ui.local_test_note).length-1,1);
  assert.ok(text('preview-body').length>0);
  assert.ok(!text('preview-body').includes('**한 줄로:**'),'Preview renders the approved headline markup');
  if(id==='lack')assert.equal(nodes.get('panel').hidden,true,'No empty tab after the entire first paragraph is previewed');
 }else assert.equal(nodes.get('paid-preview').hidden,true);
 if(id==='love')assert.deepEqual(JSON.parse(run("JSON.stringify(sections.find(s=>s.key==='report').chapters.map(c=>c.id))")),['ch3']);
 if(id==='money_work'){
  assert.deepEqual(JSON.parse(run("JSON.stringify(sections.find(s=>s.key==='report').chapters.map(c=>c.id))")),['ch4','special']);
  assert.deepEqual(JSON.parse(run("JSON.stringify(sections.find(s=>s.key==='report').chapters[1].items.map(i=>i.id))")),['move_years']);
 }
 if(id==='me'){
  assert.equal(nodes.get('base-section').hidden,true);assert.equal(nodes.get('tabs').hidden,true);
  assert.ok(text('topic-body').includes(context.result.me.headline));
  for(const s of context.result.me.sections){assert.ok(text('topic-body').includes(s.label));assert.ok(text('topic-body').includes(s.body));}
  assert.ok(!text('topic-body').includes('###'));assert.ok(!text('topic-body').includes(menu.ui.paywall));
 }
 if(nodes.get('tabs').children.length){
  const b=nodes.get('tabs').children[0];b.listeners.keydown({key:'End',preventDefault(){}});
  assert.equal(nodes.get('tabs').children.at(-1).focused,true);
 }
 nodes.get('menu-back').listeners.click();assert.equal(nodes.get('category-menu').hidden,false);
}
// DOM copy does not mutate the original response, so previews remain complete on revisit.
run("openCategory('love')");const preview=text('preview-body');run("showMenu();openCategory('love')");assert.equal(text('preview-body'),preview);
// Card-provided unknown-time notice appears once, above the portrait heading.
context.unknownMe={status:'ok',headline:'',sections:[{label:'타고난 바탕',notice:'합성 안내예요.',paragraphs:[{label:'자정부터 오전 12시 44분 무렵 사이에 태어났다면,',body:'합성 본문이에요.'}]}]};
run("renderMe($('topic-body'),unknownMe)");
assert.equal(text('topic-body').split('합성 안내예요.').length-1,1);
assert.ok(text('topic-body').indexOf('합성 안내예요.')<text('topic-body').indexOf('타고난 바탕'));
assert.ok(text('topic-body').includes('자정부터 오전 12시 44분'));
run('clearAll()');assert.equal(run('cachedReading'),null);assert.equal(text('topic-body'),'');assert.equal(text('preview-body'),'');
assert.ok(!/innerHTML|localStorage|sessionStorage|document.cookie|console.log/.test(html));
console.log('PASS: nine tiles, mapping, paid/free, preview, yearly default, twelve rows, keyboard, back, clear');
