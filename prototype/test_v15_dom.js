// Dependency-free DOM unit check of the actual page script; synthetic JSON only.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Element {
  constructor(tag){this.tagName=tag;this.children=[];this.attrs={};this.hidden=false;this.value='';this.checked=false;this.listeners={};this._text='';}
  append(e){this.children.push(e);}
  replaceChildren(){this.children=[];this._text='';}
  set textContent(value){this._text=String(value);this.children=[];}
  get textContent(){return this._text+this.children.map(e=>e.textContent).join('');}
  setAttribute(k,v){this.attrs[k]=v;}
  removeAttribute(k){delete this.attrs[k];}
  addEventListener(k,fn){this.listeners[k]=fn;}
  focus(){this.focused=true;}
}
const html=fs.readFileSync(__dirname+'/local_web.html','utf8');
const nodes=new Map([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element('div')]));
const document={getElementById:id=>nodes.get(id),createElement:tag=>new Element(tag)};
const context=vm.createContext({document,window:{addEventListener(){}},location:{reload(){}},AbortController});
const zodiacUi=JSON.parse(fs.readFileSync(__dirname+'/../cards/zodiac-cards-draft-v0.1.json','utf8')).ui_text;
const menu=JSON.parse(fs.readFileSync(__dirname+'/../cards/menu-cards-draft-v0.1.json','utf8'));
vm.runInContext(html.match(/<script nonce="__TOKEN__">([\s\S]*?)<\/script>/)[1].replace('__ZODIAC_UI__',JSON.stringify(zodiacUi)).replace('__MENU_UI__',JSON.stringify(menu)).replace('__MANSE_UI__',fs.readFileSync(__dirname+'/../cards/manse-cards-draft-v0.1.json','utf8')),context);
context.synthetic=JSON.parse(fs.readFileSync(0,'utf8'));
vm.runInContext('show(synthetic); activate(sections.length-1,true);',context);
const report=context.synthetic.report,body=nodes.get('topic-body');
const walk=e=>[e,...e.children.flatMap(walk)];
assert.equal(nodes.get('tabs').children.at(-1).textContent,'리포트');
assert.equal(nodes.get('tabs').children.at(-1).attrs['aria-selected'],'true');
assert.equal(nodes.get('disclaimer').hidden,true);
assert.equal(walk(body).filter(e=>e.tagName==='section').length,5);
for(const chapter of report.chapters){assert.ok(body.textContent.includes(chapter.title));for(const item of chapter.items){assert.ok(body.textContent.includes(item.label));}}
const daeun=report.chapters.flatMap(c=>c.items).find(i=>i.id==='daeun_all');
const tables=walk(body).filter(e=>e.tagName==='table');
assert.equal(tables.length,2);
assert.deepEqual(walk(tables[0]).filter(e=>e.tagName==='th').map(e=>e.textContent),['기둥','간지','기운']);
assert.deepEqual(walk(tables[1]).filter(e=>e.tagName==='th').map(e=>e.textContent),['순서','간지','시작하는 때','테마','현재']);
for(const [table,count] of [[tables[0],3],[tables[1],5]]){
  for(const row of walk(table).filter(e=>e.tagName==='tr'))assert.equal(row.children.length,count);
}
assert.ok(!body.textContent.includes('나이 범위'));
assert.ok(!body.textContent.includes('종료 연도'));
assert.equal(walk(tables[1]).filter(e=>e.tagName==='tr').length,daeun.rows.length+1);
const dataRows=walk(tables[1]).filter(e=>e.tagName==='tr').slice(1);
dataRows.forEach((row,i)=>assert.equal(row.children[2].textContent,daeun.rows[i].start_time));
assert.ok(!body.textContent.includes('undefined'));
assert.equal(body.textContent.split(report.disclaimer).length-1,1);
vm.runInContext('activate(0);',context);
assert.equal(nodes.get('disclaimer').hidden,false);
assert.equal(nodes.get('topic-body').textContent,'합성 주제 본문');
context.synthetic.sections[0].body='**한 줄로:** 합성 결론 <script>\n\n혼자라면 합성 문장. 만나는 사람이 있다면 합성 문장.';
vm.runInContext('show(synthetic); activate(0);',context);
assert.equal(walk(body).find(e=>e.tagName==='strong').textContent,'한 줄로:');
assert.ok(body.textContent.includes('합성 결론 <script>'));
assert.ok(body.textContent.includes('혼자라면 합성 문장. 만나는 사람이 있다면 합성 문장.'));
assert.ok(!body.textContent.includes('**'));
assert.equal(walk(body).filter(e=>e.tagName==='script').length,0);
context.synthetic.report={...report,status:'abstain',body:'합성 보류',chapters:[]};
vm.runInContext('show(synthetic); activate(sections.length-1);',context);
assert.equal(nodes.get('topic-body').textContent,'합성 보류'+report.disclaimer);
vm.runInContext('clearResults();',context);
assert.equal(nodes.get('topic-body').textContent,'');
assert.equal(nodes.get('tabs').children.length,0);
assert.equal(nodes.get('results').hidden,true);
console.log('PASS: report tab, chapter/item headings, complete tables, one disclaimer, switching, abstention, clearing');
