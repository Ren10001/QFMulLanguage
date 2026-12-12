// Exercise the actual offline script against a small DOM and the native storage contract.
const vm = require('node:vm');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const source = fs.readFileSync(__dirname + '/build/offline-app.js', 'utf8');
const html = fs.readFileSync(__dirname + '/assets/index.html', 'utf8');
let saved = '{}', exported = '', copied = '', failSave = false;
let clock = '2026-10-27T10:00:00Z';
class Element {
  constructor(id = '') { this.id = id; this.children = []; this.listeners = {}; this.dataset = {}; this.style = {}; this.value = ''; this.checked = false; this.hidden = false; this.attrs = {}; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute(k,v) { this.attrs[k] = String(v); }
  addEventListener(k,fn) { (this.listeners[k] ||= []).push(fn); }
  fire(k) { for (const fn of this.listeners[k] || []) fn({target:this,preventDefault(){}}); }
  click() { this.fire('click'); }
  focus() {} select() {}
}
function launch() {
  const ids = new Map();
  for (const match of html.matchAll(/\bid="([^"]+)"/g)) ids.set(match[1], new Element(match[1]));
  const get = id => { assert.ok(ids.has(id), 'DOM id exists: ' + id); return ids.get(id); };
  const tabs = ['today','week','plan','review'].map(id => { const element = get('tab-' + id); element.dataset.tab = id; return element; });
  const reviews = ['errors','redo','transfer','timing'].map(id => { const element = new Element(); element.dataset.review = id; return element; });
  class FakeDate extends Date { constructor(...args) { super(...(args.length ? args : [clock])); } static now() { return new Date(clock).getTime(); } }
  const context = { console, Intl, Date: FakeDate, document:{ getElementById:get, createElement:() => new Element(), querySelectorAll:selector => selector === '[data-tab]' ? tabs : selector === '[data-review]' ? reviews : [], addEventListener(){} }, AndroidApp:{ readState:() => saved, saveState:value => { if(failSave) return false; saved = value; return true; }, copyText:value => {copied=value;}, exportBackup:value => {exported=value;}, importBackup(){} }, setInterval(){}, setTimeout(){}, navigator:{}, Blob, URL };
  context.window = context;
  vm.createContext(context);
  vm.runInContext(fs.readFileSync(__dirname + '/diagnostic/engine.js', 'utf8'), context);
  vm.runInContext(source, context);
  return {get,context,run:code => vm.runInContext(code,context)};
}
let app = launch();
assert.equal(app.get('today-title').textContent, '现代文阅读');
assert.equal(app.get('duration').textContent, '20 分钟');
const first = app.get('task-list').children[0].children[0];
first.checked = true; first.fire('change');
assert.equal(JSON.parse(saved).days['2026-10-27'].checks.normal.recall, true);
app.get('daily-note').value = '观点必须对应文本依据。'; app.get('daily-note').fire('input');
app = launch();
assert.equal(app.get('daily-note').value, '观点必须对应文本依据。');
assert.equal(app.get('progress-label').textContent, '1 / 3 步已完成');
app.get('light-mode').click();
assert.equal(app.get('duration').textContent, '10 分钟');
assert.equal(app.get('task-list').children.length, 2);
app.get('normal-mode').click();
assert.equal(app.get('progress-label').textContent, '1 / 3 步已完成');
app.get('download').click();
const backup = JSON.parse(exported);
assert.equal(backup.format, 'cn.study.yuwen.daily');
assert.equal(backup.data.days['2026-10-27'].note, '观点必须对应文本依据。');
app.get('export').click();
assert.match(copied, /观点必须对应文本依据/);
const original = saved;
app.context.receiveStudyBackup('{"format":"wrong","data":{}}');
assert.equal(saved, original);
assert.match(app.get('export-status').textContent, /未恢复/);
const changed = JSON.parse(exported); changed.data.focus.basic = '情境默写';
app.context.receiveStudyBackup(JSON.stringify(changed));
assert.equal(JSON.parse(saved).focus.basic, '情境默写');
assert.equal(app.get('basic-focus').value, '情境默写');
const withDiagnostic = JSON.parse(saved);
withDiagnostic.diagnostic = JSON.parse(JSON.stringify(app.context.DiagnosticEngine.initial()));
withDiagnostic.diagnostic.units.b1u1 = 'learned';
app.context.receiveStudyBackup(JSON.stringify({format:'cn.study.yuwen.daily',version:1,data:withDiagnostic}));
assert.equal(JSON.parse(saved).days['2026-10-27'].note, '观点必须对应文本依据。');
assert.equal(JSON.parse(saved).diagnostic.units.b1u1, 'learned');
const invalidDiagnostic=JSON.parse(saved); invalidDiagnostic.diagnostic.units.b1u1='invalid';
const intact=saved;
app.context.receiveStudyBackup(JSON.stringify({format:'cn.study.yuwen.daily',version:1,data:invalidDiagnostic}));
assert.equal(saved,intact);
const beforeFailure = saved;
failSave = true;
changed.data.focus.basic = '不能保存的改动';
app.context.receiveStudyBackup(JSON.stringify(changed));
assert.equal(saved, beforeFailure);
assert.equal(app.run('data.focus.basic'), '情境默写');
failSave = false;
clock = '2026-10-27T16:01:00Z'; app.run('refreshDate()');
assert.equal(app.get('today-title').textContent, '作文小练习');
assert.equal(app.get('progress-label').textContent, '0 / 3 步已完成');
clock = '2026-11-01T04:00:00Z'; app.run('refreshDate()');
assert.equal(app.get('today-title').textContent, '休息与阅读');
app.get('task-list').children.at(-1).click();
assert.equal(app.get('duration').textContent, '65 分钟');
app.get('light-mode').click();
assert.equal(app.get('duration').textContent, '20 分钟');
assert.equal(app.get('week-range').textContent, '10/26 起的一周');
assert.equal((html.match(/<script\b[^>]*\bsrc=/g) || []).length, 0);
assert.equal((fs.readFileSync(__dirname + '/AndroidManifest.xml','utf8').match(/<uses-permission\b/g)||[]).length, 0);
console.log('PASS: native persistence/relaunch, task checks, mode isolation, native export/copy, valid restore, invalid restore, save failure, China midnight rollover, Sunday scheduling, self-contained assets and no permissions.');
