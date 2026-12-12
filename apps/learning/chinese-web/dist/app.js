'use strict';
const KEY = 'cq-chinese-study-v1';
const $ = id => document.getElementById(id);
let data;
let storageOK = true;
try { data = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { data = {}; storageOK = false; }
if (!data || typeof data !== 'object' || Array.isArray(data)) data = {};
for (const k of ['days', 'weeks', 'focus']) if (!data[k] || typeof data[k] !== 'object' || Array.isArray(data[k])) data[k] = {};
function persist() { try { localStorage.setItem(KEY, JSON.stringify(data)); } catch { storageOK = false; } $('storage-warning').hidden = storageOK; return storageOK; }
function chinaDate(date = new Date()) { return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit' }).format(date); }
function fromKey(key) { return new Date(key + 'T12:00:00+08:00'); }
function dateParts(key) { const d = new Date(key + 'T12:00:00Z'); return { month: d.getUTCMonth() + 1, day: d.getUTCDate(), weekday: d.getUTCDay() }; }
function weekStart(key) { const d = new Date(key + 'T12:00:00Z'); const n = d.getUTCDay(); d.setUTCDate(d.getUTCDate() - ((n + 6) % 7)); return d.toISOString().slice(0, 10); }
const dayNames = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];
const plans = {
  1: { name: '文言文', subtitle: '把句子读懂，再把意思译准。', steps: ['从本周课文或作业中选两个句子，独立翻译。', '核对主语、关键动词、否定词和省略内容。', '记下一个容易误解的词义。'], standard: '能说明关键字在这句话里的意思，译文完整、通顺。' },
  2: { name: '现代文阅读', subtitle: '每一个判断，都回到文本里。', steps: ['用课堂或作业中已读过的文章，精答一道简答题。', '圈清任务词：概括、分析、比较，还是评价。', '给答案的每一点找到原文依据。'], standard: '答案回应了题目，每一点都能找到文本依据。' },
  3: { name: '作文小练习', subtitle: '一次练好一个观点，或一段分析。', steps: ['二选一：审一道题，列中心观点和三个段落要点；或修改旧作文的一段。', '检查观点是否扣住材料与写作任务。', '修改段落时，补清“这个例子为什么支持观点”。'], standard: '观点扣题，例子和分析能连起来。' },
  4: { name: '古诗词', subtitle: '先读懂诗句，再说清情感。', steps: ['选课堂或作业中的一首诗，先说清句意。', '完成一道赏析题，回到具体诗句找依据。', '检查有没有说明什么景、什么情、怎样体现。'], standard: '能结合诗句说明情感或效果，而不只写术语。' },
  5: { name: '本周弱项', subtitle: '再做一次，看看是否真的掌握。', steps: ['从周一、周二的错题中选一道，遮住答案重答。', '说明上次错在哪里，这次如何改正。', '如果已经掌握，换一道同类新题验证。'], standard: '独立答出关键依据，知道自己改对了哪一步。' },
  6: { name: '完整作文', subtitle: '把审题、论证和表达连成一篇文章。', steps: ['用学校布置的作文题完成一篇文章，含审题、提纲和检查。', '只抓一个主要问题：扣题、论证或结构。', '写下下一次最需要改的一点。'], standard: '完成一篇完整作文，并明确一个可修改的问题。' },
  0: { name: '休息与阅读', subtitle: '给这一周留一点余地。', steps: ['周末训练只安排一天，另一天休息或自由阅读。', '若周六没练，可今天补上一次周末训练；不累加。'], standard: '合理安排休息；需要时把周末训练移到今天。' }
};
let key = chinaDate();
let weekday = dateParts(key).weekday;
function dayState() { if (!data.days[key] || typeof data.days[key] !== 'object') data.days[key] = {}; return data.days[key]; }
function weeklyState() { const wk = weekStart(key); if (!data.weeks[wk] || typeof data.weeks[wk] !== 'object') data.weeks[wk] = {}; return data.weeks[wk]; }
function currentPlan() { return plans[weekday === 0 && dayState().sundayTraining ? 6 : weekday]; }
function taskSpec() {
  const day = dayState(); const weekend = weekday === 6 || weekday === 0; const sundayOff = weekday === 0 && !day.sundayTraining;
  if (sundayOff) return [{ id: 'rest', title: '今天留给休息与阅读', time: '自由安排', desc: '周末只做一次训练。如果周六已完成，今天无需继续打卡。' }];
  if (day.light) return weekend ? [{ id: 'light-review', title: '复盘本周一个主要问题', time: '20分钟', desc: '选一道错题或一段作文重看，重写关键部分，记下下周的改进动作。' }] : [{ id: 'light-recall', title: '闭书回忆', time: '5分钟', desc: '默写近期易错句，或回忆文言词义，再核对。' }, { id: 'light-fix', title: '订正一道题', time: '5分钟', desc: '找到错误原因，遮住答案，自己重写关键部分。' }];
  if (weekend) return [{ id: 'essay', title: '完成一篇完整作文', time: '55分钟', desc: '优先完成学校布置的作文，包含审题、提纲、写作和检查。' }, { id: 'essay-review', title: '检查并修改一个主要问题', time: '10分钟', desc: '从扣题、论证、结构中只选一项，写下具体修改点。已有校内整卷考试，可改做考后复盘。' }];
  const p = currentPlan();
  return [{ id: 'recall', title: '闭书回忆，再核对', time: '5分钟', desc: '默写近期易错句，或回忆文言词义。会背之后，还要写得准确。' }, { id: 'practice', title: p.name + '专项', time: '10分钟', desc: p.steps.join(' ') }, { id: 'fix', title: '订正，自己重写', time: '5分钟', desc: '找到错误原因，遮住答案重写关键部分。长材料分两天，时间到就收尾。' }];
}
function completion(record) { if (!record) return { done: 0, total: 0 }; const mode = record.light ? 'light' : 'normal'; const list = record.taskIds?.[mode] || []; return { done: list.filter(id => record.checks?.[mode]?.[id]).length, total: list.length }; }
function updateProgress() { const c = completion(dayState()); const percent = c.total ? Math.round(c.done / c.total * 100) : 0; $('progress-label').textContent = c.done + ' / ' + c.total + ' 步已完成'; $('progress-percent').textContent = percent + '%'; $('progress-fill').style.width = percent + '%'; $('progressbar').setAttribute('aria-valuenow', percent); $('complete-msg').hidden = c.done !== c.total || !c.total || (weekday === 0 && !dayState().sundayTraining); renderHistory(); }
function renderToday() {
  const d = dateParts(key); const day = dayState(); const plan = currentPlan(); const light = !!day.light; const off = weekday === 0 && !day.sundayTraining;
  $('date-label').textContent = d.month + '月' + d.day + '日 · ' + dayNames[weekday];
  $('today-kicker').textContent = off ? '留一点空白，也是一种安排' : (weekday === 0 || weekday === 6 ? '周末 · 把一篇文章写完整' : '今天只专注这一件事');
  $('today-title').textContent = plan.name;
  $('today-subtitle').textContent = plan.subtitle;
  $('duration').textContent = off ? '自由安排' : (light ? (weekday === 6 || weekday === 0 ? '20 分钟' : '10 分钟') : (weekday === 6 || weekday === 0 ? '65 分钟' : '20 分钟'));
  $('normal-mode').setAttribute('aria-pressed', !light); $('light-mode').setAttribute('aria-pressed', light);
  $('normal-mode').disabled = off; $('light-mode').disabled = off;
  const tasks = taskSpec(); const mode = light ? 'light' : 'normal'; day.taskIds ||= {}; day.taskIds[mode] = tasks.map(t => t.id); day.checks ||= {}; day.checks[mode] ||= {};
  $('task-list').replaceChildren();
  for (const task of tasks) { const label = document.createElement('label'); label.className = 'step'; const input = document.createElement('input'); input.type = 'checkbox'; input.checked = !!day.checks[mode][task.id]; const box = document.createElement('span'); box.className = 'check'; box.textContent = '✓'; box.setAttribute('aria-hidden', 'true'); const content = document.createElement('span'); const title = document.createElement('span'); title.className = 'step-title'; title.textContent = task.title; const time = document.createElement('span'); time.className = 'step-time'; time.textContent = task.time; title.append(time); const desc = document.createElement('span'); desc.className = 'step-desc'; desc.textContent = task.desc; content.append(title, desc); label.append(input, box, content); input.addEventListener('change', () => { day.checks[mode][task.id] = input.checked; persist(); updateProgress(); }); $('task-list').append(label); }
  if (off) { const b = document.createElement('button'); b.className = 'secondary'; b.textContent = '周六未练，把周末训练移到今天'; b.addEventListener('click', () => { day.sundayTraining = true; persist(); renderToday(); }); $('task-list').append(b); }
  else if (weekday === 0) { const b = document.createElement('button'); b.className = 'secondary'; b.textContent = '今天改为休息'; b.addEventListener('click', () => { day.sundayTraining = false; persist(); renderToday(); }); $('task-list').append(b); }
  $('standard').textContent = light && !off ? '能说清一个错误原因，并独立改正关键部分。' : plan.standard;
  $('day-notice').textContent = off ? '周末任选一天训练即可，不把漏做任务累加。' : '学校已有作业直接纳入，不重复加量。漏做不补堆，第二天接着执行。';
  $('daily-note').value = day.note || ''; $('daily-save').textContent = storageOK ? '自动保存在当前浏览器' : '暂时无法保存，请及时复制备份';
  updateProgress();
}
function renderWeek() { const root = $('week-cards'); for (const n of [1, 2, 3, 4, 5, 6, 0]) { const p = plans[n]; const card = document.createElement('article'); card.className = 'card day-card'; const header = document.createElement('div'); header.className = 'day-heading'; const no = document.createElement('span'); no.className = 'day-no'; no.textContent = n === 0 ? '07' : '0' + n; const title = document.createElement('h3'); title.textContent = dayNames[n] + ' · ' + p.name; const tag = document.createElement('span'); tag.className = 'mini-tag'; tag.textContent = n === 0 ? '可与周六互换' : n === 6 ? '65分钟' : '20分钟'; header.append(no, title, tag); const list = document.createElement('ol'); for (const text of p.steps) { const li = document.createElement('li'); li.textContent = text; list.append(li); } const standard = document.createElement('p'); standard.className = 'small'; standard.textContent = '练到位：' + p.standard; card.append(header, list, standard); root.append(card); } }
function renderHistory() { const root = $('history'); root.replaceChildren(); const entries = Object.entries(data.days).filter(([k, v]) => /^\d{4}-\d{2}-\d{2}$/.test(k) && (v.note || completion(v).done)).sort(([a], [b]) => b.localeCompare(a)).slice(0, 7); if (!entries.length) { const p = document.createElement('p'); p.className = 'empty'; p.textContent = '完成第一步，或记下一次改进，这里就会留下记录。'; root.append(p); return; } for (const [k, v] of entries) { const row = document.createElement('div'); row.className = 'history-row'; const a = document.createElement('div'); const p = dateParts(k); a.textContent = p.month + '月' + p.day + '日 · ' + (v.note || '已完成一次练习'); const b = document.createElement('span'); const c = completion(v); b.textContent = c.done + '/' + c.total; row.append(a, b); root.append(row); } }
function renderReview() { $('basic-focus').value = data.focus.basic || ''; $('main-focus').value = data.focus.main || ''; const wk = weeklyState(); $('weekly-note').value = wk.note || ''; document.querySelectorAll('[data-review]').forEach(input => { input.checked = !!wk[input.dataset.review]; }); const p = dateParts(weekStart(key)); $('week-range').textContent = p.month + '/' + p.day + ' 起的一周'; renderHistory(); }
function textExport() { let text = '语文 · 每日一练｜训练记录\n\n基础薄弱项：' + (data.focus.basic || '未填写') + '\n主要失分项：' + (data.focus.main || '未填写') + '\n'; for (const [k, v] of Object.entries(data.days).sort(([a], [b]) => a.localeCompare(b))) { const c = completion(v); if (v.note || c.done) text += '\n' + k + '｜' + (v.light ? '减量版' : '常规') + '｜完成' + c.done + '/' + c.total + '\n' + (v.note || '未填写改进记录') + '\n'; } for (const [k, v] of Object.entries(data.weeks).sort(([a], [b]) => a.localeCompare(b))) { text += '\n本周 ' + k + '\n减少重复错误：' + (!!v.errors ? '已检查' : '待检查') + '\n独立重答：' + (!!v.redo ? '已检查' : '待检查') + '\n新题迁移：' + (!!v.transfer ? '已检查' : '待检查') + '\n实际用时：' + (!!v.timing ? '已检查' : '待检查') + '\n下周重点：' + (v.note || '未填写') + '\n'; } return text; }
function activateTab(id) { document.querySelectorAll('[data-tab]').forEach(b => { const active = b.dataset.tab === id; b.setAttribute('aria-selected', active); b.tabIndex = active ? 0 : -1; $(b.dataset.tab).hidden = !active; }); if (id === 'review') renderReview(); }
document.querySelectorAll('[data-tab]').forEach((button, i, all) => { button.addEventListener('click', () => activateTab(button.dataset.tab)); button.addEventListener('keydown', event => { let next; if (event.key === 'ArrowRight') next = (i + 1) % all.length; if (event.key === 'ArrowLeft') next = (i + all.length - 1) % all.length; if (event.key === 'Home') next = 0; if (event.key === 'End') next = all.length - 1; if (next !== undefined) { event.preventDefault(); all[next].focus(); activateTab(all[next].dataset.tab); } }); });
$('normal-mode').addEventListener('click', () => { dayState().light = false; persist(); renderToday(); });
$('light-mode').addEventListener('click', () => { dayState().light = true; persist(); renderToday(); });
$('daily-note').addEventListener('input', event => { dayState().note = event.target.value; $('daily-save').textContent = persist() ? '已保存到当前浏览器' : '暂时无法保存，请及时复制备份'; renderHistory(); });
for (const [id, name] of [['basic-focus', 'basic'], ['main-focus', 'main']]) $(id).addEventListener('input', event => { data.focus[name] = event.target.value; $('focus-save').textContent = persist() ? '已保存，连续练两周再调整' : '暂时无法保存，请及时复制备份'; });
document.querySelectorAll('[data-review]').forEach(input => input.addEventListener('change', () => { weeklyState()[input.dataset.review] = input.checked; persist(); }));
$('weekly-note').addEventListener('input', event => { weeklyState().note = event.target.value; $('weekly-save').textContent = persist() ? '本周复盘已保存' : '暂时无法保存，请及时复制备份'; });
$('export').addEventListener('click', async () => { const text = textExport(); try { await navigator.clipboard.writeText(text); $('export-status').textContent = '已复制，可粘贴到手机备忘录。'; } catch { $('export-fallback').hidden = false; $('export-fallback').value = text; $('export-fallback').focus(); $('export-fallback').select(); $('export-status').textContent = '请长按下方文字，选择全选并复制。'; } });
$('download').addEventListener('click', () => { const url = URL.createObjectURL(new Blob([textExport()], { type: 'text/plain;charset=utf-8' })); const a = document.createElement('a'); a.href = url; a.download = '语文训练记录-' + key + '.txt'; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000); $('export-status').textContent = '已发起下载；如浏览器未下载，请使用复制记录。'; });
function refreshDate() { const next = chinaDate(); if (next !== key) { key = next; weekday = dateParts(key).weekday; renderToday(); renderReview(); } }
document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshDate(); });
setInterval(refreshDate, 30000);
renderWeek(); renderToday(); renderReview(); $('storage-warning').hidden = storageOK;
