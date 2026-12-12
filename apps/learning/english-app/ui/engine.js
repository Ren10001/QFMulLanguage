'use strict';
(function(root){
 const obj=x=>x&&typeof x==='object'&&!Array.isArray(x);
 function chinaDate(date=new Date()){return new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}).format(date);}
 function addDays(date,n){const d=new Date(date+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10);}
 function validDate(s){return typeof s==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(s)&&!Number.isNaN(Date.parse(s+'T12:00:00Z'))&&addDays(s,0)===s;}
 const normalize=s=>String(s??'').normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[’‘]/g,"'").replace(/[.!?]/g,'').replace(/\s+/g,' ').trim();
 const tokens=s=>normalize(s).match(/[a-z]+(?:'[a-z]+)?|\d+/g)||[];
 function spell(item,answer){const normalized=normalize(answer);return [item.word,...item.aliases].some(s=>normalize(s)===normalized);}
 function voiceGrade(targets,heard,threshold=5){
  if(!Array.isArray(targets)||!targets.length||targets.length>60)throw Error('一次语音检查请选择1—60词。');
  if(!Number.isFinite(threshold)||threshold<0||threshold>30)throw Error('允许错误率应为0%—30%。');
  const text=tokens(heard);if(text.length>800)throw Error('识别稿过长，请分组检查。');
  const patterns=[];
  const spoken={'mr':['mister'],'mr.':['mister'],'mrs':['missus','missis'],'mrs.':['missus','missis'],'ms':['miz'],'ms.':['miz'],'dr':['doctor'],'no.':['number'],'per cent':['percent']};
  for(const it of targets){for(const alias of [it.word,...it.aliases,...(spoken[it.word]||[])]){const ts=tokens(alias);if(ts.length)patterns.push({tokens:ts,id:it.id,label:it.word});const letters=normalize(alias).replace(/[^a-z]/g,'');if(/^[a-z]{2,5}$/i.test(letters)&&(['ai','pe','cd','ce','bce','dvd','vcd','tv','mm','uk','usa','bbc'].includes(alias.toLowerCase())||['a.m.','p.m.'].includes(alias.toLowerCase())))patterns.push({tokens:letters.split(''),id:it.id,label:it.word});}}
  const n=targets.length,m=text.length,width=m+1,trace=new Uint8Array((n+1)*width),lengths=new Uint16Array((n+1)*width);let prev=new Uint16Array(width),curr=new Uint16Array(width);
  for(let j=1;j<=m;j++){prev[j]=j;trace[j]=3;}
  for(let i=1;i<=n;i++){curr[0]=i;trace[i*width]=2;const candidates=patterns.filter(p=>p.id===targets[i-1].id);for(let j=1;j<=m;j++){let value=prev[j-1]+1,op=1,length=1;for(const p of candidates){const count=p.tokens.length;if(count<=j&&p.tokens.every((s,k)=>s===text[j-count+k])&&prev[j-count]<=value){value=prev[j-count];op=0;length=count;}}if(prev[j]+1<value){value=prev[j]+1;op=2;length=0;}if(curr[j-1]+1<value){value=curr[j-1]+1;op=3;length=1;}curr[j]=value;trace[i*width+j]=op;lengths[i*width+j]=length;}[prev,curr]=[curr,prev];}
  let i=n,j=m,S=0,D=0,I=0;const operations=[];
  while(i||j){const op=trace[i*width+j];if(op===0||op===1){const length=lengths[i*width+j]||1;if(op)S++;operations.push({type:op?'S':'=',id:targets[i-1].id,expected:targets[i-1].word,actual:text.slice(j-length,j).join(' ')});i--;j-=length;}else if(op===2){D++;operations.push({type:'D',id:targets[i-1].id,expected:targets[i-1].word,actual:''});i--;}else{I++;operations.push({type:'I',id:null,expected:'',actual:text[j-1]});j--;}}
  const errors=S+D+I;return {errors,rate:errors/n*100,total:n,substitutions:S,deletions:D,insertions:I,threshold,pass:m>0&&errors*100<=threshold*n+1e-9,operations:operations.reverse()};
 }
 function initial(bank,today=chinaDate()){const first=bank.textbooks?.[0]?.units[0];const selectedWord=first?.groups[0]?.words[0]||bank.lists[0].groups[0].words[0];return {version:1,settings:{grade:'高二',newQuota:15,reviewQuota:45,studyDays:[1,2,3,4,5,6],deadline:addDays(today,365),threshold:5,voice:true,scope:first?'pep':'all',textbookStart:first?.id||'',reminder:false,remindTime:'20:30'},progress:{},plans:{},history:[],voiceHistory:[],favorites:[],notes:{},viewed:{},selectedList:bank.items.find(w=>w.id===selectedWord).list,selectedWord,selectedGroup:first?.groups[0]?.id||'',createdAt:today};}
 function migrate(state,bank){if(obj(state?.settings)&&state.settings.textbookStart===undefined){state.settings.textbookStart=bank.textbooks?.[0]?.units[0]?.id||'';if(bank.textbooks?.length)state.settings.scope='pep';}return state;}
 function catalog(bank,state){if(state.settings.scope==='pep'){const units=(bank.textbooks||[]).flatMap(b=>b.units),start=units.findIndex(u=>u.id===state.settings.textbookStart);return [...new Set(units.slice(Math.max(0,start)).flatMap(u=>u.groups.flatMap(g=>g.words)))];}const eligible=state.settings.scope==='all'?null:new Set(bank.items.filter(w=>w.curriculumRows.length).map(w=>w.id));return bank.lists.flatMap(l=>l.groups.flatMap(g=>g.words)).filter(id=>!eligible||eligible.has(id));}
 function makePlan(bank,state,date=chinaDate()){
  if(state.plans[date])return state.plans[date];
  const pool=catalog(bank,state),day=new Date(date+'T12:00:00Z').getUTCDay(),study=state.settings.studyDays.includes(day);
  const fresh=study?pool.filter(id=>!state.progress[id]?.firstTested).slice(0,state.settings.newQuota):[];
  // A change of teaching unit must not hide overdue words learned earlier.
  const due=bank.items.map(w=>w.id).filter(id=>state.progress[id]?.firstTested&&state.progress[id].due<=date).sort((a,b)=>state.progress[a].due.localeCompare(state.progress[b].due)||(state.progress[a].lastPassed?1:0)-(state.progress[b].lastPassed?1:0));
  const plan={date,new:fresh,review:due.slice(0,state.settings.reviewQuota),newQuota:state.settings.newQuota,reviewQuota:state.settings.reviewQuota,backlog:Math.max(0,due.length-state.settings.reviewQuota),study,scope:state.settings.scope,textbookStart:state.settings.textbookStart,done:{},minutes:0};state.plans[date]=plan;return plan;
 }
 function applyTest(bank,state,id,passed,mode,date=chinaDate(),eventId){
  if(!bank.items.some(w=>w.id===id)||!['spelling','dictation','voice','reviewedVoice'].includes(mode))throw Error('无效的词汇检查记录');
  if(typeof passed!=='boolean'||!validDate(date))throw Error('无效成绩或日期');
  const eid=eventId||Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,8);
  if(state.history.some(e=>e.id===eid))return false;
  if(mode==='reviewedVoice'){state.history.unshift({id:eid,wordId:id,date,passed,mode});state.history=state.history.slice(0,12000);return true;}
  const plan=makePlan(bank,state,date),prior=state.progress[id]||{firstTested:date,lastPassed:false,passes:[],failures:0,seen:0,due:date};
  prior.firstTested=prior.firstTested||date;prior.seen++;prior.lastDate=date;prior.lastMode=mode;prior.lastPassed=passed;
  // Reviewed transcripts preserve a record but do not automatically advance mastery or the daily quota.
  const counts=mode!=='reviewedVoice';
  if(counts){
   if(passed){if(!prior.passes.includes(date))prior.passes.push(date);const intervals=[1,3,7,14,30,60];prior.due=addDays(date,intervals[Math.min(prior.passes.length-1,intervals.length-1)]);}else{prior.failures++;prior.passes=[];prior.due=addDays(date,1);}
   if(plan.new.includes(id)||plan.review.includes(id))plan.done[id]={passed,mode};
  }
  state.progress[id]=prior;state.history.unshift({id:eid,wordId:id,date,passed,mode});state.history=state.history.slice(0,12000);return true;
 }
 function finishForecast(bank,state,date=chinaDate()){
  const remaining=catalog(bank,state).filter(id=>!state.progress[id]?.firstTested).length;let dateCursor=date,days=0,capacity=0;
  while(dateCursor<=state.settings.deadline){if(state.settings.studyDays.includes(new Date(dateCursor+'T12:00:00Z').getUTCDay()))days++;dateCursor=addDays(dateCursor,1);}
  let estimated=date,n=remaining;while(n>0&&capacity<5000){if(state.settings.studyDays.includes(new Date(estimated+'T12:00:00Z').getUTCDay()))n-=state.settings.newQuota;if(n>0)estimated=addDays(estimated,1);capacity++;}
  return {remaining,studyDays:days,neededPerDay:days?Math.ceil(remaining/days):null,estimated,feasible:remaining<=days*state.settings.newQuota};
 }
 function planStatus(plan){return {newDone:plan.new.filter(id=>plan.done[id]).length,reviewDone:plan.review.filter(id=>plan.done[id]).length,newPassed:plan.new.filter(id=>plan.done[id]?.passed).length,reviewPassed:plan.review.filter(id=>plan.done[id]?.passed).length};}
 function validate(s,bank){
  const ids=new Set(bank.items.map(i=>i.id)),sets=s?.settings;
  if(!obj(s)||s.version!==1||!obj(sets)||!['高一','高二','高三'].includes(sets.grade)||!Number.isInteger(sets.newQuota)||sets.newQuota<5||sets.newQuota>60||!Number.isInteger(sets.reviewQuota)||sets.reviewQuota<10||sets.reviewQuota>150||!Array.isArray(sets.studyDays)||!sets.studyDays.length||new Set(sets.studyDays).size!==sets.studyDays.length||sets.studyDays.some(n=>!Number.isInteger(n)||n<0||n>6)||!validDate(sets.deadline)||!Number.isFinite(sets.threshold)||sets.threshold<0||sets.threshold>30||typeof sets.voice!=='boolean'||!['all','curriculum','pep'].includes(sets.scope)||typeof sets.reminder!=='boolean'||!/^([01]\d|2[0-3]):[0-5]\d$/.test(sets.remindTime))throw Error('备份设置无效');
  if(sets.scope==='pep'&&!(bank.textbooks||[]).some(b=>b.units.some(u=>u.id===sets.textbookStart)))throw Error('教材起始单元无效');
  if(sets.deadline<'2000-01-01'||sets.deadline>addDays(chinaDate(),3650))throw Error('备份完成日超出合理范围');
  if(!obj(s.progress)||!obj(s.plans)||!obj(s.notes)||!obj(s.viewed)||Object.entries(s.notes).some(([id,n])=>!ids.has(id)||typeof n!=='string'||n.length>800)||Object.entries(s.viewed).some(([id,d])=>!ids.has(id)||!validDate(d))||!Array.isArray(s.history)||s.history.length>12000||!Array.isArray(s.voiceHistory)||s.voiceHistory.length>100||!Array.isArray(s.favorites)||s.favorites.some(id=>!ids.has(id))||!ids.has(s.selectedWord)||!Number.isInteger(s.selectedList)||!bank.lists.some(l=>l.id===s.selectedList))throw Error('备份内容无效');
  for(const [id,p]of Object.entries(s.progress)){if(!ids.has(id)||!obj(p)||!validDate(p.firstTested)||!validDate(p.due)||!Array.isArray(p.passes)||p.passes.some(d=>!validDate(d))||typeof p.lastPassed!=='boolean'||!Number.isInteger(p.failures)||p.failures<0||!Number.isInteger(p.seen)||p.seen<0)throw Error('词汇进度无效');}
  for(const [date,p]of Object.entries(s.plans)){if(!validDate(date)||!obj(p)||p.date!==date||!Array.isArray(p.new)||!Array.isArray(p.review)||p.new.length>60||p.review.length>150||p.new.concat(p.review).some(id=>!ids.has(id))||new Set(p.new.concat(p.review)).size!==p.new.length+p.review.length||!obj(p.done)||Object.keys(p.done).some(id=>!p.new.concat(p.review).includes(id))||Object.values(p.done).some(v=>!obj(v)||typeof v.passed!=='boolean')||!Number.isFinite(p.minutes)||p.minutes<0)throw Error('每日计划无效');}
  for(const h of s.history)if(!obj(h)||typeof h.id!=='string'||!ids.has(h.wordId)||!validDate(h.date)||typeof h.passed!=='boolean'||!['spelling','dictation','voice','reviewedVoice'].includes(h.mode))throw Error('检查历史无效');
  for(const v of s.voiceHistory)if(!obj(v)||typeof v.id!=='string'||!Array.isArray(v.targets)||!v.targets.length||v.targets.length>60||v.targets.some(id=>!ids.has(id))||typeof v.raw!=='string'||typeof v.reviewed!=='string'||v.raw.length>20000||v.reviewed.length>20000||!validDate(v.date)||!Number.isFinite(v.threshold)||v.threshold<0||v.threshold>30||!['recall','reading'].includes(v.mode))throw Error('语音历史无效');
  return s;
 }
 const api={chinaDate,addDays,validDate,normalize,tokens,spell,voiceGrade,initial,migrate,catalog,makePlan,applyTest,finishForecast,planStatus,validate};root.EnglishEngine=api;if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(typeof window!=='undefined'?window:globalThis);
