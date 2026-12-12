from pathlib import Path
import re,zipfile,hashlib,xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT.parent/'android-app'
version=ET.parse(SOURCE/'AndroidManifest.xml').getroot().attrib['{http://schemas.android.com/apk/res/android}versionName']
html=(SOURCE/'assets/index.html').read_text(encoding='utf-8')
html=html.replace('<title>语文 · 每日一练</title>',f'<title>语文每日一练 · 电脑版 {version}</title>')
html=html.replace(f'离线版 {version} · 无需账号',f'电脑离线版 {version} · 无需账号')
html=html.replace('当前应用','当前电脑浏览器')
html=html.replace('打勾和笔记保存在本应用内，退出再打开仍会保留，无需登录或联网。卸载应用或清除应用数据会删除记录。可导出 JSON 备份，之后用“恢复备份”导入；“复制记录”适合粘贴进手机备忘录。','打勾和笔记保存在当前电脑浏览器。请固定文件位置，使用同一浏览器、同一用户配置打开，避免隐私模式；移动或重命名文件、清理浏览器数据可能影响记录。可导出JSON备份，与安卓App手动互导；不会自动跨设备同步。')
# The Android copy uses this punctuation without spaces around JSON.
html=html.replace('打勾和笔记保存在本应用内，退出再打开仍会保留，无需登录或联网。卸载应用或清除应用数据会删除记录。可导出 JSON 备份，之后用“恢复备份”导入；“复制记录”适合粘贴进手机备忘录。'.replace('手机备忘录','备忘录'),'打勾和笔记保存在当前电脑浏览器。请固定文件位置，使用同一浏览器、同一用户配置打开，避免隐私模式；移动或重命名文件、清理浏览器数据可能影响记录。可导出JSON备份，与安卓App手动互导；不会自动跨设备同步。')
html=html.replace('复制记录，粘贴进手机备忘录','复制记录，粘贴进备忘录')
html=html.replace('应用暂时无法保存记录，请及时复制或导出备份。','当前浏览器暂时无法保存记录，请及时复制或导出备份。')
html=html.replace('</head>','<style>@media(min-width:800px){.wrap{max-width:980px}.hero{padding-top:30px}.diag-toolbar button{flex:0 1 auto}.diag-lesson .diag-unit-foot{max-width:500px}.recite-card{max-width:820px}}</style></head>')
html=html.replace('</body>','<script>\n'+(ROOT/'pc-backup.js').read_text(encoding='utf-8')+'\n</script></body>')
name='语文每日一练-PC.html'
(ROOT/name).write_text(html,encoding='utf-8')
readme=f'''语文每日一练 · 电脑版 {version}

1. 将“{name}”放在固定文件夹，用Microsoft Edge或Google Chrome打开。可双击打开，不需要安装APK或登录账号。内容、题库和背诵清单都已内置，可断网使用。
2. 与安卓{version}版内容一致：逐课检测、缺漏报告、背诵清单、每日训练、复盘记录。
3. 记录保存在当前浏览器。请固定文件位置、保持同一浏览器和用户配置，避免隐私模式。移动/重命名文件或清理浏览器数据可能让记录不可见，应先备份。
4. 在“我的复盘”底部展开“记录与备份怎么用？”，使用“导出JSON备份”和“恢复JSON备份”。兼容安卓App的JSON备份；恢复会替换本机记录，请先导出。
5. 手机和电脑的记录不会自动同步。要接续学习，先从一端导出JSON备份，再传到另一端恢复。请以最新备份为准，恢复不是自动合并。
6. “复制记录”用于文字留存，不能替代用于恢复的JSON备份。

入口：教材自测 → 逐课自测 / 背诵清单。
单篇检测是起步诊断，简答由自己按要点核对，不是自动语义判卷。背诵名单原60条去重58篇；范围疑点和老师确认栏照常保留。
'''
(ROOT/'电脑版使用说明.txt').write_text(readme,encoding='utf-8')
with zipfile.ZipFile(ROOT/'语文每日一练-PC离线版.zip','w',zipfile.ZIP_DEFLATED) as z:
 for path in [ROOT/name,ROOT/'电脑版使用说明.txt']:z.write(path,path.name)
(ROOT/'SHA256.txt').write_text(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()+'  '+name+'\n',encoding='utf-8')
print('PC edition:',version,len(html.encode('utf-8')),'bytes; portable HTML and ZIP created')
