// Actual page script, dependency-free synthetic DOM and network state checks.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Element {
 constructor(tag){this.tagName=tag;this.children=[];this.attrs={};this.hidden=false;this.value='';this.checked=false;this.listeners={};this._text='';}
 append(e){this.children.push(e);} replaceChildren(){this.children=[];this._text='';}
 set textContent(value){this._text=String(value);this.children=[];}
 get textContent(){return this._text+this.children.map(e=>e.textContent).join('');}
 setAttribute(k,v){this.attrs[k]=v;} removeAttribute(k){delete this.attrs[k];}
 addEventListener(k,fn){this.listeners[k]=fn;} focus(){this.focused=true;}
 reset(){this.resetCalled=true;} requestSubmit(){this.submitCalled=true;}
}
const html=fs.readFileSync(__dirname+'/local_web.html','utf8');
const nodes=new Map([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element('div')]));
const document={getElementById:id=>nodes.get(id),createElement:tag=>new Element(tag)};
const context=vm.createContext({document,window:{addEventListener(){}},location:{reload(){}},AbortController});
const ui=JSON.parse(fs.readFileSync(__dirname+'/../cards/zodiac-cards-draft-v0.1.json','utf8')).ui_text;
const menu=JSON.parse(fs.readFileSync(__dirname+'/../cards/menu-cards-draft-v0.1.json','utf8'));
vm.runInContext(html.match(/<script nonce="__TOKEN__">([\s\S]*?)<\/script>/)[1].replace('__ZODIAC_UI__',JSON.stringify(ui)).replace('__MENU_UI__',JSON.stringify(menu)).replace('__MANSE_UI__',fs.readFileSync(__dirname+'/../cards/manse-cards-draft-v0.1.json','utf8')),context);
context.catalog=JSON.parse(fs.readFileSync(0,'utf8'));
const run=code=>vm.runInContext(code,context),walk=e=>[e,...e.children.flatMap(walk)];
const body=nodes.get('topic-body');
run('showZodiac(catalog)');
assert.equal(nodes.get('summary-section').hidden,true);
assert.equal(nodes.get('base-section').hidden,true);
assert.equal(nodes.get('tabs').children[0].textContent,'띠운세');
assert.equal(nodes.get('disclaimer').hidden,true);
assert.ok(body.textContent.includes(ui.empty));
let buttons=walk(body).filter(e=>e.tagName==='button');assert.equal(buttons.length,12);
for(const [i,option] of context.catalog.options.entries()){
 buttons[i].listeners.click();const card=context.catalog.cards[option.branch];
 assert.equal(buttons.filter(b=>b.attrs['aria-pressed']==='true').length,1);
 assert.ok(body.textContent.includes(card.label));
 assert.ok(body.textContent.includes(card.personality.split('\n')[1]));
 assert.ok(body.textContent.includes(card.yearly.split('\n')[1]));
 assert.equal(body.textContent.split(context.catalog.notice_once).length-1,1);
 assert.equal(body.textContent.split(context.catalog.disclaimer).length-1,1);
 assert.ok(body.textContent.indexOf(context.catalog.intro)<body.textContent.indexOf(context.catalog.period_note));
 assert.ok(body.textContent.indexOf(context.catalog.period_note)<body.textContent.indexOf(context.catalog.notice_once));
 assert.ok(body.textContent.indexOf(context.catalog.notice_once)<body.textContent.indexOf('2027년'));
 const table=walk(body).find(e=>e.tagName==='table');
 assert.deepEqual(walk(table).filter(e=>e.tagName==='td').map(e=>e.textContent),[card.nominal_birth_years.join(' · ')]);
 assert.ok(body.textContent.indexOf(context.catalog.notice)>body.textContent.indexOf(ui.year_list_header));
}
let prevented=false;buttons[0].listeners.keydown({key:'End',preventDefault(){prevented=true;}});
assert.equal(prevented,true);assert.equal(buttons[11].focused,true);
context.catalog.selected='wu';
context.result={summary:{pillars:[]},base:{body:'합성 기본'},sections:[{key:'love',label:'연애',tab_label:'연애',status:'ok',body:'합성 연애'}],disclaimer:'합성 사주 면책',zodiac:context.catalog};
run('show(result);activate(1,true)');
assert.equal(nodes.get('summary-section').hidden,true); // v20b: manse is now a separate category.
assert.equal(nodes.get('disclaimer').hidden,true);
assert.equal(walk(body).find(e=>e.tagName==='button'&&e.attrs['aria-pressed']==='true').textContent,'말띠');
assert.ok(!body.textContent.includes('합성 사주 면책'));
run('activate(0)');assert.equal(body.textContent,'합성 연애');assert.equal(nodes.get('disclaimer').hidden,false);
assert.notEqual(nodes.get('status').textContent,ui.select_hint);
run('activate(1)');assert.ok(body.textContent.includes('말띠'));
context.catalog.message='<script>합성 상태</script>';
run('showZodiac(catalog)');assert.ok(body.textContent.includes(context.catalog.message));assert.equal(walk(body).filter(e=>e.tagName==='script').length,0);
run('clearAll()');assert.equal(body.textContent,'');assert.equal(run('sections.length'),0);assert.equal(nodes.get('results').hidden,true);
assert.ok(!/innerHTML|localStorage|sessionStorage|document.cookie/.test(html));
(async()=>{
 let complete;
 context.fetch=async(url,options)=>{assert.equal(url,'/api/zodiac');assert.equal(options.method,'POST');assert.equal(options.body,'{}');assert.equal(options.cache,'no-store');return await new Promise(resolve=>complete=resolve);};
 const pending=run('loadZodiac()');assert.equal(nodes.get('status').textContent,ui.loading);
 complete({ok:true,json:async()=>({...context.catalog,selected:null,message:''})});await pending;
 assert.ok(body.textContent.includes(ui.empty));
 context.fetch=async()=>{throw new Error('PRIVATE_SENTINEL');};await run('loadZodiac()');
 assert.equal(nodes.get('error').hidden,false);assert.ok(!nodes.get('error-message').textContent.includes('PRIVATE_SENTINEL'));
 context.fetch=async()=>({ok:true,json:async()=>({...context.catalog,selected:null,message:''})});
 await nodes.get('retry').listeners.click();assert.equal(nodes.get('error').hidden,true);
 // Late responses cannot restore cleared choices or overwrite a newer reading.
 context.fetch=async()=>await new Promise(resolve=>complete=resolve);
 const stale=run('loadZodiac()');run('clearAll()');complete({ok:true,json:async()=>context.catalog});await stale;
 assert.equal(nodes.get('results').hidden,true);assert.equal(run('sections.length'),0);
 console.log('PASS: 12 choices, keyboard, fixed preview order, metadata, one disclaimer, prefill, tabs, clear, loading, empty, offline retry, stale response');
})().catch(error=>{console.error(error);process.exitCode=1;});
