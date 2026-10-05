// Check actual rendered text against visible card fields, never the whole JSON.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Element {
 constructor(tag){this.tagName=tag;this.children=[];this.attrs={};this.hidden=false;this.value='';this.checked=false;this.listeners={};this._text='';}
 append(e){this.children.push(e);} replaceChildren(){this.children=[];this._text='';}
 set textContent(v){this._text=String(v);this.children=[];} get textContent(){return this._text+this.children.map(e=>e.textContent).join('');}
 setAttribute(k,v){this.attrs[k]=v;} removeAttribute(k){delete this.attrs[k];} addEventListener(k,fn){this.listeners[k]=fn;} focus(){} reset(){} reportValidity(){return true;}
}
const html=fs.readFileSync(__dirname+'/local_web.html','utf8');
const nodes=new Map([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element('div')]));
for(const key of ['retry','reload'])nodes.get(key).textContent=html.match(new RegExp('id="'+key+'"[^>]*>([^<]+)'))[1];
const context=vm.createContext({document:{getElementById:id=>nodes.get(id),createElement:tag=>new Element(tag)},window:{addEventListener(){}},location:{reload(){}},AbortController});
const data=JSON.parse(fs.readFileSync(0,'utf8')),source=data.source,annual=source.yearly['2027'];context.catalog=data.catalog;
const ui=source.ui_text;
const menu=JSON.parse(fs.readFileSync(__dirname+'/../cards/menu-cards-draft-v0.1.json','utf8'));
vm.runInContext(html.match(/<script nonce="__TOKEN__">([\s\S]*?)<\/script>/)[1].replace('__ZODIAC_UI__',JSON.stringify(ui)).replace('__MENU_UI__',JSON.stringify(menu)).replace('__MANSE_UI__',fs.readFileSync(__dirname+'/../cards/manse-cards-draft-v0.1.json','utf8')),context);
const run=code=>vm.runInContext(code,context),walk=e=>e.hidden?[]:[e,...e.children.flatMap(walk)];
const report=fs.readFileSync(__dirname+'/../REPORT-v17d.md','utf8');
const expandedReport=fs.readFileSync(__dirname+'/../REPORT-v17e.md','utf8');
for(const value of Object.values(ui))assert.ok(report.includes(value),'Missing ui_text mapping: '+value);
// Only the existing structural tab name remains literal; UI labels come from the card.
const approved=new Set(['띠운세',...Object.values(ui),source.required_disclaimer,source.zodiac_basis.notice,...Object.values(source.zodiac_basis.states),annual.title,annual.preview_label,annual.intro,annual.period_note,annual.notice_once]);
const fill=(layout,values)=>layout.replace(/\{([^}]+)\}/g,(_,key)=>{assert.ok(Object.hasOwn(values,key),'Missing layout field: '+key);return values[key];});
for(const [branch,meta] of Object.entries(source.branches)){
 approved.add(meta.label);
 for(const layout of [fill(source.personality.layout,{label:meta.label,...source.personality.cards[branch]}),
                      fill(annual.layout,{year:'2027',label:meta.label,...annual.cards[branch]})])
  for(const line of layout.split('\n').filter(Boolean))approved.add(line.replace(/^### /,'').replace(/^\*\*|\*\*$/g,''));
}
const body=nodes.get('topic-body');
function audit(){
 const elements=['topic-body','topic-title','status','error-message','retry','reload'].flatMap(id=>walk(nodes.get(id)));
 const values=elements.filter(e=>e._text).map(e=>e._text).concat(elements.filter(e=>e.attrs['aria-label']).map(e=>e.attrs['aria-label']));
 for(const value of values){if(approved.has(value))continue;
  assert.ok(Object.values(data.catalog.cards).some(c=>value===c.nominal_birth_years.join(' · ')),'Non-card UI text: '+value);
 }
}
run('showZodiac(catalog)');audit();
assert.ok(body.textContent.includes(ui.empty));assert.equal(nodes.get('status').textContent,ui.select_hint);
for(const e of walk(body).filter(e=>e._text))assert.ok(report.split('## 부록 A')[1].split('## 부록 B')[0].includes(e._text),'Missing empty appendix text: '+e._text);
for(const branch of Object.keys(source.branches)){
 run(`catalog.selected=${JSON.stringify(branch)};showZodiac(catalog)`);audit();
 assert.ok(body.textContent.includes(annual.preview_label));
 const tables=walk(body).filter(e=>e.tagName==='table');assert.equal(tables.length,1);
 assert.deepEqual(walk(tables[0]).filter(e=>e.tagName==='th').map(e=>e.textContent),[ui.year_list_header]);
 assert.equal(tables[0].attrs['aria-label'],ui.year_list_header);
 assert.equal(walk(body).find(e=>e.attrs.role==='group').attrs['aria-label'],ui.select_hint);
 assert.deepEqual(walk(tables[0]).filter(e=>e.tagName==='td').map(e=>e.textContent),[data.catalog.cards[branch].nominal_birth_years.join(' · ')]);
 assert.equal(walk(tables[0]).filter(e=>e.tagName==='tr').length,2);
 const appendix=expandedReport.split('## '+source.branches[branch].label+' — 성격과 정미년')[1].split('\n## ')[0];
 // Check the preserved v17e appendix against v0.3.0; current UI is audited below.
 const prior=data.appendix_source;
 for(const section of [prior.personality,prior.yearly['2027']])
  assert.ok(appendix.includes(fill(section.layout,{year:'2027',label:prior.branches[branch].label,...section.cards[branch]})),'Missing historical appendix card: '+branch);
 for(const kind of ['personality','yearly'])for(const line of data.catalog.cards[branch][kind].split('\n').filter(Boolean))
  assert.ok(walk(body).some(e=>e._text===line.replace(/^### /,'').replace(/^\*\*|\*\*$/g,'')),'Missing rendered card text: '+branch+'/'+kind);
 for(const layout of [source.personality.layout,annual.layout])for(const heading of layout.split('\n').filter(line=>line.startsWith('**')))
  assert.ok(walk(body).some(e=>e.tagName==='h4'&&e.textContent===heading.slice(2,-2)),'Missing authored subheading: '+heading);
}
for(const message of Object.values(source.zodiac_basis.states)){context.catalog.message=message;context.catalog.selected=null;run('showZodiac(catalog)');audit();}
// The detector itself must reject a plausible sentence, including headings and status.
for(const id of ['topic-body','topic-title','status','error-message']){
 const target=nodes.get(id),old=target._text;target._text='카드 밖의 안내 문장이에요.';assert.throws(audit,/Non-card UI text/);target._text=old;
}
for(const value of ['띠 선택','띠 미선택','띠 직접 선택','띠 문장 로딩 중','띠 문장 연결 오류 · 로컬 서버 확인']){
 const previous=nodes.get('status').textContent;nodes.get('status').textContent=value;assert.throws(audit,/Non-card UI text/);nodes.get('status').textContent=previous;
}
const group=walk(body).find(e=>e.attrs.role==='group');group.attrs['aria-label']='임의 보조 라벨';assert.throws(audit,/Non-card UI text/);group.attrs['aria-label']=ui.select_hint;
// Reject author-only notes and even a sentence mistakenly placed in a heading.
context.catalog.preview_label='기준일과 무관한 고정 미리보기예요.';context.catalog.selected='wu';run('showZodiac(catalog)');assert.throws(audit,/Non-card UI text/);context.catalog.preview_label=annual.preview_label;
(async()=>{
 let finish;context.fetch=async()=>await new Promise(resolve=>finish=resolve);
 const loading=run('loadZodiac()');audit();finish({ok:true,json:async()=>context.catalog});await loading;audit();
 context.fetch=async()=>{throw new Error('PRIVATE_SENTINEL');};await run('loadZodiac()');audit();
 assert.equal(nodes.get('error-hint').hidden,true);
 assert.equal(nodes.get('error').hidden,false);
 assert.equal(nodes.get('error-message').textContent,ui.error);
 assert.equal(nodes.get('retry').textContent,ui.retry);assert.equal(nodes.get('reload').textContent,ui.reload);
 // Return to the existing main form without changing its hints/button copy.
 context.fetch=async()=>({ok:false,json:async()=>({error:'합성 공통 입력 오류'})});
 await nodes.get('birth-form').listeners.submit({preventDefault(){}});
 assert.equal(nodes.get('error-hint').hidden,false);
 for(const key of ['retry','reload'])assert.equal(nodes.get(key).textContent,html.match(new RegExp('id="'+key+'"[^>]*>([^<]+)'))[1]);
 console.log('PASS: ui_text-only UI / aria-label / all signs and states / both appendices / loading and error / old labels rejected / common screen restored');
})().catch(error=>{console.error(error);process.exitCode=1;});
