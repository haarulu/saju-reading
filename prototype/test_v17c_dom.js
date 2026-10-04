// Check actual rendered text against visible card fields, never the whole JSON.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Element {
 constructor(tag){this.tagName=tag;this.children=[];this.attrs={};this.hidden=false;this.value='';this.checked=false;this.listeners={};this._text='';}
 append(e){this.children.push(e);} replaceChildren(){this.children=[];this._text='';}
 set textContent(v){this._text=String(v);this.children=[];} get textContent(){return this._text+this.children.map(e=>e.textContent).join('');}
 setAttribute(k,v){this.attrs[k]=v;} removeAttribute(k){delete this.attrs[k];} addEventListener(k,fn){this.listeners[k]=fn;} focus(){} reset(){}
}
const html=fs.readFileSync(__dirname+'/local_web.html','utf8');
const nodes=new Map([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element('div')]));
const context=vm.createContext({document:{getElementById:id=>nodes.get(id),createElement:tag=>new Element(tag)},window:{addEventListener(){}},location:{reload(){}},AbortController});
const data=JSON.parse(fs.readFileSync(0,'utf8')),source=data.source,annual=source.yearly['2027'];context.catalog=data.catalog;
vm.runInContext(html.match(/<script nonce="__TOKEN__">([\s\S]*?)<\/script>/)[1],context);
const run=code=>vm.runInContext(code,context),walk=e=>e.hidden?[]:[e,...e.children.flatMap(walk)];
const labels=['띠운세','띠 선택','성격','이 띠로 시작하는 해','띠 미선택','띠 직접 선택','띠 문장 로딩 중','띠 문장 연결 오류 · 로컬 서버 확인','다시 시도','화면 새로 열기'];
const report=fs.readFileSync(__dirname+'/../REPORT-v17c.md','utf8');
for(const label of labels)assert.ok(report.includes('|'+label+'|'),'Undocumented implementation label: '+label);
const approved=new Set([...labels,source.required_disclaimer,source.zodiac_basis.notice,...Object.values(source.zodiac_basis.states),annual.title,annual.preview_label,annual.intro,annual.period_note,annual.notice_once]);
for(const [branch,meta] of Object.entries(source.branches)){
 approved.add(meta.label);
 for(const layout of [source.personality.layout.replace('{label}',meta.label).replace('{traits}',source.personality.cards[branch].traits).replace('{care}',source.personality.cards[branch].care),
                      annual.layout.replace('{year}','2027').replace('{label}',meta.label).replace('{headline}',annual.cards[branch].headline).replace('{text}',annual.cards[branch].text).replace('{practice}',annual.cards[branch].practice)])
  for(const line of layout.split('\n').filter(Boolean))approved.add(line.replace(/^### /,'').replace(/^\*\*|\*\*$/g,''));
}
const body=nodes.get('topic-body');
function audit(){
 const values=['topic-body','topic-title','status','error-message'].flatMap(id=>walk(nodes.get(id))).filter(e=>e._text).map(e=>e._text);
 for(const value of values){if(approved.has(value))continue;
  assert.ok(Object.values(data.catalog.cards).some(c=>value===c.nominal_birth_years.join(' · ')),'Non-card UI text: '+value);
 }
}
run('showZodiac(catalog)');audit();
for(const branch of Object.keys(source.branches)){
 run(`catalog.selected=${JSON.stringify(branch)};showZodiac(catalog)`);audit();
 assert.ok(body.textContent.includes(annual.preview_label));
 const tables=walk(body).filter(e=>e.tagName==='table');assert.equal(tables.length,1);
 assert.deepEqual(walk(tables[0]).filter(e=>e.tagName==='th').map(e=>e.textContent),['이 띠로 시작하는 해']);
 assert.deepEqual(walk(tables[0]).filter(e=>e.tagName==='td').map(e=>e.textContent),[data.catalog.cards[branch].nominal_birth_years.join(' · ')]);
 assert.equal(walk(tables[0]).filter(e=>e.tagName==='tr').length,2);
 if(branch==='wu')for(const e of walk(body).filter(e=>e._text))assert.ok(report.split('## 부록')[1].includes(e._text),'Missing appendix text: '+e._text);
}
for(const message of Object.values(source.zodiac_basis.states)){context.catalog.message=message;context.catalog.selected=null;run('showZodiac(catalog)');audit();}
// The detector itself must reject a plausible sentence, including headings and status.
for(const id of ['topic-body','topic-title','status','error-message']){
 const target=nodes.get(id),old=target._text;target._text='카드 밖의 안내 문장이에요.';assert.throws(audit,/Non-card UI text/);target._text=old;
}
// Reject author-only notes and even a sentence mistakenly placed in a heading.
context.catalog.preview_label='기준일과 무관한 고정 미리보기예요.';context.catalog.selected='wu';run('showZodiac(catalog)');assert.throws(audit,/Non-card UI text/);context.catalog.preview_label=annual.preview_label;
(async()=>{
 let finish;context.fetch=async()=>await new Promise(resolve=>finish=resolve);
 const loading=run('loadZodiac()');audit();finish({ok:true,json:async()=>context.catalog});await loading;audit();
 context.fetch=async()=>{throw new Error('PRIVATE_SENTINEL');};await run('loadZodiac()');audit();
 assert.equal(nodes.get('error-hint').hidden,true);
 assert.equal(nodes.get('error').hidden,false);
 console.log('PASS: exact card sentences / all 12 signs / three state notices / one-line years / loading and error / injected sentence rejection');
})().catch(error=>{console.error(error);process.exitCode=1;});
