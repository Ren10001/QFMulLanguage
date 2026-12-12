"""Produce the fully inline, offline Android asset from the reviewed training page."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / 'sites' / 'chinese-study-mobile' / 'dist'
html = (SOURCE / 'index.html').read_text(encoding='utf-8')
js = (SOURCE / 'app.js').read_text(encoding='utf-8')
js = js.replace("const KEY = 'cq-chinese-study-v1';", "const KEY = 'cq-chinese-study-v1';\nconst nativeApp = typeof AndroidApp !== 'undefined';")
js = js.replace("JSON.parse(localStorage.getItem(KEY) || '{}')", "JSON.parse((nativeApp ? AndroidApp.readState() : localStorage.getItem(KEY)) || '{}')")
js = js.replace("localStorage.setItem(KEY, JSON.stringify(data));", "if (nativeApp) { if (!AndroidApp.saveState(JSON.stringify(data))) throw new Error('Save failed'); } else localStorage.setItem(KEY, JSON.stringify(data));")
js = js.replace("async () => { const text = textExport(); try", "async () => { const text = textExport(); if (nativeApp) { AndroidApp.copyText(text); $('export-status').textContent = '已复制，可粘贴到备忘录。'; return; } try")
js = js.replace("$('download').addEventListener('click', () => { const url", "$('download').addEventListener('click', () => { if (nativeApp) { AndroidApp.exportBackup(JSON.stringify({format:'cn.study.yuwen.daily',version:1,exportedAt:new Date().toISOString(),data})); $('export-status').textContent = '请在系统窗口选择备份保存位置。'; return; } const url")
js += '''
function validateBackup(envelope) {
  const obj = value => value && typeof value === 'object' && !Array.isArray(value);
  if (!obj(envelope) || envelope.format !== 'cn.study.yuwen.daily' || envelope.version !== 1 || !obj(envelope.data)) throw new Error('Invalid backup');
  const candidate = envelope.data;
  for (const name of ['days','weeks','focus']) if (!obj(candidate[name])) throw new Error('Invalid data');
  for (const name of ['basic','main']) if (candidate.focus[name] !== undefined && typeof candidate.focus[name] !== 'string') throw new Error('Invalid focus');
  for (const [date, item] of Object.entries(candidate.days)) {
    if (!/^\\d{4}-\\d{2}-\\d{2}$/.test(date) || !obj(item)) throw new Error('Invalid day');
    if (item.note !== undefined && typeof item.note !== 'string') throw new Error('Invalid note');
    for (const flag of ['light','sundayTraining']) if (item[flag] !== undefined && typeof item[flag] !== 'boolean') throw new Error('Invalid mode');
    for (const section of ['checks','taskIds']) if (item[section] !== undefined) {
      if (!obj(item[section])) throw new Error('Invalid tasks');
      for (const [mode, value] of Object.entries(item[section])) {
        if (!['normal','light'].includes(mode)) throw new Error('Invalid mode');
        if (section === 'taskIds') { if (!Array.isArray(value) || value.some(id => typeof id !== 'string')) throw new Error('Invalid task list'); }
        else if (!obj(value) || Object.values(value).some(v => typeof v !== 'boolean')) throw new Error('Invalid checks');
      }
    }
  }
  for (const [date, item] of Object.entries(candidate.weeks)) {
    if (!/^\\d{4}-\\d{2}-\\d{2}$/.test(date) || !obj(item)) throw new Error('Invalid week');
    if (item.note !== undefined && typeof item.note !== 'string') throw new Error('Invalid week note');
    for (const flag of ['errors','redo','transfer','timing']) if (item[flag] !== undefined && typeof item[flag] !== 'boolean') throw new Error('Invalid review');
  }
  if (candidate.diagnostic !== undefined) candidate.diagnostic = window.DiagnosticEngine.migrate(candidate.diagnostic);
  return candidate;
}
window.receiveStudyBackup = function(raw) {
  try {
    const restored = validateBackup(JSON.parse(raw));
    const previous = data;
    data = restored;
    if (!persist()) { data = previous; throw new Error('Save failed'); }
    renderToday(); renderReview();
    if (typeof renderDiagnostic === 'function') renderDiagnostic();
    $('export-status').textContent = '备份已恢复，当前记录已更新。';
  } catch (error) { $('export-status').textContent = '未恢复：备份无效或保存失败，原有记录已保留。'; }
};
if (nativeApp) {
  $('download').textContent = '导出备份';
  $('restore').hidden = false;
  $('restore').addEventListener('click', () => AndroidApp.importBackup());
}
'''
html = html.replace('打勾和文字保存在当前设备、当前浏览器中，不会自动同步到其他手机或电脑。清除浏览器数据后可能丢失。可以导出文字备份，粘贴进手机备忘录。', '打勾和笔记保存在本应用内，退出再打开仍会保留，无需登录或联网。卸载应用或清除应用数据会删除记录。可导出 JSON 备份，之后用“恢复备份”导入；“复制记录”适合粘贴进备忘录。')
html = html.replace('记录保存在哪里？', '记录与备份怎么用？')
html = html.replace('<button class="secondary" id="download">下载备份</button>', '<button class="secondary" id="download">导出备份</button><button class="secondary" id="restore" hidden>恢复备份</button>')
html = html.replace('当前浏览器', '当前应用')
js = js.replace('当前浏览器', '当前应用')
html = html.replace('浏览器暂时无法保存记录。当前页面仍可使用，请及时复制备份。', '应用暂时无法保存记录，请及时复制或导出备份。')
html = html.replace('每天完成一个小改进，就够了。', '每天完成一个小改进，就够了。')
html = html.replace('课堂优先 · 作业复用 · 不补堆任务</p>', '课堂优先 · 作业复用 · 不补堆任务</p><p>离线版 1.2.0 · 无需账号</p>')
html = html.replace('<script src="app.js"></script>', '<script>\n' + js + '\n</script>')
html = html.replace('</head>', '<style>.hero{padding-top:22px;padding-bottom:18px}h1{font-size:30px}.top-inner{height:64px}@media(min-width:640px){h1{font-size:40px}}</style></head>')
diagnostic = ROOT / 'diagnostic'
curriculum = (diagnostic / 'curriculum.json').read_text(encoding='utf-8')
diagnostic_js = (diagnostic / 'engine.js').read_text(encoding='utf-8') + '\nwindow.Curriculum=' + curriculum.replace('<', '\\u003c') + ';\n' + (diagnostic / 'app.js').read_text(encoding='utf-8')
diagnostic_tab = '<button class="tab" role="tab" id="tab-diagnostic" aria-controls="diagnostic" aria-selected="false" tabindex="-1" data-tab="diagnostic">教材自测</button>'
html = html.replace('<button class="tab" role="tab" id="tab-week"', diagnostic_tab + '<button class="tab" role="tab" id="tab-week"')
html = html.replace('</main>', (diagnostic / 'panel.html').read_text(encoding='utf-8') + '</main>')
html = html.replace('</head>', '<style>' + (diagnostic / 'style.css').read_text(encoding='utf-8') + '</style></head>')
html = html.replace('</body>', '<script>\n' + diagnostic_js + '\n</script></body>')
html = html.replace('<div class="card"><label class="field-label" for="daily-note">', '<div id="today-diagnostic" class="card diag-inline-card"></div><div class="card"><label class="field-label" for="daily-note">')
html = html.replace('重庆高二 · 语文训练手册', '重庆高中 · 语文训练手册')
(ROOT / 'assets').mkdir(exist_ok=True)
(ROOT / 'assets' / 'index.html').write_text(html, encoding='utf-8')
(ROOT / 'build').mkdir(exist_ok=True)
(ROOT / 'build' / 'offline-app.js').write_text(js, encoding='utf-8')
(ROOT / 'build' / 'diagnostic-bundle.js').write_text(diagnostic_js, encoding='utf-8')
print('Prepared offline app: ' + str(len(html.encode('utf-8'))) + ' bytes, all resources inline')
