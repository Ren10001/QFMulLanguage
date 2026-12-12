const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/语文每日一练-PC.html','utf8');
const scripts=[...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
for(const script of scripts)new vm.Script(script);
assert.equal((html.match(/<script\b[^>]*\bsrc=/g)||[]).length,0);
assert.ok(html.includes('不会自动跨设备同步'));
assert.ok(!html.includes('保存在本应用内'));
let saved='', blob, confirms=true, downloads=0;
const ids=new Map();
class Element{
 constructor(id=''){this.id=id;this.children=[];this.listeners={};this.dataset={};this.style={};this.value='';this.hidden=false;}
 append(...items){this.children.push(...items);}
 replaceChildren(...items){this.children=items;}
 setAttribute(){} focus(){} select(){} remove(){}
 cloneNode(){return new Element(this.id);}
 replaceWith(el){ids.set(this.id,el);}
 addEventListener(event,fn){(this.listeners[event]??=[]).push(fn);}
 async fire(event){for(const fn of this.listeners[event]||[])await fn({target:this,preventDefault(){}});}
 click(){if(this.download)downloads++;return this.fire('click');}
}
for(const m of html.matchAll(/\bid="([^"]+)"/g))ids.set(m[1],new Element(m[1]));
const get=id=>{assert.ok(ids.has(id),'DOM id: '+id);return ids.get(id);};
const tabs=['today','week','plan','review'].map(id=>{const e=get('tab-'+id);e.dataset.tab=id;return e;});
const reviews=['errors','redo','transfer','timing'].map(id=>{const e=new Element();e.dataset.review=id;return e;});
const body=new Element();
const context={console,Intl,Date,TextEncoder,Blob,URL:{createObjectURL:b=>{blob=b;return 'blob:test';},revokeObjectURL(){}},
 document:{body,getElementById:get,createElement:()=>new Element(),querySelectorAll:s=>s==='[data-tab]'?tabs:s==='[data-review]'?reviews:[],addEventListener(){}},
 localStorage:{getItem:()=>saved,setItem:(k,v)=>{saved=v;}},navigator:{},confirm:()=>confirms,setTimeout(){},setInterval(){}};
context.window=context;vm.createContext(context);
vm.runInContext(fs.readFileSync(__dirname+'/../android-app/diagnostic/engine.js','utf8'),context);
vm.runInContext(scripts.find(s=>s.includes("const KEY = 'cq-chinese-study-v1'")),context);
vm.runInContext(fs.readFileSync(__dirname+'/pc-backup.js','utf8'),context);
const run=s=>vm.runInContext(s,context);
(async()=>{
 get('daily-note').value='电脑与手机接续学习';await get('daily-note').fire('input');
 assert.ok(saved.includes('电脑与手机接续学习'));
 await get('download').click();assert.equal(downloads,1);
 const exported=JSON.parse(await blob.text());
 assert.equal(exported.format,'cn.study.yuwen.daily');assert.equal(exported.version,1);
 assert.ok(JSON.stringify(exported.data).includes('电脑与手机接续学习'));
 assert.equal(get('restore').hidden,false);
 const input=body.children.find(e=>e.type==='file');
 async function choose(raw,size=Buffer.byteLength(raw)){input.files=[{size,text:async()=>raw}];await input.fire('change');}
 const original=saved;
 await choose('{broken');assert.equal(saved,original);assert.match(get('export-status').textContent,/未恢复/);
 await choose(JSON.stringify({format:'wrong',data:{}}));assert.equal(saved,original);
 await choose('{}',2*1024*1024+1);assert.equal(saved,original);
 const changed=JSON.parse(JSON.stringify(exported));changed.data.focus.basic='情境默写';
 confirms=false;await choose(JSON.stringify(changed));assert.equal(saved,original);assert.match(get('export-status').textContent,/已取消/);
 confirms=true;await choose(JSON.stringify(changed));assert.equal(JSON.parse(saved).focus.basic,'情境默写');assert.equal(get('basic-focus').value,'情境默写');
 changed.data.diagnostic=context.DiagnosticEngine.initial();changed.data.diagnostic.units.b1u1='learned';
 await choose(JSON.stringify(changed));assert.equal(JSON.parse(saved).diagnostic.units.b1u1,'learned');
 assert.equal(run('data.focus.basic'),'情境默写');
 console.log('PASS: PC inline JavaScript syntax, self-contained file, browser storage, single JSON download, Android-compatible schema, valid restore, cancelled restore, invalid JSON/schema and oversize rejection.');
})().catch(e=>{console.error(e);process.exitCode=1;});
