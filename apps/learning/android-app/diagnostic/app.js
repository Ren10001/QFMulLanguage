'use strict';
const curriculum = window.Curriculum;
const diagnosticEngine = window.DiagnosticEngine;
const diagBooks = new Map(curriculum.books.map(b=>[b.id,b]));
const diagUnits = new Map();
const diagQuestions = new Map();
const diagLessons = new Map();
const diagLegacy = new Map((curriculum.legacyQuestions||[]).map(q=>[q.id,q]));
const diagOpenUnits=new Set();
for (const b of curriculum.books) for (const u of b.units) {
  diagUnits.set(u.id,{...u,bookId:b.id});
  for(const lesson of u.lessons||[])diagLessons.set(lesson.id,lesson);
  for (const q of u.questions) diagQuestions.set(q.id,{...q,unitId:u.id,bookId:b.id});
}
function diagState() { if(!data.diagnostic)data.diagnostic=diagnosticEngine.initial();if(data.diagnostic.version===1){data.diagnostic=diagnosticEngine.migrate(data.diagnostic);persist();}return data.diagnostic; }
function diagNode(tag,text,className) { const node=document.createElement(tag); if(text!==undefined)node.textContent=text; if(className)node.className=className; return node; }
function diagButton(text,fn,kind='secondary') { const node=diagNode('button',text,kind); node.type='button'; node.addEventListener('click',fn); return node; }
function diagMessage(text,error=false) { for(const id of ['diag-status','diag-save-status']) { $(id).textContent=text; $(id).className='save-state'+(error?' diag-error':''); } }
function diagChange(fn) {
  const previous=JSON.parse(JSON.stringify(diagState()));
  fn(diagState());
  if(persist())return true;
  data.diagnostic=previous;
  diagMessage('这次记录未保存，请先复制或导出已有记录，稍后重试。',true);
  return false;
}
function diagStudied(lessonId) { return ['learning','learned'].includes(diagState().lessons[lessonId]); }
function diagScope(bookId) { return [...diagQuestions.values()].filter(q=>(!bookId||q.bookId===bookId)&&diagStudied(q.lessonId)); }
function diagInfo(q) { return diagnosticEngine.evidence(diagState().records[q.id],key); }
function diagShow(view) { for(const name of ['home','run','report','recite'])$('diag-'+name).hidden=name!==view; $('diag-mode-lessons').setAttribute('aria-pressed',view!=='recite');$('diag-mode-recitation').setAttribute('aria-pressed',view==='recite');if(!$('diagnostic').hidden)$('diag-'+view).scrollIntoView({block:'start'}); }
function diagSelectBookOptions() {
  const state=diagState();
  const sorted=[...curriculum.books].sort((a,b)=>(a.grade===state.grade?0:1)-(b.grade===state.grade?0:1));
  $('diag-book').replaceChildren();
  for(const b of sorted) { const opt=diagNode('option',b.title+(b.grade!==state.grade?' · 回顾/预览':'')); opt.value=b.id; $('diag-book').append(opt); }
  if(!diagBooks.has(state.book))state.book=sorted[0].id;
  $('diag-book').value=state.book;
  $('diag-grade').value=state.grade;
}
function diagCourseStatus(lessonId) { return diagState().lessons[lessonId]||'unlearned'; }
function diagQueue(questions,limit,reviewOnly=false) {
  let items=questions.map(q=>({q,info:diagInfo(q),random:Math.random()}));
  if(reviewOnly)items=items.filter(x=>x.info.gap||x.info.due);
  const rank=x=>x.info.kind==='untested'?0:x.info.gap?1:x.info.due?2:3;
  items.sort((a,b)=>rank(a)-rank(b)||a.random-b.random);
  return items.slice(0,limit).map(x=>x.q.id);
}
function diagStart(ids,title) {
  ids=ids.filter(id=>diagQuestions.has(id)&&diagStudied(diagQuestions.get(id).lessonId)).slice(0,20);
  if(!ids.length){diagMessage('请先把课文标记为“在学”或“已学”，未学内容不纳入诊断。');return;}
  if(!diagChange(s=>{s.active={ids,index:0,title,results:[]};}))return;
  diagShow('run');diagRenderQuestion();
}
function diagCommit(q,response) {
  const result=diagnosticEngine.grade(q,response);
  if(!diagChange(s=>{
    s.records[q.id]=diagnosticEngine.record(s.records[q.id],result,key);
    s.active.results.push({id:q.id,score:result.score,max:result.max});
    s.active.index++;
  }))return;
  diagRenderFeedback(q,result);
  diagRenderRecommendation();
}
function diagRenderQuestion() {
  const active=diagState().active;
  if(!active){diagShow('home');return;}
  if(active.index>=active.ids.length){diagRenderSessionSummary();return;}
  const q=diagQuestions.get(active.ids[active.index]);
  if(!q){diagMessage('本题已不在当前题库，请返回重新选题。',true);return;}
  const root=$('diag-question');root.replaceChildren();
  const card=diagNode('article',undefined,'card');
  const head=diagNode('div',undefined,'diag-q-head');head.append(diagNode('span',active.title),diagNode('span',(active.index+1)+' / '+active.ids.length));card.append(head);
  card.append(diagNode('span',q.tag+' · '+(q.type==='mc'?'单选':q.type==='fill'?'填空':'简答自评'),'diag-tag'));
  card.append(diagNode('h3',q.stem,'diag-question-title'));
  const unit=diagUnits.get(q.unitId);card.append(diagNode('p',diagBooks.get(q.bookId).title+' / '+unit.title,'small'));
  let response=null,answerInput=null;
  const actions=diagNode('div',undefined,'actions');
  if(q.type==='mc') {
    const choices=q.options.map((text,index)=>({text,index,random:Math.random()})).sort((a,b)=>a.random-b.random);
    for(const option of choices) {
      const label=diagNode('label',undefined,'diag-option');const input=document.createElement('input');input.type='radio';input.name='diag-answer-'+q.id;input.value=String(option.index);input.addEventListener('change',()=>{response=option.index;});label.append(input,diagNode('span',option.text));card.append(label);
    }
  } else {
    const label=diagNode('label',q.type==='fill'?'先独立写出答案（标点、空白不影响判定）':'先写下自己的答案，再查看评分要点','diag-answer-label');
    label.htmlFor='diag-answer-input';answerInput=document.createElement(q.type==='fill'?'input':'textarea');answerInput.id='diag-answer-input';answerInput.className='diag-answer';answerInput.maxLength=q.type==='fill'?100:500;answerInput.placeholder=q.type==='fill'?'写出空缺部分':'写出你的理解与依据，不要先看答案。';
    if(q.type==='fill'){answerInput.type='text';answerInput.style.minHeight='52px';}
    card.append(label,answerInput);
  }
  const hint=diagNode('p','','save-state');hint.setAttribute('role','status');card.append(hint);
  const submit=diagButton(q.type==='rubric'?'写好了，查看评分要点':'提交答案',()=>{
    if(q.type==='mc'&&response===null){hint.textContent='请先选择一个答案；不会也可直接点“不会 / 跳过”。';return;}
    if(q.type!=='mc'&&!answerInput.value.trim()){hint.textContent='请先独立作答；不会也可点“不会 / 跳过”。';return;}
    if(q.type==='rubric'){
      submit.disabled=true;answerInput.readOnly=true;
      const block=diagNode('div',undefined,'diag-rubric');block.append(diagNode('h3','只勾选你刚才答案中已经写到的要点'));
      const checks=[];
      for(const point of q.rubric){const label=diagNode('label',undefined,'diag-option');const input=document.createElement('input');input.type='checkbox';checks.push(input);label.append(input,diagNode('span',point));block.append(label);}
      block.append(diagNode('p','每个要点1分；系统记录你的自评，不自动理解文字。','small'));
      block.append(diagButton('按要点保存自评分',()=>diagCommit(q,{text:answerInput.value,checks:checks.map(c=>c.checked)}),'primary'));
      card.append(block);
    } else diagCommit(q,q.type==='mc'?response:answerInput.value);
  },'primary');
  actions.append(submit,diagButton('不会 / 跳过',()=>diagCommit(q,null)));card.append(actions);root.append(card);
  $('diag-save-status').textContent='每提交一题即保存；未提交的草稿不保留。';root.scrollIntoView({block:'start'});
}
function diagRenderFeedback(q,result) {
  const root=$('diag-question');root.replaceChildren();const card=diagNode('article',undefined,'card');
  const box=diagNode('div',undefined,'diag-result'+(result.score<result.max?' needs-work':''));
  box.append(diagNode('strong',result.score+' / '+result.max+' 分'+(q.type==='rubric'?'（按要点自评）':'')));
  const info=diagInfo(q);box.append(diagNode('p',info.label+' · 下次建议复测：'+diagState().records[q.id].due));card.append(box);
  card.append(diagNode('h3',q.stem,'diag-question-title'),diagNode('p','你的答案：'+(result.answer||'未填写'),'small'));
  if(q.type==='mc')card.append(diagNode('p','正确选项：'+q.options[q.answer],'diag-explanation'));
  if(q.type==='fill')card.append(diagNode('p','参考答案：'+q.answers.join(' / '),'diag-explanation'));
  if(q.type==='rubric')for(const [i,point] of q.rubric.entries())card.append(diagNode('p',(i+1)+'. '+point,'diag-explanation'));
  card.append(diagNode('p',q.explanation,'diag-feedback-example'));
  const fix=diagNode('div',undefined,'diag-fix');fix.append(diagNode('strong','下一步补练'),diagNode('span',q.fix));card.append(fix);
  card.append(diagNode('p','同一天重复答对不增加复测通过次数；不同日期两次完整答对后，仅标记“本题复测通过”。','notice'));
  const actions=diagNode('div',undefined,'actions');actions.append(diagButton(diagState().active.index<diagState().active.ids.length?'下一题':'查看本次结果',()=>diagRenderQuestion(),'primary'));card.append(actions);root.append(card);$('diag-save-status').textContent='本题结果已保存。';root.scrollIntoView({block:'start'});
}
function diagRenderSessionSummary() {
  const active=diagState().active;const root=$('diag-question');root.replaceChildren();const card=diagNode('article',undefined,'card');
  const score=active.results.reduce((n,r)=>n+r.score,0),max=active.results.reduce((n,r)=>n+r.max,0);
  card.append(diagNode('h2','本次检测完成','page-title'),diagNode('p',active.title,'small'),diagNode('p',score+' / '+max+' 分（包含简答自评）','diag-question-title'));
  const gaps=active.results.filter(r=>r.score<r.max).map(r=>diagQuestions.get(r.id)?.tag).filter(Boolean);
  card.append(diagNode('p',gaps.length?'本次优先补练：'+[...new Set(gaps)].join('、'):'这组题已初步完成。隔日复测，并用课堂新题检验迁移。','diag-explanation'));
  card.append(diagNode('p','分数只描述本次抽样题，不能换算成考试分数或整单元掌握率。','notice'));
  const actions=diagNode('div',undefined,'actions');actions.append(diagButton('查看缺漏报告',()=>diagRenderReport(),'primary'),diagButton('返回教材',()=>{diagRenderHome();diagShow('home');}));card.append(actions);root.append(card);root.scrollIntoView({block:'start'});
}
function diagAddFocus(q) {
  const previous=data.focus.main;data.focus.main=q.tag+'：'+q.fix;
  if(!persist()){data.focus.main=previous;diagMessage('未能保存训练重点，请重试。',true);return;}
  renderReview();diagMessage('已加入“我的复盘 → 主要失分项”。当天可用它替代专项，不额外加量。');
  $('diag-report-summary').append(diagNode('p','已把“'+q.tag+'”加入本周训练重点。','diag-scope-note'));
}
function diagRenderReport() {
  diagShow('report');
  const scope=diagScope();const tested=scope.filter(q=>diagInfo(q).kind!=='untested');const gaps=scope.filter(q=>diagInfo(q).gap);const due=scope.filter(q=>diagInfo(q).due);
  const summary=$('diag-report-summary');summary.replaceChildren();summary.append(diagNode('p','已测 '+tested.length+' / '+scope.length+' 题 · 待补练 '+gaps.length+' 题 · 到期复测 '+due.length+' 题','diag-scope-note'));
  summary.append(diagNode('p','未检测 '+(scope.length-tested.length)+' 题，属于证据不足，不能据此判为薄弱。','small'));
  const root=$('diag-report-list');root.replaceChildren();
  const pending=scope.filter(q=>diagInfo(q).gap||diagInfo(q).due).sort((a,b)=>(diagInfo(a).gap?0:1)-(diagInfo(b).gap?0:1));
  if(!pending.length){root.append(diagNode('p',scope.length?'当前没有已发现的待补项或到期题。继续检测未测内容；初测通过题到建议日期后再复测。':'先返回教材，标记在学或已学单元，再开始检测。','empty'));}
  for(const q of pending){
    const r=diagState().records[q.id],info=diagInfo(q);const card=diagNode('article',undefined,'card diag-report-card');
    card.append(diagNode('span',q.tag+' · '+info.label,'diag-tag'),diagNode('h3',q.stem),diagNode('p',diagBooks.get(q.bookId).title+' / '+diagUnits.get(q.unitId).title));
    card.append(diagNode('p','最近：'+r.lastDate+' · '+r.lastScore+'/'+r.max+'分'+(q.type==='rubric'?'（自评）':'')+' · 建议复测：'+r.due));
    card.append(diagNode('p','补练：'+q.fix));
    const actions=diagNode('div',undefined,'actions');actions.append(diagButton('补练 / 复测本题',()=>diagStart([q.id],'单题复测'),'primary'),diagButton('加入训练重点',()=>diagAddFocus(q)));card.append(actions);root.append(card);
  }
  const historical=Object.entries(diagState().records).filter(([id])=>diagLegacy.has(id));
  if(historical.length){const details=diagNode('details',undefined,'details');details.append(diagNode('summary','旧版单元抽样记录 · '+historical.length+'题（保留，不折算逐课掌握）'));for(const [id,r]of historical)details.append(diagNode('p',id+' · '+diagLegacy.get(id).stem+'｜'+r.lastDate+' '+r.lastScore+'/'+r.max+'分','small'));root.append(details);}
}
function diagRenderHome() {
  $('diag-status').textContent='';
  diagSelectBookOptions();const state=diagState(),b=diagBooks.get(state.book);
  $('diag-path').textContent=b.term+'。'+b.path;
  const scope=diagScope(b.id);
  $('diag-studied').textContent=String(b.units.flatMap(u=>u.lessons).filter(l=>diagStudied(l.id)).length);
  $('diag-untested').textContent=String(scope.filter(q=>diagInfo(q).kind==='untested').length);
  $('diag-gaps').textContent=String(scope.filter(q=>diagInfo(q).gap).length);
  $('diag-sample').disabled=!scope.length;
  $('diag-retest').disabled=!diagScope().some(q=>diagInfo(q).gap||diagInfo(q).due);
  const active=state.active;const remaining=active?active.ids.length-active.index:0;
  $('diag-resume').hidden=remaining<=0;
  $('diag-resume').textContent=remaining>0?'继续未完成检测 · '+active.title+'（剩'+remaining+'题）':'';
  const allLessons=b.units.flatMap(u=>u.lessons);$('diag-bank-count').textContent=allLessons.length+'篇/项 · '+b.units.reduce((n,u)=>n+u.questions.length,0)+'题';
  $('diag-migration-note').hidden=!state.migrationNotice;
  diagRenderLessonUnits();
  $('diag-source-note').textContent=curriculum.notice+' '+curriculum.catalogNotes.join(' ');
  const sourceRoot=$('diag-sources');sourceRoot.replaceChildren();for(const source of curriculum.sources){const item=diagNode('div',undefined,'diag-source');item.append(diagNode('strong',source.title),diagNode('span',source.url));sourceRoot.append(item);}
  diagRenderRecommendation();
}
function diagRenderLessonUnits(){
  const term=diagnosticEngine.normalize($('diag-search').value).replace(/[·・]/g,'');
  const books=term?curriculum.books:[diagBooks.get(diagState().book)];
  const root=$('diag-units');root.replaceChildren();
  let total=0;
  for(const b of books)for(const [index,u]of b.units.entries()){
    const lessons=u.lessons.filter(l=>!term||diagnosticEngine.normalize(l.title+l.author).replace(/[·・]/g,'').includes(term));if(!lessons.length)continue;total+=lessons.length;
    const card=diagNode('details',undefined,'card diag-unit');card.open=!!term||index===0||diagOpenUnits.has(u.id);card.addEventListener('toggle',()=>{if(!term){if(card.open)diagOpenUnits.add(u.id);else diagOpenUnits.delete(u.id);}});
    card.append(diagNode('summary',(term?b.title+' / ':'')+u.title+' · '+lessons.length+'篇/项'));
    if(!term){const bar=diagNode('div',undefined,'actions');bar.append(diagButton('本单元常规课文设为在学',()=>{if(diagChange(s=>{for(const l of u.lessons)if(!l.variant&&!diagStudied(l.id))s.lessons[l.id]='learning';}))diagRenderHome();}));const sample=diagButton('本单元已学抽测',()=>diagStart(diagQueue(diagScope(b.id).filter(q=>q.unitId===u.id),6),u.title+'抽测'));sample.disabled=!u.lessons.some(l=>diagStudied(l.id));bar.append(sample);card.append(bar);}
    for(const lesson of lessons){
    const item=diagNode('article',undefined,'diag-lesson');item.append(diagNode('h3',lesson.title),diagNode('p',lesson.author,'small'));
    if(lesson.variant)item.append(diagNode('p',lesson.editionNote,'diag-edition-note'));
    const studied=diagStudied(lesson.id),qs=lesson.questions.map(q=>diagQuestions.get(q.id));const tested=qs.filter(q=>diagInfo(q).kind!=='untested').length;const gap=qs.filter(q=>diagInfo(q).gap).length;
    item.append(diagNode('span',studied?'已测 '+tested+'/'+qs.length+' 题 · 待补 '+gap+' 题':'未学 · 已配置'+qs.length+'题，不计入缺漏','diag-evidence'));
    const foot=diagNode('div',undefined,'diag-unit-foot');const label=diagNode('label','我的学习状态');const select=document.createElement('select');select.className='diag-unit-status';select.setAttribute('aria-label','《'+lesson.title+'》学习状态');
    for(const [value,text] of [['unlearned','未学'],['learning','在学'],['learned','已学']]){const opt=diagNode('option',text);opt.value=value;select.append(opt);}
    select.value=diagCourseStatus(lesson.id);select.addEventListener('change',()=>{diagOpenUnits.add(u.id);if(diagChange(s=>{s.lessons[lesson.id]=select.value;s.book=b.id;s.grade=b.grade;})){diagRenderHome();diagRenderRecommendation();}});label.append(select);foot.append(label);
    const button=diagButton('检测本篇'+qs.length+'题',()=>diagStart(lesson.questions.map(q=>q.id),b.title+' · '+lesson.title),'primary');button.disabled=!studied;foot.append(button);item.append(foot);card.append(item);
    }
    root.append(card);
  }
  if(!total)root.append(diagNode('p','没有匹配的课文。可按标题关键词或作者搜索；未确认的拓展题名不冒充统编正文。','empty'));
}
function diagRenderRecommendation() {
  const root=$('today-diagnostic');if(!root)return;root.replaceChildren();
  const pending=diagScope().filter(q=>diagInfo(q).gap||diagInfo(q).due);
  root.append(diagNode('strong',pending.length?'教材自测 · 有'+pending.length+'道题待补练或到期复测':'教材自测 · 找到一个具体缺漏'));
  root.append(diagNode('p','每天5—10分钟，可替代当天专项练习，不额外加量。'));
  root.append(diagButton(pending.length?'从缺漏中练5题':'选择已学课文，开始检测',()=>{activateTab('diagnostic');if(pending.length)diagStart(diagQueue(diagScope(),5,true),'缺漏补练');else{diagRenderHome();diagShow('home');}},'secondary'));
}
function renderDiagnostic() { diagRenderHome();diagShow('home'); }
$('diag-grade').addEventListener('change',()=>{const grade=$('diag-grade').value;if(diagChange(s=>{s.grade=grade;s.book=curriculum.books.find(b=>b.grade===grade).id;})){$('diag-search').value='';diagRenderHome();}});
$('diag-book').addEventListener('change',()=>{if(diagChange(s=>{s.book=$('diag-book').value;})){$('diag-search').value='';diagRenderHome();}});
$('diag-search').addEventListener('input',()=>diagRenderLessonUnits());
$('diag-sample').addEventListener('click',()=>diagStart(diagQueue(diagScope(diagState().book),6),diagBooks.get(diagState().book).title+' · 已学抽测'));
$('diag-retest').addEventListener('click',()=>diagStart(diagQueue(diagScope(),5,true),'跨册补练 / 复测'));
$('diag-report-button').addEventListener('click',()=>diagRenderReport());
$('diag-resume').addEventListener('click',()=>{diagShow('run');diagRenderQuestion();});
$('diag-leave').addEventListener('click',()=>{diagRenderHome();diagShow('home');});
$('diag-report-back').addEventListener('click',()=>{diagRenderHome();diagShow('home');});
$('tab-diagnostic').addEventListener('click',()=>renderDiagnostic());
$('tab-today').addEventListener('click',()=>diagRenderRecommendation());
function reciteRequired(item){const values=diagState().recitation.required;return Object.prototype.hasOwnProperty.call(values,item.id)?values[item.id]:!!item.userNumbers?.length;}
function reciteItems(){return [...curriculum.recitations,...diagState().recitation.custom.map(c=>({...c,referenceGroup:'',referenceRange:'',userNumbers:[],userRanges:[c.range],location:'自行添加的学校补充',bookId:null,priority:false,rangeNote:'自行添加，请按老师原始要求核对。'}))];}
function renderRecitations(keepPosition=false){
  const previousY=window.scrollY;diagShow('recite');$('recite-notice').textContent=curriculum.recitationNotice;
  const filter=$('recite-filter').value,book=$('recite-book').value,term=diagnosticEngine.normalize($('recite-search').value);
  const all=reciteItems();let items=all.filter(item=>(filter==='provided'?item.userNumbers.length:filter==='required'?reciteRequired(item):filter==='priority'?item.priority:filter==='reference'?!!item.referenceGroup:true));
  items=items.filter(item=>(book==='all'||(book==='outside'?!item.bookId:item.bookId===book))&&(!term||diagnosticEngine.normalize(item.title+item.author+item.location).includes(term)));
  if(filter==='provided')items.sort((a,b)=>a.userNumbers[0]-b.userNumbers[0]);
  const written=items.filter(i=>diagState().recitation.progress[i.id]==='written').length;
  $('recite-count').textContent='显示 '+items.length+' 篇/项 · 已自行标记默写复核 '+written+' 篇。原名单60条，去重58篇。';
  const root=$('recite-list');root.replaceChildren();
  if(!items.length)root.append(diagNode('p','当前条件下没有篇目。可调整清单、册次或搜索词。','empty'));
  for(const item of items){
    const card=diagNode('article',undefined,'card recite-card');card.append(diagNode('h3',item.title),diagNode('p',item.author+' · '+item.location,'small'));
    if(item.priority)card.append(diagNode('span','你标注的优先复习项','diag-tag'));
    if(item.userNumbers.length)card.append(diagNode('p','你提供的原清单第 '+item.userNumbers.join('、')+' 条'+(item.userNumbers.length>1?'（重复已合并）':''),'small'));
    const label=diagNode('label',undefined,'weekly-check');const required=document.createElement('input');required.type='checkbox';required.checked=reciteRequired(item);required.addEventListener('change',()=>{if(diagChange(s=>{s.recitation.required[item.id]=required.checked;}))renderRecitations(true);});label.append(required,diagNode('span','纳入我的背诵要求'));card.append(label);
    const progress=diagNode('label','我确认的进度','small');const select=document.createElement('select');select.className='diag-unit-status';select.setAttribute('aria-label','《'+item.title+'》背诵进度');for(const [value,title]of [['none','未开始'],['learning','正在背'],['memorized','能背出来'],['written','已做默写复核']]){const opt=diagNode('option',title);opt.value=value;select.append(opt);}select.value=diagState().recitation.progress[item.id]||'none';select.addEventListener('change',()=>{if(diagChange(s=>{s.recitation.progress[item.id]=select.value;}))renderRecitations(true);});progress.append(select);card.append(progress);
    const details=diagNode('details',undefined,'details');details.open=!!item.rangeNote;details.append(diagNode('summary','背诵范围与来源核对'));
    for(const range of [...new Set(item.userRanges)])details.append(diagNode('p','你提供 / 自行添加的范围：'+range));
    if(item.referenceGroup){details.append(diagNode('p','课标参考（2020版）：'+item.referenceGroup),diagNode('p',item.referenceRange));}
    else details.append(diagNode('p','本条来自学校补充名单；不因未列入所附课标72项就推断不考，也不据此推断全市统一必背。'));
    if(item.rangeNote)details.append(diagNode('p','需核对：'+item.rangeNote,'diag-edition-note'));
    const rangeLabel=diagNode('label','老师确认后的范围（可自行记录）','diag-answer-label');const input=document.createElement('textarea');input.className='diag-answer';input.maxLength=1000;input.setAttribute('aria-label','《'+item.title+'》老师确认范围');input.value=diagState().recitation.ranges?.[item.id]||'';rangeLabel.append(input);details.append(rangeLabel);
    const msg=diagNode('p','','save-state');msg.setAttribute('role','status');details.append(diagButton('保存确认范围',()=>{msg.textContent=diagChange(s=>{s.recitation.ranges||={};s.recitation.ranges[item.id]=input.value;})?'已保存确认范围。':'未保存，请重试。';}),msg);card.append(details);
    if(item.lessonId)card.append(diagButton('查看对应课文与检测题',()=>{const lesson=diagLessons.get(item.lessonId);if(diagChange(s=>{s.book=lesson.bookId;s.grade=diagBooks.get(lesson.bookId).grade;})){$('diag-search').value=lesson.title;diagRenderHome();diagShow('home');}},'secondary'));
    root.append(card);
  }
  if(keepPosition)window.scrollTo({top:previousY});
}
$('diag-mode-lessons').addEventListener('click',()=>renderDiagnostic());
$('diag-mode-recitation').addEventListener('click',()=>renderRecitations());
$('recite-filter').addEventListener('change',()=>renderRecitations());
$('recite-book').addEventListener('change',()=>renderRecitations());
$('recite-search').addEventListener('input',()=>{const pos=$('recite-search').selectionStart;renderRecitations();$('recite-search').focus();if(pos!==null)$('recite-search').setSelectionRange(pos,pos);});
$('recite-add').addEventListener('click',()=>{
  const title=$('recite-custom-title').value.trim(),author=$('recite-custom-author').value.trim(),range=$('recite-custom-range').value.trim();if(!title){$('recite-save-status').textContent='先填写题目名称。';return;}
  if(diagState().recitation.custom.length>=200){$('recite-save-status').textContent='已达到200条自定义上限，请先核对已有条目。';return;}
  const id='custom'+Date.now().toString(36);if(diagChange(s=>{s.recitation.custom.push({id,title,author,range});s.recitation.required[id]=true;})){$('recite-custom-title').value='';$('recite-custom-author').value='';$('recite-custom-range').value='';$('recite-filter').value='required';$('recite-book').value='all';$('recite-search').value='';renderRecitations();$('recite-save-status').textContent='已添加到当前背诵要求。';}
});
const originalTextExport=textExport;
textExport=function(){let text=originalTextExport();const scope=diagScope();text+='\n逐课自测记录（简答含自评）\n';for(const q of scope){const r=diagState().records[q.id];if(r)text+=diagBooks.get(q.bookId).title+'｜'+diagLessons.get(q.lessonId).title+'｜'+q.tag+'｜'+r.lastScore+'/'+r.max+'｜'+diagnosticEngine.evidence(r,key).label+'｜建议复测'+r.due+'\n';}text+='\n我的背诵清单（用户提供与自行确认，不声明统一考试范围）\n';for(const item of reciteItems())if(reciteRequired(item))text+=item.title+'｜'+(diagState().recitation.progress[item.id]||'none')+'｜'+(diagState().recitation.ranges?.[item.id]||item.userRanges.join('；')||item.referenceRange)+'\n';const historical=Object.entries(diagState().records).filter(([id])=>diagLegacy.has(id));if(historical.length){text+='\n旧版单元抽样历史记录\n';for(const [id,r]of historical)text+=id+'｜'+r.lastDate+'｜'+r.lastScore+'/'+r.max+'\n';}return text;};
renderDiagnostic();
