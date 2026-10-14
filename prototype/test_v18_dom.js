// Run the actual inline script with a dependency-free DOM. Synthetic data only.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Element {
 constructor(tag){this.tagName=tag;this.children=[];this.attrs={};this.hidden=false;this.value='';this.checked=false;this.listeners={};this._text='';this.scrollLeft=0;this.clientWidth=277;}
 append(e){this.children.push(e);e.parent=this;} replaceChildren(){this.children=[];this._text='';}
 set textContent(v){this._text=String(v);this.children=[];} get textContent(){return this._text+this.children.map(e=>e.textContent).join('');}
 setAttribute(k,v){this.attrs[k]=v;} removeAttribute(k){delete this.attrs[k];}
 addEventListener(k,f){this.listeners[k]=f;} focus(){this.focused=true;} reset(){} reportValidity(){return true;}
 querySelector(selector){if(selector==='.manse-daeun .current'){const row=walk(this).find(e=>e.attrs.class==='manse-daeun');return row?.children.find(e=>e.attrs.class==='current')||null;}throw new Error('Unexpected selector '+selector);}
 closest(selector){let e=this;while(e){if(selector==='.table-wrap'&&e.attrs.class==='table-wrap')return e;e=e.parent;}return null;}
 getBoundingClientRect(){return this.attrs.class==='current'?{left:608,width:128}:{left:48,width:this.clientWidth};}
}
const html=fs.readFileSync(__dirname+'/local_web.html','utf8');
const menu=JSON.parse(fs.readFileSync(__dirname+'/../cards/menu-cards-draft-v0.1.json','utf8'));
const ui=JSON.parse(fs.readFileSync(__dirname+'/../cards/zodiac-cards-draft-v0.1.json','utf8')).ui_text;
const nodes=new Map([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element('div')]));
const context=vm.createContext({document:{getElementById:id=>nodes.get(id),createElement:tag=>new Element(tag),createElementNS:(ns,tag)=>new Element(tag),createTextNode:text=>{const e=new Element('#text');e.textContent=text;return e;}},window:{addEventListener(){}},location:{reload(){}},AbortController});
vm.runInContext(html.match(/<script nonce="__TOKEN__">([\s\S]*?)<\/script>/)[1].replace('__ZODIAC_UI__',JSON.stringify(ui)).replace('__MENU_UI__',JSON.stringify(menu)).replace('__MANSE_UI__',fs.readFileSync(__dirname+'/../cards/manse-cards-draft-v0.1.json','utf8')),context);
context.result=JSON.parse(fs.readFileSync(0,'utf8'));
const run=code=>vm.runInContext(code,context),walk=e=>[e,...e.children.flatMap(walk)];
const text=id=>nodes.get(id).textContent;
const aliasCards=JSON.parse(fs.readFileSync(__dirname+'/../cards/alias-cards-draft-v0.1.json','utf8'));
run('showMenu()');
assert.equal(nodes.get('category-menu').children.length,7);
assert.equal(nodes.get('input-section').hidden,true);
menu.tiles.forEach((t,i)=>{const e=nodes.get('category-menu').children[i];assert.ok(e.textContent.includes(t.title));assert.ok(e.textContent.includes(t.desc));assert.ok(e.textContent.includes(menu.ui['badge_'+t.access]));});
run("openCategory('manse')");assert.equal(nodes.get('input-section').hidden,false);
run('show(result)');assert.equal(nodes.get('summary-section').hidden,false);assert.equal(nodes.get('panel').hidden,true);
assert.equal(walk(nodes.get('summary')).filter(e=>e.tagName==='svg').length,1);
assert.equal(walk(nodes.get('summary')).filter(e=>e.attrs['data-manse-section']).length,9);
const manseCards=JSON.parse(fs.readFileSync(__dirname+'/../cards/manse-cards-draft-v0.1.json','utf8'));
assert.equal(text('summary').split(manseCards.required_disclaimer).length-1,1);
assert.equal(nodes.get('disclaimer').hidden,true);
assert.ok(text('summary').includes('약 7세'));
const current=nodes.get('summary').querySelector('.manse-daeun .current');
if(current)assert.equal(current.closest('.table-wrap').scrollLeft,485.5);
// Explicit geometry contract, including no current luck and a left-edge clamp.
const selectCurrent=nodes.get('summary').querySelector;
const scrollBox={scrollLeft:0,clientWidth:300,getBoundingClientRect:()=>({left:50})};
nodes.get('summary').querySelector=()=>({closest:()=>scrollBox,getBoundingClientRect:()=>({left:650,width:120})});
run('revealCurrentDaeun()');assert.equal(scrollBox.scrollLeft,510);
nodes.get('summary').querySelector=()=>null;run('revealCurrentDaeun()');assert.equal(scrollBox.scrollLeft,510);
nodes.get('summary').querySelector=selectCurrent;
assert.ok(!text('summary').includes('undefined'));
context.badTree=[{tag:'script',attrs:{},children:['malicious']}];
assert.throws(()=>run("mountManse($('summary'),badTree)"),/Invalid display tree/);
context.badTree=[{tag:'span',attrs:{onclick:'malicious'},children:[]}];
assert.throws(()=>run("mountManse($('summary'),badTree)"),/Invalid display attribute/);
for(const id of menu.tiles.map(t=>t.id)){
 run('showMenu()');nodes.get('category-menu').children[menu.tiles.findIndex(t=>t.id===id)].listeners.click();
 assert.equal(nodes.get('category-menu').hidden,true);
 assert.equal(nodes.get('category-nav').hidden,false);
 const tile=menu.tiles.find(t=>t.id===id);
 if(!['manse','me'].includes(id))assert.ok(!text('topic-body').includes(aliasCards.labels.alias));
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
 if(id==='love'){
  assert.deepEqual(JSON.parse(run("JSON.stringify(sections.find(s=>s.key==='report').chapters.map(c=>c.id))")),['ch3']);
  assert.deepEqual(JSON.parse(run("JSON.stringify(sections.find(s=>s.key==='report').chapters[0].items.map(i=>i.id))")),['match','charm']);
 }
 if(id==='money_work'){
  assert.equal(run("sections.some(s=>s.key==='report')"),false);
 }
 if(['love','money_work'].includes(id)){
  assert.deepEqual(JSON.parse(run("JSON.stringify(sections.filter(s=>s.year).flatMap(s=>s.years))")),[2026,2027]);
  const yearly=JSON.parse(run('JSON.stringify(sections.filter(s=>s.year))'));
  assert.equal(yearly.length,2);
  assert.deepEqual(yearly.map(s=>s.label),['올해 2026년','내년 2027년']);
  yearly.forEach(s=>assert.equal(s.tab_label,s.label));
  assert.ok(yearly[1].display_fragments.every(f=>f.card_id.endsWith('.alt')));
  const ids=yearly.flatMap(s=>s.display_fragments.map(f=>f.card_id));
  assert.equal(new Set(ids).size,ids.length);
  const serialized=run('JSON.stringify(sections)');
  for(const forbidden of ['love_years','serious_years','money_years','move_years','timeline','work_style','money_style'])assert.ok(!serialized.includes(forbidden));
 }
 if(id==='me'){
  assert.equal(nodes.get('base-section').hidden,true);assert.equal(nodes.get('tabs').hidden,true);
  assert.ok(text('topic-body').includes(context.result.me.headline));
  if(context.result.me.alias){
   const children=nodes.get('topic-body').children;
   assert.ok(children[0].textContent.includes(context.result.me.headline));
   assert.equal(children[1].textContent,context.result.me.alias.line.replaceAll('**',''));
   assert.equal(children[2].tagName,'small');assert.equal(children[2].textContent,aliasCards.help.vs_zodiac);
   assert.equal(children[3].tagName,'section');
  }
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
// Identity, not text, governs duplicates, before preview extraction; each visit starts fresh.
context.yearSections=[
 {key:'year_love',year:2026,label:'올해 2026년',tab_label:'올해 2026년',status:'ok',body:'같은 문장이에요.',display_fragments:[{card_id:'year.topic.love.wealth',text:'같은 문장이에요.'}]},
 {key:'next_year_love',year:2027,label:'내년 2027년',tab_label:'내년 2027년',status:'ok',body:'같은 문장이에요.',display_fragments:[{card_id:'year.topic.love.wealth',text:'같은 문장이에요.'}]}
];
const originalYears=JSON.stringify(context.yearSections);
run('const mergedYears=mergeCategoryYears(yearSections)');
assert.equal(run('mergedYears.length'),1);
assert.equal(run('mergedYears[0].label'),'올해 2026년 · 내년 2027년');
assert.equal(run('mergedYears[0].body'),'같은 문장이에요.');
assert.equal(JSON.stringify(context.yearSections),originalYears);
assert.equal(run('JSON.stringify(mergeCategoryYears(mergedYears))'),run('JSON.stringify(mergedYears)'));
for(const change of [{status:'abstain'},{body:'다른 문장이에요.'},{display_fragments:[{card_id:'year.topic.love.output',text:'같은 문장이에요.'}]},{year:null}]){
 context.separateYears=JSON.parse(originalYears);Object.assign(context.separateYears[1],change);
 assert.equal(run('mergeCategoryYears(separateYears).length'),2);
}
context.duplicateSections=[
 {key:'money',status:'ok',body:'첫 문장이에요. 같은 글이에요.',display_fragments:[{card_id:'money.first',text:'첫 문장이에요.'},{card_id:'money.same',text:'같은 글이에요.'}]},
 {key:'work',status:'ok',body:'다른 변형이에요. 같은 글이에요.',display_fragments:[{card_id:'money.first',text:'다른 변형이에요.'},{card_id:'work.same',text:'같은 글이에요.'}]},
 {key:'report',chapters:[{id:'ch4',items:[
  {id:'repeat',status:'ok',body:'첫 문장이에요.',rows:[],display_fragments:[{card_id:'money.first',text:'첫 문장이에요.'}]},
  {id:'mixed',status:'ok',body:'첫 문장이에요. 남길 문장이에요.',rows:[{theme:'표는 보존해요.'}],display_fragments:[{card_id:'money.first',text:'첫 문장이에요.'},{card_id:'report.keep',text:'남길 문장이에요.'}]},
  {id:'hold',status:'abstain',body:'판단 보류',rows:[],display_fragments:[]}
 ]}]}
];
const untouched=JSON.stringify(context.duplicateSections);
run('const deduped=dedupeCategory(duplicateSections)');
assert.equal(run('deduped[1].body'),'같은 글이에요.');
assert.deepEqual(JSON.parse(run('JSON.stringify(deduped[2].chapters[0].items.map(i=>i.id))')),['mixed','hold']);
assert.equal(run('deduped[2].chapters[0].items[0].body'),'남길 문장이에요.');
assert.equal(run('deduped[2].chapters[0].items[0].rows.length'),1);
assert.equal(JSON.stringify(context.duplicateSections),untouched);
assert.equal(run('JSON.stringify(dedupeCategory(duplicateSections))'),run('JSON.stringify(deduped)'));
assert.equal(run('JSON.stringify(dedupeCategory(deduped))'),run('JSON.stringify(deduped)'));
// Full report still exists for CLI/API consumers, without a category tile.
assert.ok(context.result.report.chapters.find(c=>c.id==='ch4').items.some(i=>i.id==='work_style'));
assert.ok(context.result.report.chapters.find(c=>c.id==='ch4').items.some(i=>i.id==='money_style'));
assert.ok(!menu.tiles.some(t=>['report','lack'].includes(t.id)));
// Card-provided unknown-time notice appears once, above the portrait heading.
context.unknownMe={status:'ok',headline:'',sections:[{label:'타고난 바탕',notice:'합성 안내예요.',paragraphs:[{label:'자정부터 오전 12시 44분 무렵 사이에 태어났다면,',body:'합성 본문이에요.'}]}]};
run("renderMe($('topic-body'),unknownMe)");
assert.equal(text('topic-body').split('합성 안내예요.').length-1,1);
assert.ok(text('topic-body').indexOf('합성 안내예요.')<text('topic-body').indexOf('타고난 바탕'));
assert.ok(text('topic-body').includes('자정부터 오전 12시 44분'));
run('clearAll()');assert.equal(run('cachedReading'),null);assert.equal(text('topic-body'),'');assert.equal(text('preview-body'),'');
assert.ok(!/innerHTML|localStorage|sessionStorage|document.cookie|console.log/.test(html));
console.log('PASS: seven tiles, two-year mapping, no timeline, current luck scroll, paid/free, preview, keyboard, back, clear');
