const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const B=JSON.parse(fs.readFileSync(__dirname+'/assets/bank.json','utf8')),html=fs.readFileSync(__dirname+'/ui/index.html','utf8');
let stored='{}',fail=false,praises=0,audioTests=0,audioTones=0,exported='',clock='2026-10-31T09:00:00Z';
const all=[],ids=new Map();
class Element{
 get value(){return this._value??'';}set value(v){this._value=String(v);}
 constructor(id=''){this.id=id;this.value='';this.children=[];this.listeners={};this.dataset={};this.style={};this.hidden=false;this.disabled=false;this.checked=false;this.textContent='';this.classList={toggle(){}};all.push(this);}
 append(...nodes){this.children.push(...nodes);}replaceChildren(...nodes){this.children=nodes;}
 addEventListener(k,fn){(this.listeners[k]??=[]).push(fn);}fire(k,e={}){for(const fn of this.listeners[k]||[])fn({target:this,...e});}
 click(){if(!this.disabled)this.fire('click');}focus(){}scrollIntoView(){}
}
for(const m of html.matchAll(/\bid="([^"]+)"/g))ids.set(m[1],new Element(m[1]));
const get=id=>{assert.ok(ids.has(id),'DOM id '+id);return ids.get(id);};
const pages=['today','library','check','records'].map(p=>{const n=new Element();n.dataset.page=p;return n;});
const presets=['高一','高二','高三'].map(p=>{const n=new Element();n.dataset.preset=p;return n;});
get('section-filter').value='all';get('stage-filter').value='all';get('status-filter').value='all';get('voice-mode').value='recall';get('quiz-area').hidden=false;
class FakeDate extends Date{constructor(...args){super(...(args.length?args:[clock]));}static now(){return new Date(clock).getTime();}}
const context={console,Intl,Date:FakeDate,Math,TextEncoder,setInterval(){},setTimeout(){},clearTimeout(){},scrollTo(){},confirm:()=>true,
 document:{hidden:false,getElementById:get,createElement:()=>new Element(),createTextNode:s=>new Element(),querySelectorAll:s=>s==='[data-page]'?pages:s==='[data-preset]'?presets:s==='[data-day]'?all.filter(e=>e.dataset.day!==undefined):[],addEventListener(){}},
 EnglishNative:{readState:()=>stored,saveState:s=>{if(fail)return false;stored=s;return true;},ready(){context.NativeEvent('model',{state:'ready',message:'Mock model ready'});},playWords(){},testTone(){audioTones++;context.NativeEvent('audio',{state:'playing',message:'提示音测试'});},testAudio(){audioTests++;context.NativeEvent('audio',{state:'playing',message:'英语测试：exchange · 媒体音量 5 / 15'});},stopAudio(){},startRecording(id){context.NativeEvent('started',{id});},stopRecording(){},praise(){praises++;},playLast(){},deleteAudio(){},setReminder(){},exportBackup:s=>exported=s,importBackup(){}}};
