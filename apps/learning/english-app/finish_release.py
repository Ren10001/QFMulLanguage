from pathlib import Path
import json,csv,shutil
ROOT=Path(__file__).resolve().parent;release=ROOT/'release/v1.1.2'
bank=json.loads((ROOT/'assets/bank.json').read_text(encoding='utf-8'))
stats=bank['statistics']
release.mkdir(parents=True,exist_ok=True)
guide=f'''重庆高中英语青峰背诵检查 1.1.2

安装：将APK传到安卓手机，在文件管理器中打开并按系统提示安装。支持安卓8.0及以上、现代Android System WebView。可与语文App一起安装，记录各自保存。

发音修复：1.1.2改用单个内置音频包，首次复制并校验到本App私有目录，再通过ZIP索引读取，不再逐个通过AssetManager打开子目录里的音频。若系统资产读取失败，自动尝试从自身安装包直接读取。音频包SHA256、长度和索引均在本机核对，所有语音离线可用。

先验证：配套“青峰英语发音验证”小包约0.28MB，不修改正式版记录。依次点①提示音、②英语exchange、③中文鼓励，确认实际能听到；三个按钮采用与正式版相同的音频读写代码。验证成功后再安装完整版，避免反复下载大包。验证包不申请联网或麦克风权限。

完整版测试：进入“我的进度→发音测试”。“只测试提示音”不读取音频文件；“测试英语与中文发音”校验音频包后依次播放。首次需约103MB可用空间准备私有音频包；若仍失败，页面会显示阶段、异常类型和A_PACK或A_WRITE等代码。请反馈完整提示。直接覆盖安装，勿先卸载旧版。

首次打开：词库、全部单词音频和识别模型已内置，不需要再下载。建议预留至少1GB空间，等待本机模型解压完成。

每天使用：
1. 今日任务：先在“我的进度→学习计划”选择正在学习的册次和起始单元，再复习到期词、学习新词。默认以人教新教材顺序新增；默认高二为每学习日15个新词、复习最多45个，周一至周六新增，周日只复习；均可调整。
2. 词库目录：默认打开“人教教材同步”：必修3册＋选择性必修4册，共36个单元（含Welcome Unit）。可按册次、单元选组学习，每组最多20张词卡；另有乱序List复习。全库检索支持英文、中文、词形、List或学习状态。
3. 学习词卡：图形关系、词义、例句、重点、词形与记忆提示。浏览只记“看过”。可收藏、记个人笔记、听词或连续听一组。
4. 背诵检查：看中文默写、听音拼写、看中文回忆英文并录音。按本组目标词回忆，相近义词不自动替代目标词。英美拼写变体按词卡列出的范围接受。
5. 语音背完点结束，在手机本地识别并按词对照。默认词错误率≤5%通过，可改0%—30%；20词允许1个错误词次。整组通过时，错词仍需复习；漏词不增加当天完成量。
6. 回听核对误识别，可修正识别稿；原始成绩保留，人工修正不自动增加掌握次数。看英文跟读仅作练习。空录音不通过，不刷完成量。

如何按量按时：
人教教材路线从所选单元依次学到选择性必修第四册，重复词和英美变体共享词卡进度。此前已经学过的词，即使不在新起始单元之后，也继续安排到期复习。册次不强制绑定年级或学期，按学校进度选择。新词和复习额度可自定，设初轮完成日，每周选择新增词的学习日。系统显示预计初轮完成日和积压复习；目标日前容量不足会提示调整。修改计划次日生效，今日清单固定。可开启本地通知提醒，通知需要手机授权，系统节电调度可能延后。

检查过不等于掌握。独立答对后按1、3、7、14、30、60天安排复习；同一天重复不会增加跨日次数，答错后重新积累。三个不同日期独立答对才显示跨日稳定复现。

词库：{stats['total']}张单词及短语卡，其中教材词条（含变体和重复）{stats['textbookEntries']}条合并为{stats['textbookCards']}张教材同步词卡。新增{stats['textbookAdded']}张教材补充卡，保留1.0版全部4218张词卡ID与前40个乱序List。教材单元专名参考{stats['textbookReferenceNames']}项另列，不自动计入每日新词。教材路线不等同于重庆独立高考大纲，也不替代学校老师确定的范围。每词均有释义、语境例句、内置离线音频；单词配音标参考，部分短语与专名未列IPA，请听内置读音。部分新增原创例句仅有英文，用于自主理解与翻译；均不标作教材原句或高考真题。

短语检查：请按卡片目标词组朗读；sb.读somebody（也接受someone），sth.读something，省略号停顿、不读。不要自行替换成任意人名或例句；本检查核对目标词组，而非评判自由造句。

升级：本版与1.0、1.1版同包名、同签名。可直接覆盖安装，请勿先卸载；原记录会保留并补上教材设置。当日已经生成的清单保持不变，教材新顺序从下一天生效。升级前可先导出JSON备份；1.0版备份可恢复到本版。

保存：我的进度中可导出/恢复本英语App的JSON备份，上限12MB，不含音频。恢复会替换当前数据，不会合并，也不与语文App自动同步。卸载或清除应用数据前先备份。

隐私：不含联网权限，语音在本地处理。临时录音供本次回听，下一次录音、重开App或手动删除时移除；切到后台会中断本次检查。通知提醒可随时关闭。

验证与限制：内容、分组、判分临界值、每日计划、复习、备份、内置文件、APK签名和本地库已检查；用真实离线模型运行了20词合成录音测试。尚未在实体安卓手机完成麦克风、通知与性能实测。语音转写可能听错，不能代替真人发音测评。请遵守学校手机使用规定，不以额外训练挤占睡眠。
'''
(release/'安装与使用说明.txt').write_text(guide,encoding='utf-8')
with (release/'全部词卡目录.csv').open('w',encoding='utf-8-sig',newline='')as f:
 writer=csv.writer(f);writer.writerow(['词卡ID','英文','英美变体','音标参考','中文词义','课标层级','分区','List','Group','例句','译文或提示','例句出处'])
 for it in sorted(bank['items'],key=lambda i:(i['list'],int(i['group'].split('G')[1]),i['word'])):writer.writerow([it['id'],it['word'],' / '.join(it['aliases']),it['phonetic'],it['meaning'],it['stage'],it['section'],it['list'],it['group'],it['example']['en'],it['example']['zh']or'英文理解练习',it['example']['credit']])
with (release/'人教教材单元目录.csv').open('w',encoding='utf-8-sig',newline='')as f:
 writer=csv.writer(f);writer.writerow(['册次','单元','主题','Group','词条','英文目标','词卡ID','是否教材补充'])
 byid={i['id']:i for i in bank['items']}
 for book in bank['textbooks']:
  for unit in book['units']:
   for group in unit['groups']:
    for cardid in group['words']:
     it=byid[cardid];writer.writerow([book['name'],unit['name'],unit['title'],group['name'],' / '.join(e['label']for e in unit['entries']if e['id']==cardid),it['word'],cardid,it['stage']=='教材补充'])
shutil.copyfile(ROOT/'README.md',release/'详细说明.md')
print('Prepared 1.1 guide, vocabulary directory and PEP unit directory')
