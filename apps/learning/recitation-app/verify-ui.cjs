const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/assets/index.html','utf8'),bank=JSON.parse(fs.readFileSync(__dirname+'/assets/bank.json','utf8'));
let persisted='{}',praises=0,starts=0,stops=0,failSave=false;
const ids=new Map();
class Element{
 get value(){return this._value??'';}set value(v){this._value=String(v);}
 constructor(id=''){this.id=id;this.value='';this.listeners={};this.children=[];this.dataset={};this.style={};this.checked=false;this.disabled=false;this.hidden=false;this.open=false;this.classList={toggle(){}};}
 append(...x){this.children.push(...x);}replaceChildren(...x){this.children=x;}
 addEventListener(k,fn){(this.listeners[k]??=[]).push(fn);}fire(k){for(const fn of this.listeners[k]||[])fn({target:this});}
 click(){if(!this.disabled)this.fire('click');}focus(){}getBoundingClientRect(){return {top:100};}
}
for(const m of html.matchAll(/\bid="([^"]+)"/g))ids.set(m[1],new Element(m[1]));
const get=id=>{assert.ok(ids.has(id),'DOM '+id);return ids.get(id);};
const pages=['practice','library','history'].map(p=>{const el=new Element();el.dataset.page=p;return el;});
const ctx={console,Date,Math,Intl,TextEncoder,setTimeout(){},clearTimeout(){},confirm:()=>true,scrollTo(){},scrollY:0,
 document:{getElementById:get,createElement:()=>new Element(),createDocumentFragment:()=>new Element(),querySelectorAll:s=>s==='[data-page]'?pages:[],body:new Element()},
 ReciteNative:{readState:()=>persisted,saveState:raw=>{if(failSave)return false;persisted=raw;return true;},ready(){ctx.NativeEvent('model',{state:'ready',message:'Test model ready'});},startRecording(id){starts++;ctx.NativeEvent('started',{id});},stopRecording(){stops++;},praise(){praises++;},playLast(){},deleteAudio(){},exportBackup(){},importBackup(){}}};
ctx.window=ctx;vm.createContext(ctx);vm.runInContext('const BANK='+JSON.stringify(bank),ctx);
vm.runInContext(fs.readFileSync(__dirname+'/ui/engine.js','utf8'),ctx);vm.runInContext(fs.readFileSync(__dirname+'/ui/app.js','utf8'),ctx);
const run=s=>vm.runInContext(s,ctx);
assert.equal(get('start').disabled,true);
get('reference-editor').value='一二三四五六七八九十一二三四五六七八九十';get('reference-editor').fire('input');get('range-label').value='测试范围20字';get('save-range').click();get('confirmed').checked=true;get('confirmed').fire('change');
assert.equal(get('start').disabled,false);get('start').click();assert.equal(starts,1);assert.equal(get('threshold').disabled,true);assert.equal(get('range-details').open,false);
const firstId=run('active.id');get('stop').click();assert.equal(stops,1);
ctx.NativeEvent('processing',{id:firstId,message:'本地识别中'});assert.equal(get('record-phase').textContent,'本地识别中 · 录音已停止');
ctx.NativeEvent('finished',{id:firstId,text:'甲二三四五六七八九十一二三四五六七八九十',seconds:'10',limit:'false'});
assert.equal(get('result-card').hidden,false);assert.equal(praises,1);let state=JSON.parse(persisted);assert.equal(state.history.length,1);assert.equal(state.history[0].result.rate,5);assert.equal(state.history[0].result.pass,true);assert.equal(state.history[0].kind,'voice');
get('corrected-text').value='甲乙三四五六七八九十一二三四五六七八九十';get('regrade').click();state=JSON.parse(persisted);assert.equal(state.history.length,1);assert.equal(state.history[0].kind,'reviewed');assert.equal(state.history[0].result.pass,false);assert.equal(state.history[0].originalResult.pass,true);assert.equal(praises,1);
// Edited scope immediately invalidates confirmation and survives re-render/settings updates.
get('reference-editor').value='一二三四五';get('reference-editor').fire('input');assert.equal(get('start').disabled,true);get('threshold').value='10';get('threshold').fire('change');assert.equal(get('start').disabled,true);
get('save-range').click();get('confirmed').checked=true;get('confirmed').fire('change');get('start').click();const secondId=run('active.id');ctx.NativeEvent('finished',{id:secondId,text:'',seconds:'3',limit:'false'});assert.equal(JSON.parse(persisted).history[0].result.pass,false);assert.equal(praises,1);
get('start').click();const thirdId=run('active.id'),before=JSON.parse(persisted).history.length;ctx.NativeEvent('interrupted',{id:thirdId,text:'一二'});assert.equal(JSON.parse(persisted).history.length,before);assert.equal(get('correction').hidden,true);
get('start').click();ctx.NativeEvent('error',{id:run('active.id'),message:'麦克风权限未开启'});assert.equal(get('start').disabled,false);assert.equal(get('threshold').disabled,false);
const previous=persisted;ctx.NativeEvent('backup',{raw:JSON.stringify({format:'wrong',data:{}})});assert.equal(persisted,previous);
let backup={format:'cn.study.yuwen.recitation',version:1,data:JSON.parse(persisted)};backup.data.settings.threshold=3;ctx.NativeEvent('backup',{raw:JSON.stringify(backup)});assert.equal(JSON.parse(persisted).settings.threshold,3);
backup.data.settings.threshold=7;failSave=true;ctx.NativeEvent('backup',{raw:JSON.stringify(backup)});assert.equal(JSON.parse(persisted).settings.threshold,3);assert.equal(run('state.settings.threshold'),3);failSave=false;
console.log('PASS: actual UI script with native-contract mocks; scope confirmation/edit invalidation; capture/recognition states; frozen criteria; exact 5% pass and praise; reviewed versus original results; no duplicate attempts; blank voice fails; interruption is ungraded; permission-error recovery; valid/invalid/failed-save backup restoration.');
