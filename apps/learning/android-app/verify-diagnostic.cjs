const fs=require('node:fs');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const bank=JSON.parse(fs.readFileSync(__dirname+'/diagnostic/curriculum.json','utf8'));
const context={};vm.createContext(context);vm.runInContext(fs.readFileSync(__dirname+'/diagnostic/engine.js','utf8'),context);
const engine=context.DiagnosticEngine;
const units=bank.books.flatMap(b=>b.units),questions=units.flatMap(u=>u.questions);
assert.equal(bank.books.length,6);assert.equal(units.length,41);assert.equal(questions.length,322);
assert.equal(new Set(units.map(u=>u.id)).size,41);assert.equal(new Set(questions.map(q=>q.id)).size,322);
assert.equal(bank.books.slice(0,5).reduce((n,b)=>n+b.units.filter(u=>!u.id.endsWith('p')).length,0),28);
assert.equal(bank.books.slice(0,5).reduce((n,b)=>n+b.units.filter(u=>u.id.endsWith('p')).length,0),5);
assert.equal(bank.books[5].units.length,8);
const lessons=units.flatMap(u=>u.lessons);
assert.equal(lessons.filter(l=>l.bookId!=='r3').length,145);
assert.equal(lessons.filter(l=>l.variant).length,2);
for(const lesson of lessons){assert.ok(lesson.questions.length>=2);for(const q of lesson.questions)assert.equal(q.lessonId,lesson.id);}
for(const [title,bookId,unitId]of [['苏武传','b4','b4u3'],['屈原列传','b4','b4u3'],['玩偶之家（节选）','b4','b4u4'],['大堰河——我的保姆','b5','b5u2'],['茶馆（节选）','b5','b5u2'],['登快阁','b5','b5p'],['春江花月夜','b3','b3p']]){const l=lessons.find(l=>l.title===title);assert.ok(l);assert.equal(l.bookId,bookId);assert.equal(l.unitId,unitId);}
assert.equal(bank.userRecitationList.length,60);assert.equal(bank.recitations.filter(x=>x.userNumbers.length).length,58);
assert.equal(bank.recitations.filter(x=>x.referenceGroup).length,72);
assert.equal(bank.recitations.filter(x=>x.priority).length,10);
assert.deepEqual(bank.recitations.find(x=>x.title==='蜀相').userNumbers,[28,48]);
assert.deepEqual(bank.recitations.find(x=>x.title==='声声慢').userNumbers,[20,58]);
assert.equal(bank.recitations.find(x=>x.title==='琵琶行并序').bookId,'b1');
assert.equal(bank.recitations.find(x=>x.title==='蜀相').bookId,'b5');
assert.equal(bank.recitations.find(x=>x.title==='水龙吟·登建康赏心亭').bookId,null);
assert.ok(bank.recitations.find(x=>x.title==='离骚（节选）').rangeNote.includes('不是')||bank.recitations.find(x=>x.title==='离骚（节选）').rangeNote.includes('两者'));
for(const q of questions){
  assert.ok(q.stem&&q.tag&&q.fix&&q.explanation);
  if(q.type==='mc'){
    assert.equal(q.options.length,4);assert.equal(new Set(q.options).size,4);
    assert.ok(Number.isInteger(q.answer)&&q.answer>=0&&q.answer<4);
    assert.equal(engine.grade(q,q.answer).score,1);
    assert.equal(engine.grade(q,(q.answer+1)%4).score,0);
  }else if(q.type==='fill'){
    assert.ok(q.answers.length);
    for(const answer of q.answers)assert.equal(engine.grade(q,' '+answer+'。 ').score,1);
    assert.equal(engine.grade(q,'并非正确答案').score,0);
  }else{
    assert.equal(q.type,'rubric');assert.equal(q.max,q.rubric.length);
    assert.equal(engine.grade(q,{text:'独立作答',checks:q.rubric.map(()=>true)}).score,q.max);
    assert.equal(engine.grade(q,{text:'独立作答',checks:q.rubric.map(()=>false)}).score,0);
  }
  assert.equal(engine.grade(q,null).score,0);
}
let r=engine.record(null,{score:0,max:1,answer:'不会'},'2026-10-28');
assert.equal(r.due,'2026-10-30');assert.equal(engine.evidence(r,'2026-10-28').gap,true);
r=engine.record(r,{score:1,max:1,answer:'正确'},'2026-10-28');
r=engine.record(r,{score:1,max:1,answer:'重复'},'2026-10-28');
assert.equal(r.passDates.length,1);assert.equal(engine.evidence(r,'2026-10-28').gap,true);
r=engine.record(r,{score:1,max:1,answer:'正确'},'2026-10-30');
assert.equal(r.passDates.length,2);assert.equal(engine.evidence(r,'2026-10-30').kind,'passed');
assert.equal(engine.evidence(r,'2026-10-30').gap,false);assert.equal(r.due,'2026-11-06');
r=engine.record(r,{score:0,max:1,answer:'再次出错'},'2026-11-06');
assert.equal(r.passDates.length,0);assert.equal(engine.evidence(r,'2026-11-06').kind,'weak');
assert.equal(engine.evidence(null,'2026-10-28').gap,false);
const state=JSON.parse(JSON.stringify(engine.initial()));state.records.b1u1q1=r;
assert.equal(engine.validate(state),state);
const bad=JSON.parse(JSON.stringify(state));bad.records.b1u1q1.lastScore=2;
assert.throws(()=>engine.validate(bad));
const bad2=JSON.parse(JSON.stringify(state));bad2.units.b1u1='anything';assert.throws(()=>engine.validate(bad2));
assert.equal(engine.validDate('2026-02-30'),false);
assert.equal(engine.addDays('2026-12-31',2),'2027-01-02');
const v1={version:1,grade:'高二',book:'b4',units:{b4u3:'learned',b4u4:'learning'},records:{b4u4q1:JSON.parse(JSON.stringify(r))},active:{ids:['b4u4q1'],index:0,title:'旧版未完成',results:[]}};
const migrated=JSON.parse(JSON.stringify(engine.migrate(v1)));
assert.equal(migrated.version,2);assert.deepEqual(migrated.records,v1.records);assert.deepEqual(migrated.legacyUnits,v1.units);assert.deepEqual(migrated.legacyActive,v1.active);assert.deepEqual(migrated.lessons,{});assert.equal(migrated.active,null);
migrated.lessons.b4u3l2='learning';migrated.recitation.required.rc001=true;migrated.recitation.progress.rc001='written';migrated.recitation.ranges.rc001='老师确认范围';migrated.recitation.custom.push({id:'custom1',title:'补充篇目',author:'作者',range:'第一段'});assert.equal(engine.validate(migrated),migrated);
const corrupt=JSON.parse(JSON.stringify(migrated));corrupt.recitation.progress.rc001='verified_by_AI';assert.throws(()=>engine.validate(corrupt));
const html=fs.readFileSync(__dirname+'/assets/index.html','utf8');
assert.ok(html.includes('id="tab-diagnostic"'));assert.ok(html.includes('id="today-diagnostic"'));
assert.ok(!/<script\b[^>]*\bsrc=/.test(html));assert.ok(!/<link\b[^>]*\bhref=/.test(html));
const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);assert.equal(new Set(ids).size,ids.length);
console.log('PASS: 145 textbook entries + 8 review tracks, 322 questions; corrected placement, per-lesson linkage; 60 supplied rows -> 58 titles; 72 reference entries; priorities and range warnings; v1 migration preserves historical records; new backup validation; grading and cross-day retests; offline assets.');