context.window=context;vm.createContext(context);vm.runInContext('const BANK='+JSON.stringify(B),context);vm.runInContext(fs.readFileSync(__dirname+'/ui/engine.js','utf8'),context);vm.runInContext(fs.readFileSync(__dirname+'/ui/app.js','utf8'),context);const run=s=>vm.runInContext(s,context),snapshot=()=>JSON.parse(stored);
assert.equal(snapshot().plans['2026-10-31'].new.length,15);
pages[2].click();assert.ok(run('quiz.ids.length')>0);assert.ok(get('quiz-prompt').textContent.length);
const first=run('byId.get(quiz.ids[quiz.index]).word');get('quiz-answer').value=first;get('submit-answer').click();assert.equal(run('quiz.correct'),1);get('submit-answer').click();assert.equal(run('quiz.correct'),1);assert.ok(run('state.progress[quiz.ids[0]].lastPassed'));
get('quiz-next').click();const second=run('byId.get(quiz.ids[quiz.index]).word');get('show-answer').click();get('quiz-answer').value=second;get('submit-answer').click();assert.equal(run('state.progress[quiz.ids[quiz.index]].lastPassed'),false);
get('check-listen').click();assert.equal(run('quiz.answered'),false);assert.equal(get('quiz-audio').hidden,false);assert.equal(get('quiz-prompt').textContent,'先听本词发音，再独立写出英文。');
// Opening a card marks it as viewed without awarding test progress.
const enable=B.items.find(w=>w.word==='enable').id;run('openStudy(["'+enable+'"],0,"library")');assert.ok(snapshot().viewed[enable]);const beforeStudy=snapshot().progress[enable];get('my-note').value='enable sb to do sth';get('my-note').fire('input');assert.equal(snapshot().notes[enable],'enable sb to do sth');assert.deepEqual(snapshot().progress[enable],beforeStudy);
get('study-voice').click();assert.equal(get('voice-area').hidden,false);assert.ok(run('voiceTargets.length')<=20);
get('voice-start').click();assert.equal(get('voice-mode').disabled,true);const aid=run('activeVoice.id'),words=run('activeVoice.targets.map(id=>byId.get(id).word).join(" ")');context.NativeEvent('processing',{id:aid,message:'本地识别'});context.NativeEvent('finished',{id:aid,text:words,seconds:'20'});assert.equal(get('voice-result').hidden,false);assert.ok(snapshot().voiceHistory[0].result.pass);assert.equal(praises,1);
const afterVoice=JSON.stringify(snapshot().progress),historyCount=snapshot().history.length;context.NativeEvent('finished',{id:aid,text:words,seconds:'20'});assert.equal(snapshot().history.length,historyCount);
get('corrected-text').value='wrong';get('regrade').click();assert.equal(JSON.stringify(snapshot().progress),afterVoice);assert.equal(snapshot().voiceHistory[0].reviewed,'wrong');
get('voice-mode').value='reading';get('voice-mode').fire('change');get('voice-start').click();context.NativeEvent('finished',{id:run('activeVoice.id'),text:words,seconds:'20'});assert.equal(JSON.stringify(snapshot().progress),afterVoice);
get('voice-mode').value='recall';get('voice-mode').fire('change');get('voice-start').click();const emptyId=run('activeVoice.id');context.NativeEvent('finished',{id:emptyId,text:'',seconds:'2'});assert.equal(snapshot().voiceHistory[0].result.pass,false);assert.equal(JSON.stringify(snapshot().progress),afterVoice);
get('voice-start').click();const count=snapshot().voiceHistory.length;context.NativeEvent('interrupted',{id:run('activeVoice.id'),text:'enable'});assert.equal(snapshot().voiceHistory.length,count);
pages[3].click();const frozen=JSON.stringify(snapshot().plans['2026-10-31'].new);get('new-quota').value='25';get('save-settings').click();assert.equal(snapshot().settings.newQuota,25);assert.equal(JSON.stringify(snapshot().plans['2026-10-31'].new),frozen);
get('export').click();const backup=JSON.parse(exported);assert.equal(backup.format,'cn.study.english.qingfeng');const previous=stored;context.NativeEvent('backup',{raw:'{"format":"wrong"}'});assert.equal(stored,previous);
backup.data.settings.newQuota=10;context.NativeEvent('backup',{raw:JSON.stringify(backup)});assert.equal(snapshot().settings.newQuota,10);fail=true;backup.data.settings.newQuota=20;context.NativeEvent('backup',{raw:JSON.stringify(backup)});assert.equal(run('state.settings.newQuota'),10);fail=false;
console.log('PASS: real UI logic with native-contract mocks; initial check route, independent spelling/peek distinction, mode switching, notes/view-only tracking, voice recall vs reading, duplicate finish protection, corrected/empty/interrupted voice not inflating progress, frozen daily plan, backup export/import and failed-save rollback.');

// Textbook controls really choose the intended chapter and group.
pages[1].click();get('textbook-book').value='o2';get('textbook-book').fire('change');assert.equal(get('textbook-unit').children.length,6);get('textbook-unit').value='o2-u3';get('textbook-unit').fire('change');assert.equal(get('textbook-directory').children.length,1);const unitCard=get('textbook-directory').children[0];const groupButtons=unitCard.children.find(c=>c.className==='list-groups');
// The DOM mock stores className directly, as the UI's node helper does.
assert.ok(groupButtons);groupButtons.children[0].click();assert.equal(run('state.selectedGroup'),'o2-u3-g1');assert.match(get('group-title').textContent,/选择性必修第二册.*Unit 3/);get('study-voice').click();assert.equal(run('voiceTargets[0]'),B.items.find(w=>w.word==='cuisine').id);
get('back-study').click();const chooseStart=get('textbook-directory').children[0].children.find(c=>String(c.textContent).startsWith('从本单元'));assert.ok(chooseStart);chooseStart.click();assert.equal(snapshot().settings.textbookStart,'o2-u3');assert.equal(snapshot().settings.scope,'pep');assert.equal(JSON.stringify(snapshot().plans['2026-10-31'].new),frozen);
pages[3].click();assert.equal(get('plan-book').value,'o2');assert.equal(get('plan-unit').value,'o2-u3');get('plan-book').value='o4';get('plan-book').fire('change');assert.equal(get('plan-unit').value,'o4-u1');get('plan-unit').value='o4-u5';get('save-settings').click();assert.equal(snapshot().settings.textbookStart,'o4-u5');
console.log('PASS: textbook book/unit selectors, real group-to-voice routing, choose-start action, settings chapter changes and same-day quota preservation.');

const audioProgress=JSON.stringify(snapshot().progress),audioPlan=JSON.stringify(snapshot().plans);get('test-audio').click();assert.equal(audioTests,1);assert.match(get('audio-status').textContent,/exchange/);assert.equal(JSON.stringify(snapshot().progress),audioProgress);assert.equal(JSON.stringify(snapshot().plans),audioPlan);context.NativeEvent('audio',{state:'error',message:'音频输出失败（A_WRITE/-6）'});assert.match(get('word-audio-status').textContent,/A_WRITE/);assert.match(get('quiz-audio-status').textContent,/A_WRITE/);assert.match(get('toast').textContent,/A_WRITE/);assert.equal(JSON.stringify(snapshot().progress),audioProgress);console.log('PASS: native audio-test action and persistent error codes; diagnostics do not change learning data.');

get('test-tone').click();assert.equal(audioTones,1);assert.match(get('audio-status').textContent,/提示音/);assert.equal(JSON.stringify(snapshot().progress),audioProgress);console.log('PASS: independent no-file tone action preserves progress.');
