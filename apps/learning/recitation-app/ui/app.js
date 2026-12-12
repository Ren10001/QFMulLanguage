'use strict';
const E=RecitationEngine,B=BANK,$=id=>document.getElementById(id),native=typeof ReciteNative!=='undefined',ids=B.items.map(x=>x.id);
let state,saveFailed=false;
try{const raw=native?ReciteNative.readState():localStorage.getItem('cq-recitation-check-v1');state=raw&&raw!=='{}'?E.validate(JSON.parse(raw),ids):E.initial();}catch{state=E.initial();saveFailed=true;}
let modelReady=false,recording=false,starting=false,active=null,currentResult=null,toastTimer;
const item=()=>B.items.find(x=>x.id===state.selected),range=()=>state.ranges[state.selected]||{text:item().text,label:'原名单指定范围 · 待核对',confirmed:false};
function save(){try{const raw=JSON.stringify(state);if(new TextEncoder().encode(raw).length>5*1024*1024)throw Error();if(native){if(!ReciteNative.saveState(raw))throw Error();}else localStorage.setItem('cq-recitation-check-v1',raw);saveFailed=false;}catch{saveFailed=true;}$('storage-error').hidden=!saveFailed;}
function toast(message){$('toast').textContent=message;$('toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,5500);}
function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function page(name){if(recording||starting){toast('请先结束本次录音。');return;}for(const p of ['practice','library','history'])$(p).hidden=p!==name;for(const b of document.querySelectorAll('[data-page]'))b.classList.toggle('active',b.dataset.page===name);if(name==='library')renderLibrary();if(name==='history')renderHistory();window.scrollTo(0,0);}
for(const b of document.querySelectorAll('[data-page]'))b.addEventListener('click',()=>page(b.dataset.page));
function renderSelection(){
 const i=item(),r=range();$('selected-title').textContent=i.title;$('selected-meta').textContent='原编号 '+i.userNumbers.join(' / ')+' · '+i.author+' · '+i.location;
 $('original-range').textContent=i.userRanges.map((s,n)=>'第'+i.userNumbers[n]+'条：'+s).join('；');
 $('range-warning').hidden=!i.rangeNote&&!i.rangeUnspecified;$('range-warning').textContent=(i.rangeNote||'')+(i.rangeUnspecified?' 原名单没有具体起止。请展开下方原文，删去不要求背的部分、保存范围，再确认。':'');
 $('reference-editor').value=r.text;$('range-label').value=r.label;$('confirmed').checked=r.confirmed;$('word-count').textContent=E.chars(r.text).length+'字';$('source-note').textContent=i.sourceNote;$('source-url').textContent='原文参考：'+i.source;
 $('range-details').open=!r.confirmed;updateStart();
}
function updateStart(){const ready=modelReady&&!recording&&!starting&&range().confirmed;$('start').disabled=!ready;$('start').textContent=!native?'安卓安装版支持离线语音检查':!modelReady?'等待离线模型就绪…':!range().confirmed?'请先确认本次背诵范围':'开始背诵';}
function select(id){if(recording||starting)return;state.selected=id;active=null;currentResult=null;save();$('transcript-card').hidden=true;$('result-card').hidden=true;$('record-status').textContent='按确认后的范围背诵，背完点结束。';renderSelection();page('practice');}
$('choose').addEventListener('click',()=>page('library'));
$('search').addEventListener('input',renderLibrary);
function renderLibrary(){const query=$('search').value.trim().toLowerCase(),list=$('library-list');list.replaceChildren();let count=0;for(const i of B.items){if(query&&!((i.title+i.author+i.userNumbers.join(' ')).toLowerCase().includes(query)))continue;count++;const b=el('button',undefined,'lesson');b.append(el('span','原编号 '+i.userNumbers.join(' / '),'number'),el('b',i.title),el('small',i.author+' · '+i.location));b.addEventListener('click',()=>select(i.id));list.append(b);}if(!count)list.append(el('p','没有找到该篇目。','muted'));}
for(const row of B.rows){const d=el('div',undefined,'original-row');d.append(el('b',row.number+'. '+row.title),el('div',row.range));$('original-list').append(d);}
$('bank-notice').textContent=B.notice;
$('save-range').addEventListener('click',()=>{
 const text=$('reference-editor').value.trim(),label=$('range-label').value.trim()||'自定义范围';const n=E.chars(text).length;
 if(n<1||n>4000){toast('本次范围须为1—4000字，长文可分段检查。');return;}
 state.ranges[state.selected]={text,label,confirmed:false};save();renderSelection();toast('范围已保存，请按课本核对并勾选确认。');
});
$('reset-range').addEventListener('click',()=>{if(!confirm('恢复内置参考将替换本篇自定义范围，历史成绩仍保留原范围。继续？'))return;delete state.ranges[state.selected];save();renderSelection();});
$('confirmed').addEventListener('change',()=>{
 if($('reference-editor').value.trim()!==range().text||$('range-label').value!==range().label){$('confirmed').checked=false;toast('原文或范围备注已改动，请先保存本次范围。');return;}
 if(item().rangeUnspecified&&!state.ranges[state.selected]){$('confirmed').checked=false;toast('《苏武传》原名单没有起止。请先保存老师要求的本次范围。');return;}
 state.ranges[state.selected]={...range(),confirmed:$('confirmed').checked};save();updateStart();
});
for(const field of ['reference-editor','range-label'])$(field).addEventListener('input',()=>{if(range().confirmed){state.ranges[state.selected]={...range(),confirmed:false};save();}$('confirmed').checked=false;$('start').disabled=true;$('word-count').textContent=E.chars($('reference-editor').value).length+'字';});
function settings(){
 const raw=$('threshold').value,threshold=Number(raw);if(raw.trim()===''||!Number.isFinite(threshold)||threshold<0||threshold>30){toast('允许错误率请输入0—30之间的数字。');$('threshold').value=state.settings.threshold;return false;}
 state.settings={threshold,mode:$('compare-mode').value,voice:$('voice-praise').checked};save();$('threshold-pill').textContent='≤'+threshold+'%通过';$('sound-warning').hidden=state.settings.mode!=='sound';return true;
}
for(const f of ['threshold','compare-mode','voice-praise'])$(f).addEventListener('change',settings);
function busy(value){recording=value;document.body.classList.toggle('recording-now',value);$('start').hidden=value;$('stop').hidden=!value;$('recording-indicator').hidden=!value;for(const id of ['choose','reference-editor','range-label','save-range','reset-range','confirmed','threshold','compare-mode','voice-praise'])$(id).disabled=value;$('correction').hidden=true;updateStart();}
$('start').addEventListener('click',()=>{
 if(!native||!modelReady||recording||starting)return;if(!settings()||!range().confirmed)return;
 if($('reference-editor').value.trim()!==range().text){toast('请先保存修改后的范围并重新确认。');return;}
 active={id:Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,8),itemId:state.selected,title:item().title,reference:range().text,label:range().label,threshold:state.settings.threshold,mode:state.settings.mode,voice:state.settings.voice,raw:'',transcript:'',date:new Date().toISOString(),kind:'voice',seconds:0};
 currentResult=null;starting=true;busy(true);$('stop').disabled=true;$('record-phase').textContent='正在听你背诵';$('elapsed').textContent='00:00';$('level').value=0;$('range-details').open=false;$('transcript-card').hidden=false;$('result-card').hidden=true;$('audio-actions').hidden=true;$('live-transcript').textContent='';$('partial').textContent='';$('record-status').textContent='正在打开麦克风，请允许录音权限…';$('transcript-source').textContent='离线语音识别';
 ReciteNative.startRecording(active.id);
});
$('stop').addEventListener('click',()=>{if(!recording||starting)return;$('stop').disabled=true;$('stop').textContent='正在收尾识别…';$('record-status').textContent='正在收尾识别，请稍候。';ReciteNative.stopRecording();});
function summary(g){const{operations,...rest}=g;return rest;}
function gradeActive(reviewed=false){
 if(!active)return;try{
 const g=E.grade(active.reference,active.transcript,active.threshold,active.mode,B.sounds);active.kind=reviewed?'reviewed':'voice';active.result=summary(g);
 if(!active.originalResult)active.originalResult=summary(E.grade(active.reference,active.raw,active.threshold,active.mode,B.sounds));
 const index=state.history.findIndex(r=>r.id===active.id);const snapshot=JSON.parse(JSON.stringify(active));if(index>=0)state.history[index]=snapshot;else state.history.unshift(snapshot);state.history=state.history.slice(0,300);save();currentResult=g;renderResult(g,active);if(g.pass&&active.voice&&native)ReciteNative.praise();
 }catch(e){toast(e.message);}
}
function stat(value,label){const d=el('div',undefined,'stat');d.append(el('b',value),el('span',label));return d;}
function renderResult(g,record){
 $('result-card').hidden=false;const head=el('div',undefined,g.pass?'success':'failure');head.append(el('h3',g.pass?'背诵检查通过！':'再练一次，会更熟练'),el('div',g.pass?'太棒了，今天又有进步！':'先看差异、回听核对，再把薄弱处单独练一遍。'));$('result-head').replaceChildren(head);
 $('result-stats').replaceChildren(stat(g.rate.toFixed(2)+'%','错误率'),stat(g.errors+' / '+g.referenceLength,'错误字次 / 标准字数'),stat('≤'+record.threshold+'%','本次通过标准'));
 const kind=record.kind==='reviewed'?'人工核对识别稿后':record.kind==='manual'?'手动对照':'原始语音识别';
 $('result-meta').textContent=kind+' · '+(record.mode==='sound'?'同音宽容，不分声调':'逐字核对')+' · '+record.label+' · 错'+g.substitutions+' / 漏'+g.deletions+' / 多'+g.insertions+(g.homophones?' / 同音放过'+g.homophones:'')+(record.kind==='reviewed'?'。原始语音错误率 '+record.originalResult.rate.toFixed(2)+'%。':'。')+'此结果仅针对以上范围，不代表整篇或其他范围通过。';
 const fragment=document.createDocumentFragment();for(const op of g.operations){let t=op.expected,cls='';if(op.type==='S'){t='〔'+op.expected+'→'+op.actual+'〕';cls='S';}else if(op.type==='D'){t='［漏：'+op.expected+'］';cls='D';}else if(op.type==='I'){t='［多：'+op.actual+'］';cls='I';}else if(op.type==='~'){t=op.expected+'〔听作'+op.actual+'〕';cls='homophone';}fragment.append(el('span',t,cls));}$('diff').replaceChildren(fragment);
}
window.NativeEvent=function(type,p){
 if(type==='model'){modelReady=p.state==='ready';$('model-status').textContent=p.message;$('model-dot').className=modelReady?'ready':'';updateStart();return;}
 if(type==='notice'){toast(p.message);return;}
 if(type==='backup'){restore(p.raw);return;}
 if(type==='error'){
  if(p.id&&active&&p.id!==active.id)return;starting=false;busy(false);$('stop').textContent='结束并检查';$('record-status').textContent=p.message;$('partial').textContent='';toast(p.message);return;
 }
 if(!active||p.id!==active.id)return;
 if(type==='started'){starting=false;$('stop').disabled=false;$('record-status').textContent='正在录音，背完请点结束。';return;}
 if(type==='processing'){$('record-phase').textContent='本地识别中 · 录音已停止';$('stop').disabled=true;$('stop').textContent='正在本地识别…';$('record-status').textContent=p.message;return;}
 if(type==='transcript'){active.raw=p.final||'';$('live-transcript').textContent=active.raw;$('partial').textContent=p.partial||'';const seconds=Number(p.seconds)||0;$('elapsed').textContent=String(Math.floor(seconds/60)).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0');$('level').value=Number(p.level)||0;return;}
 if(type==='finished'||type==='interrupted'){
  starting=false;busy(false);$('stop').textContent='结束并检查';active.raw=p.text||'';active.transcript=active.raw;active.seconds=Number(p.seconds)||0;$('live-transcript').textContent=active.raw||'未识别到内容。请检查麦克风，并在安静环境中重试。';$('partial').textContent='';$('audio-actions').hidden=false;
  if(type==='interrupted'){$('record-status').textContent='录音因离开前台而中断，本次不判分。请重新开始。';active=null;return;}
  $('correction').hidden=false;$('corrected-text').value=active.raw;$('record-status').textContent=p.limit==='true'?'已到10分钟上限。结果按本次全部选定范围核对，未背部分计漏字。':'已结束，可以回听并核对差异。';gradeActive();
 }
};
$('replay').addEventListener('click',()=>native&&ReciteNative.playLast());
$('delete-audio').addEventListener('click',()=>{if(native)ReciteNative.deleteAudio();$('audio-actions').hidden=true;});
$('regrade').addEventListener('click',()=>{if(!active||recording)return;const text=$('corrected-text').value.trim();if(!E.chars(text).length){toast('识别稿为空，无法按修正稿核对。');return;}active.transcript=text;gradeActive(text!==active.raw);$('transcript-source').textContent=text!==active.raw?'人工核对后 · 原始稿已保留':'离线语音识别';});
$('retry').addEventListener('click',()=>{window.scrollTo({top:$('start').getBoundingClientRect().top+window.scrollY-170,behavior:'smooth'});$('start').focus();});
function renderHistory(){
 $('history-summary').replaceChildren(stat(state.history.length,'累计检查'),stat(state.history.filter(r=>r.kind==='voice'&&r.result?.pass).length,'原始语音通过'),stat(state.history.filter(r=>r.kind==='reviewed'&&r.result?.pass).length,'人工核对后通过'));
 $('history-list').replaceChildren();if(!state.history.length){$('history-list').append(el('p','完成第一次背诵后，记录会保存在这里。','muted'));return;}
 for(const r of state.history){const d=el('div',undefined,'record-row');const top=el('div',undefined,'row');top.append(el('span',new Date(r.date).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai'}),'muted'),el('span',r.result?.pass?'通过':'待巩固','pill'));d.append(top,el('h3',B.items.find(i=>i.id===r.itemId)?.title||r.title),el('p',(r.kind==='reviewed'?'人工核对后':'原始语音')+' · '+(r.result?.rate?.toFixed(2)??'—')+'% · 允许≤'+r.threshold+'% · '+(r.mode==='sound'?'同音宽容':'逐字核对'),'muted'),el('p',r.label||'本次范围','muted'));
  const detail=el('details');detail.append(el('summary','查看当次范围与识别稿'));detail.addEventListener('toggle',()=>{if(!detail.open||detail.dataset.loaded)return;detail.dataset.loaded='yes';detail.append(el('p','当次标准原文','muted'),el('pre',r.reference),el('p','原始识别稿','muted'),el('pre',r.raw));if(r.kind==='reviewed')detail.append(el('p','人工核对后的识别稿','muted'),el('pre',r.transcript));});d.append(detail);$('history-list').append(d);
 }
}
$('export').addEventListener('click',()=>{if(!native){toast('备份导出请在安卓安装版中使用。');return;}ReciteNative.exportBackup(JSON.stringify({format:'cn.study.yuwen.recitation',version:1,exportedAt:new Date().toISOString(),data:state}));});
$('import').addEventListener('click',()=>native&&ReciteNative.importBackup());
function restore(raw){
 try{const envelope=JSON.parse(raw);if(envelope.format!=='cn.study.yuwen.recitation'||envelope.version!==1)throw new Error('请选择本背诵App导出的备份，不能使用每日一练备份');const restored=E.validate(envelope.data,ids);
  // Recalculate imported results from the saved transcript and that attempt's reference/criteria.
  for(const r of restored.history){r.result=summary(E.grade(r.reference,r.transcript,r.threshold,r.mode,B.sounds));r.originalResult=summary(E.grade(r.reference,r.raw,r.threshold,r.mode,B.sounds));}
  if(!confirm('恢复将替换本背诵App当前设置、范围和成绩，不会合并。建议先导出当前备份。确认恢复？'))return;
  const previous=state;state=restored;save();if(saveFailed){state=previous;throw Error('本机保存失败，原记录保留');}active=null;currentResult=null;$('transcript-card').hidden=true;$('result-card').hidden=true;fillSettings();renderSelection();renderHistory();toast('背诵记录已恢复。');
 }catch(e){toast('未恢复：'+e.message);}
}
function fillSettings(){$('threshold').value=state.settings.threshold;$('compare-mode').value=state.settings.mode;$('voice-praise').checked=state.settings.voice;$('threshold-pill').textContent='≤'+state.settings.threshold+'%通过';$('sound-warning').hidden=state.settings.mode!=='sound';}
fillSettings();renderSelection();renderLibrary();$('storage-error').hidden=!saveFailed;
if(native)ReciteNative.ready();else{$('model-status').textContent='界面预览 · 离线语音检查需使用安卓安装版';updateStart();}
