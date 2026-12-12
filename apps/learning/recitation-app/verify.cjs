const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const E=require('./ui/engine.js'),bank=JSON.parse(fs.readFileSync(__dirname+'/assets/bank.json','utf8'));
assert.equal(bank.items.length,58);assert.equal(bank.rows.length,60);
assert.deepEqual(bank.items.flatMap(x=>x.userNumbers).sort((a,b)=>a-b),Array.from({length:60},(_,i)=>i+1));
assert.deepEqual(bank.items.find(i=>i.userNumbers.includes(28)).userNumbers,[28,48]);
assert.deepEqual(bank.items.find(i=>i.userNumbers.includes(20)).userNumbers,[20,58]);
for(const i of bank.items){assert.ok(E.chars(i.text).length>=20);assert.equal(E.grade(i.text,i.text).pass,true);assert.ok(i.source.startsWith('https://zh.wikisource.org/'));assert.equal(i.userNumbers.length,i.userRanges.length);}
assert.ok(bank.items.find(i=>i.userNumbers.includes(32)).rangeUnspecified);
const ref='一二三四五六七八九十一二三四五六七八九十';
const exact=E.grade(ref,ref+'，。？！\n');assert.equal(exact.rate,0);assert.equal(exact.pass,true);
let g=E.grade(ref,'甲'+ref.slice(1),5);assert.equal(g.errors,1);assert.equal(g.rate,5);assert.equal(g.pass,true);
assert.equal(E.grade(ref,'甲'+ref.slice(1),4.99).pass,false);
g=E.grade(ref,'甲乙'+ref.slice(2),5);assert.equal(g.pass,false);assert.equal(g.substitutions,2);
g=E.grade(ref,ref.slice(0,-2));assert.equal(g.deletions,2);assert.equal(g.pass,false);
g=E.grade(ref,ref+'甲乙');assert.equal(g.insertions,2);assert.equal(g.pass,false);
assert.equal(E.grade(ref,'').pass,false);assert.equal(E.grade(ref,'').rate,100);
assert.equal(E.grade('静女其姝','静女其书',5).pass,false);
assert.equal(E.grade('静女其姝','静女其书',5,'sound',{姝:['shu'],书:['shu']}).pass,true);
assert.throws(()=>E.grade('','文字'));assert.throws(()=>E.grade(ref,ref,-1));assert.throws(()=>E.grade(ref,ref,31));
assert.throws(()=>E.grade('文'.repeat(4001),'文'));assert.throws(()=>E.grade('文','文'.repeat(8001)));
// Unicode supplementary-plane characters count as one character.
assert.equal(E.grade('𫐓以为轮','𫐓以为轮').referenceLength,4);
const current=E.initial();E.validate(current,bank.items.map(i=>i.id));
assert.throws(()=>E.validate({...current,settings:{...current.settings,threshold:200}},bank.items.map(i=>i.id)));
assert.throws(()=>E.validate({...current,ranges:{unknown:{text:'内容',label:'',confirmed:true}}},bank.items.map(i=>i.id)));
const html=fs.readFileSync(__dirname+'/assets/index.html','utf8');for(const m of html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g))new vm.Script(m[1]);
assert.equal((html.match(/<script[^>]*src=/g)||[]).length,0);assert.ok(!html.includes('speechSynthesis')&&!html.includes('SpeechRecognition'));
const manifest=fs.readFileSync(__dirname+'/AndroidManifest.xml','utf8');assert.ok(manifest.includes('android.permission.RECORD_AUDIO'));assert.ok(!manifest.includes('android.permission.INTERNET'));
console.log('PASS: all 60 original numbers/58 texts, duplicated titles merged; all-text identity; 5% inclusive boundary; deletions/insertions/substitutions; blank and partial recitation; adjustable thresholds; explicit homophone mode; Unicode characters; backup validation; inline JavaScript; no system/network speech API or INTERNET permission.');
