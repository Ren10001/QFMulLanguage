'use strict';
(function(root) {
  const isObject = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const datePattern = /^\d{4}-\d{2}-\d{2}$/;
  const safeKey = value => typeof value === 'string' && /^[a-z0-9]+$/i.test(value);
  function initial() { return {version:2,grade:'高二',book:'b3',units:{},lessons:{},records:{},active:null,recitation:{required:{},progress:{},custom:[],ranges:{}}}; }
  function validDate(value) { return typeof value === 'string' && datePattern.test(value) && !Number.isNaN(Date.parse(value+'T12:00:00Z')) && new Date(value+'T12:00:00Z').toISOString().slice(0,10) === value; }
  function addDays(date,n) { const d = new Date(date+'T12:00:00Z'); d.setUTCDate(d.getUTCDate()+n); return d.toISOString().slice(0,10); }
  function normalize(value) { return String(value ?? '').replace(/[\s，。！？、；：,.!?;:“”‘’"'（）()《》<>]/g,'').toLowerCase(); }
  function grade(q,response) {
    if (response === null) return {score:0,max:q.max,answer:'不会 / 跳过'};
    if (q.type === 'mc') return {score: response === q.answer ? 1 : 0,max:1,answer:q.options[response] || ''};
    if (q.type === 'fill') return {score:q.answers.some(a=>normalize(a)===normalize(response))?1:0,max:1,answer:String(response).slice(0,500)};
    if (q.type === 'rubric') return {score:response.checks.filter(Boolean).length,max:q.rubric.length,answer:String(response.text).slice(0,500)};
    throw new Error('Unsupported question');
  }
  function record(previous,result,date) {
    if (!validDate(date) || !Number.isInteger(result.score) || result.score<0 || result.score>result.max) throw new Error('Invalid result');
    const good = result.score === result.max;
    let passDates = good ? [...(previous?.passDates || [])] : [];
    if (good && !passDates.includes(date)) passDates.push(date);
    passDates=passDates.slice(-8);
    return {lastDate:date,lastScore:result.score,max:result.max,answer:result.answer.slice(0,500),hadGap:!!previous?.hadGap || !good,passDates,due:addDays(date,good&&passDates.length>=2?7:2),attempts:[...(previous?.attempts||[]),{date,score:result.score,max:result.max}].slice(-8)};
  }
  function evidence(r,date) {
    if (!r) return {kind:'untested',label:'未检测',gap:false,due:false};
    const gap = r.lastScore<r.max || (r.hadGap && r.passDates.length<2);
    if (r.lastScore<r.max) return {kind:'weak',label:'待补练',gap:true,due:r.due<=date};
    if (r.passDates.length<2) return {kind:'review',label:'初测通过 · 待隔日复测',gap,due:r.due<=date};
    return {kind:'passed',label:'本题复测通过',gap:false,due:r.due<=date};
  }
  function validate(state) {
    if (!isObject(state) || ![1,2].includes(state.version) || !['高一','高二','高三'].includes(state.grade) || !safeKey(state.book) || !isObject(state.units) || !isObject(state.records)) throw new Error('Invalid diagnostic state');
    for (const [id,status] of Object.entries(state.units)) if (!safeKey(id) || !['unlearned','learning','learned'].includes(status)) throw new Error('Invalid study scope');
    if(state.version===2){
      if(!isObject(state.lessons)||!isObject(state.recitation))throw new Error('Invalid lesson state');
      for(const [id,status] of Object.entries(state.lessons))if(!safeKey(id)||!['unlearned','learning','learned'].includes(status))throw new Error('Invalid lesson scope');
      const r=state.recitation;
      if(!isObject(r.required)||!isObject(r.progress)||!Array.isArray(r.custom)||r.custom.length>200)throw new Error('Invalid recitation state');
      for(const [id,value] of Object.entries(r.required))if(!safeKey(id)||typeof value!=='boolean')throw new Error('Invalid required flag');
      for(const [id,value] of Object.entries(r.progress))if(!safeKey(id)||!['none','learning','memorized','written'].includes(value))throw new Error('Invalid recitation progress');
      if(r.ranges!==undefined){if(!isObject(r.ranges))throw new Error('Invalid ranges');for(const [id,value]of Object.entries(r.ranges))if(!safeKey(id)||typeof value!=='string'||value.length>1000)throw new Error('Invalid confirmed range');}
      for(const item of r.custom)if(!isObject(item)||!safeKey(item.id)||typeof item.title!=='string'||!item.title.trim()||item.title.length>100||typeof item.author!=='string'||item.author.length>100||typeof item.range!=='string'||item.range.length>1000)throw new Error('Invalid custom recitation');
    }
    for (const [id,r] of Object.entries(state.records)) {
      if (!safeKey(id) || !isObject(r) || !validDate(r.lastDate) || !validDate(r.due) || typeof r.answer!=='string' || r.answer.length>500 || typeof r.hadGap!=='boolean' || !Number.isInteger(r.max) || r.max<1 || r.max>10 || !Number.isInteger(r.lastScore) || r.lastScore<0 || r.lastScore>r.max || !Array.isArray(r.passDates) || r.passDates.length>8 || r.passDates.some(d=>!validDate(d)) || new Set(r.passDates).size!==r.passDates.length || !Array.isArray(r.attempts) || r.attempts.length>8) throw new Error('Invalid question evidence');
      for (const a of r.attempts) if (!isObject(a)||!validDate(a.date)||!Number.isInteger(a.max)||a.max<1||a.max>10||!Number.isInteger(a.score)||a.score<0||a.score>a.max) throw new Error('Invalid attempts');
    }
    if (state.active!==null && state.active!==undefined) {
      const a=state.active;
      if (!isObject(a)||!Array.isArray(a.ids)||a.ids.length>20||a.ids.some(id=>!safeKey(id))||!Number.isInteger(a.index)||a.index<0||a.index>a.ids.length||typeof a.title!=='string'||a.title.length>100||!Array.isArray(a.results)||a.results.length>20) throw new Error('Invalid active session');
      for(const r of a.results) if(!isObject(r)||!safeKey(r.id)||!Number.isInteger(r.max)||r.max<1||r.max>10||!Number.isInteger(r.score)||r.score<0||r.score>r.max) throw new Error('Invalid session result');
    }
    return state;
  }
  function migrate(state){
    validate(state);
    if(state.version===2)return state;
    return {...state,version:2,lessons:{},recitation:{required:{},progress:{},custom:[],ranges:{}},legacyUnits:{...state.units},legacyActive:state.active||null,active:null,migrationNotice:true};
  }
  root.DiagnosticEngine={initial,validDate,addDays,normalize,grade,record,evidence,validate,migrate};
})(typeof window !== 'undefined' ? window : globalThis);
