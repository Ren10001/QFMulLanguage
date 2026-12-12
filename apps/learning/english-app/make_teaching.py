from pathlib import Path
import json
R=Path(__file__).resolve().parent
DATA='''
enable|vt. 使能够；使有机会|The new library will enable us to read more books.|新图书馆将使我们有机会阅读更多书。|enable sb to do sth 使某人能够做某事|把enable和be able to对照记，注意enable后面接人再接to do。|able:adj. 能够的;ability:n. 能力;enable:vt. 使能够
gather|v. 聚集；收集|Students gather in the hall before the meeting.|开会前学生们聚集在大厅里。|gather information 收集信息|先记“聚在一起”的画面，再联想到收集信息。|gather:v. 聚集;collect:v. 收集;scatter:v. 分散
main|adj. 主要的；最重要的|What is the main idea of this passage?|这篇文章的主旨是什么？|main idea 主旨；mainly 主要地|main是形容词，mainly是副词，不要只靠词尾猜句子中的词性。|main:adj. 主要的;mainly:adv. 主要地
matter|n. 事情；问题；物质；v. 要紧|It does not matter if you make a mistake.|犯错没有关系。|What matters is... 重要的是……|把名词“事情”和动词“要紧”分别放进句子。|matter:v. 要紧;a matter of:……的问题
appointment|n. 预约；约会；任命|I have an appointment with my dentist tomorrow.|我明天预约了看牙医。|make an appointment 预约|先记appoint“任命”，再记appointment；预约看医生用have an appointment。|appoint:v. 任命;appointment:n. 预约；任命
avoid|vt. 避免；避开|We should avoid wasting water at school.|我们在学校应避免浪费水。|avoid doing sth；不用avoid to do|avoid后接名词或动名词，联想avoid wasting water。|avoid:v. 避免;avoid doing:避免做……
invent|vt. 发明；编造|She hopes to invent a machine that saves energy.|她希望发明一台节能机器。|invent 发明；discover 发现原来存在的事物|发明者inventor，发明invention，按词族一起记。|invent:v. 发明;inventor:n. 发明者;invention:n. 发明
inventor|n. 发明者|The young inventor showed us her new machine.|这位年轻的发明者向我们展示了她的新机器。|inventor 发明者；invention 发明|or常见于表示人的名词，但不能据此机械造词。|invent:v. 发明;inventor:n. 发明者;invention:n. 发明
invention|n. 发明；发明物|This useful invention makes cooking easier.|这项有用的发明让烹饪更容易。|invention 发明；discovery 发现|把动作、做事的人、结果连成一张词族图。|invent:v. 发明;inventor:n. 发明者;invention:n. 发明
rise|vi. 上升；升起；增加；n. 上升|The sun rises in the east.|太阳从东方升起。|rise—rose—risen；rise不直接接宾语|rise表示自己升起；raise表示把某物抬高。|rise:vi. 上升;rose:过去式;risen:过去分词
raise|vt. 举起；提高；筹集；抚养|Please raise your hand before you answer.|回答前请举手。|raise—raised—raised；通常接宾语|对比rise和raise：举起你的手，用raise your hand。|raise:vt. 举起;raised:过去式／过去分词;rise:vi. 自己上升
turn|v. 转动；变成；n. 轮流的机会|The leaves turn yellow in autumn.|秋天树叶变黄。|turn down 调低／拒绝；in turn 依次|把turn理解为“转变”，但短语义仍要结合语境核对。|turn:v. 转变;turn down:调低／拒绝;in turn:依次
affect|vt. 影响；使感动|Lack of sleep can affect your memory.|睡眠不足会影响记忆力。|affect多作动词；effect多作名词|把affect your memory和have an effect on成对记。|affect:v. 影响;effect:n. 影响；效果
effect|n. 影响；效果|Reading every day has a positive effect on writing.|每天阅读对写作有积极影响。|have an effect on 对……有影响|effect前常见冠词或形容词，和动词affect区分。|effect:n. 影响;affect:v. 影响
advice|n. 建议；忠告（不可数）|Your advice helped me improve my study plan.|你的建议帮助我改进了学习计划。|a piece of advice；不是an advice|advice是名词，advise是动词；拼写和发音都要区分。|advice:n. 建议;advise:v. 建议
advise|v. 建议；劝告|The doctor advised me to get more sleep.|医生建议我多睡一些。|advise sb to do sth|把advise me to和名词a piece of advice一起回忆。|advise:v. 建议;advice:n. 建议
borrow|v. 借入；借用|May I borrow your dictionary for a day?|我能借用你的词典一天吗？|borrow sth from sb 从某人那里借来|站在借入者一边想borrow，借出者一边用lend。|borrow:v. 借入;lend:v. 借出;keep:v. 保留
lend|v. 借出；借给|Could you lend me your umbrella?|你能把雨伞借给我吗？|lend—lent—lent；lend sth to sb|lend me和borrow from me表示的方向不同。|lend:v. 借出;lent:过去式／过去分词;borrow:v. 借入
despite|prep. 尽管；虽然|They continued the game despite the rain.|尽管下雨，他们仍继续比赛。|despite后接名词或动名词，不接完整从句|对照despite the rain和although it was raining。|despite:prep. 尽管;although:conj. 尽管
although|conj. 虽然；尽管|Although it was cold, we went for a walk.|虽然天气寒冷，我们还是去散步了。|although引导让步从句|不要在同一简单结构中同时用although和but连接主从句。|although:conj. 虽然;despite:prep. 尽管
prefer|vt. 更喜欢；宁愿|I prefer reading to watching television.|比起看电视，我更喜欢阅读。|prefer A to B；prefer doing to doing|to在prefer A to B中是介词，两端结构要对应。|prefer:v. 更喜欢;preference:n. 偏爱
prevent|vt. 防止；阻止|Regular exercise can help prevent illness.|规律锻炼有助于预防疾病。|prevent sb from doing sth|把prevent和from放进同一个句框回忆。|prevent:v. 阻止;prevention:n. 预防
protect|vt. 保护；防护|We should protect forests from damage.|我们应保护森林免受破坏。|protect...from/against...|保护对象和免受的伤害要分别说清。|protect:v. 保护;protection:n. 保护
suggest|vt. 建议；暗示|She suggested taking a short break.|她建议稍作休息。|suggest doing sth；suggestion是可数名词|不要用suggest sb to do作为本义“建议”的常用句型。|suggest:v. 建议;suggestion:n. 建议
consider|v. 考虑；认为|We are considering joining the school team.|我们正考虑加入校队。|consider doing sth 考虑做某事|把consider doing与decide to do分开记。|consider:v. 考虑;consideration:n. 考虑
manage|v. 设法做到；管理|We managed to finish the work on time.|我们设法按时完成了工作。|manage to do 表示设法做成|try强调尝试，manage to强调最终做成。|manage:v. 设法做到;management:n. 管理
remember|v. 记得；记住|Remember to bring your notebook tomorrow.|记得明天带笔记本。|remember to do 尚未做；remember doing 记得做过|将来要做的事用to do，回忆已做的事用doing。|remember:v. 记住;memory:n. 记忆
forget|v. 忘记|I will never forget meeting my first teacher.|我永远不会忘记与启蒙老师见面的经历。|forget to do 忘了要做；forget doing 忘记做过|对照“没做”和“做过却不记得”两个时间位置。|forget:v. 忘记;forgot:过去式;forgotten:过去分词
used|adj. 用过的；（用于固定结构）|I used to walk to school every morning.|我过去每天早晨步行上学。|used to do 过去常常；be used to doing 习惯于|两个结构的to不同，后面分别接原形和名词／动名词。|used to:过去常常;be used to:习惯于
look|v. 看；看起来|I look forward to hearing from you.|我期待收到你的来信。|look forward to doing；to是介词|把to后面的动名词作为检查点。|look:v. 看;look forward to:期待
spend|v. 花费；度过|I spend ten minutes reviewing words every day.|我每天花十分钟复习单词。|spend time doing；spend money on sth|人的花费用spend，物作主语的花费用cost。|spend:v. 花费;spent:过去式／过去分词
cost|v. 花费；n. 费用|This dictionary cost me twenty yuan.|这本词典花了我二十元。|cost—cost—cost；常用物作主语|区分This book cost me与I spent money on this book。|cost:v. 花费;spend:v. 人花费
allow|v. 允许；准许|Our teacher allows us to work in pairs.|老师允许我们两人一组合作。|allow sb to do；allow doing|把“人＋to do”的结构整体记住。|allow:v. 允许;permission:n. 许可
encourage|vt. 鼓励；支持|My friends encouraged me to try again.|朋友们鼓励我再试一次。|encourage sb to do sth|词义记“给勇气”，但不要把这种联想当成严格词源。|encourage:v. 鼓励;courage:n. 勇气;encouragement:n. 鼓励
volunteer|n. 志愿者；v. 自愿做|I volunteer at the local library every Saturday.|我每周六在当地图书馆做志愿服务。|volunteer to do 自愿做|同一单词既可指志愿者，也可作动词。|volunteer:n./v. 志愿者／自愿做;voluntary:adj. 自愿的
responsible|adj. 有责任的；负责的|We are responsible for keeping our classroom clean.|我们有责任保持教室整洁。|be responsible for 对……负责|用responsible for连接职责，再记名词responsibility。|responsible:adj. 负责的;responsibility:n. 责任
opportunity|n. 机会；时机|The trip gave us an opportunity to practise English.|这次旅行给了我们练习英语的机会。|an opportunity to do sth|和chance一起比较常见搭配，不必机械替换所有语境。|opportunity:n. 机会;chance:n. 机会
confidence|n. 信心；信任|Practice will give you more confidence.|练习会让你更有信心。|have confidence in 对……有信心|把confidence与形容词confident对应记。|confidence:n. 信心;confident:adj. 自信的
contribute|v. 捐助；贡献；促成|Everyone can contribute to a cleaner school.|每个人都能为更整洁的校园出力。|contribute to；to后接名词或动名词|to在这里是介词；名词是contribution。|contribute:v. 贡献;contribution:n. 贡献
access|n. 进入；使用权；v. 获取|All students have access to the school library.|所有学生都可以使用学校图书馆。|have access to 可以进入／使用|记“通道”这一核心联想，再放回具体语境。|access:n. 使用权;accessible:adj. 可进入的
download|v. 下载；n. 下载内容|You can download the file before class.|你可以在上课前下载文件。|download下载；upload上传|down表示向下，up表示向上，帮助区分传输方向。|download:v. 下载;upload:v. 上传
app|n. 应用程序|This app helps me review English words.|这个应用帮助我复习英语单词。|app是application的常用简称|不要把缩写和完整词写成不同事物。|app:n. 应用程序;application:n. 应用；申请
bored|adj. 感到无聊的|I felt bored during the long wait.|漫长等待时我感到无聊。|bored人的感受；boring事物令人无聊|描述人的感受和引发感受的事物，要分开选词。|bored:adj. 感到无聊的;boring:adj. 令人无聊的
furnished|adj. 配备家具的|They rented a furnished flat near school.|他们在学校附近租了一套带家具的公寓。|a furnished flat 带家具的公寓|furniture是不可数名词；furnished是形容词。|furnish:v. 配备家具;furniture:n. 家具;furnished:adj. 带家具的
vcd|abbr. 视频光盘|The old VCD contains a recording of our school concert.|这张旧视频光盘保存着学校音乐会的录像。|VCD：video compact disc|这是较早的媒介词，放在扩展区学习。|VCD:视频光盘;DVD:数字视频光盘
'''
data={}
for line in DATA.strip().splitlines():
 fields=line.split('|');assert len(fields)==7,fields
 word,meaning,en,zh,highlight,memory,relations=fields
 data[word]={'meaning':meaning,'example':en,'translation':zh,'highlight':highlight,'memory':memory,'relations':[{'word':x.split(':',1)[0],'label':x.split(':',1)[1]}for x in relations.split(';')]}
IPA='''a.m.|ˌeɪ ˈem
according to|əˈkɔːdɪŋ tuː
app|æp
artificial intelligence|ˌɑːtɪˌfɪʃəl ɪnˈtelɪdʒəns
ballpoint|ˈbɔːlpɔɪnt
barbershop|ˈbɑːbəʃɒp
bce|ˌbiː siː ˈiː
bean curd|ˈbiːn kɜːd
before the common era|bɪˈfɔː ðə ˈkɒmən ˈɪərə
blog|blɒɡ
bored|bɔːd
cd|ˌsiː ˈdiː
ce|ˌsiː ˈiː
common era|ˈkɒmən ˈɪərə
cosy|ˈkəʊzi
crossroads|ˈkrɒsrəʊdz
customs|ˈkʌstəmz
download|ˌdaʊnˈləʊd
dr|ˈdɒktə
due to|ˈdjuː tuː
dvd|ˌdiː viː ˈdiː
firework|ˈfaɪəwɜːk
furnished|ˈfɜːnɪʃt
grandparents|ˈɡrænpeərənts
ice cream|ˌaɪs ˈkriːm
laptop|ˈlæptɒp
mm|ˈmɪlɪmiːtə
online|ˌɒnˈlaɪn
organiser|ˈɔːɡənaɪzə
ought to|ˈɔːt tə
p.m.|ˌpiː ˈem
physical education|ˌfɪzɪkəl edʒuˈkeɪʃən
puzzled|ˈpʌzəld
refreshments|rɪˈfreʃmənts
regards|rɪˈɡɑːdz
repairs|rɪˈpeəz
skillfully|ˈskɪlfəli
sunglasses|ˈsʌnɡlɑːsɪz
theatre|ˈθɪətə
vcd|ˌviː siː ˈdiː
walkman|ˈwɔːkmən
website|ˈwebsaɪt
westerner|ˈwestənə
willingness|ˈwɪlɪŋnəs
workday|ˈwɜːkdeɪ
workforce|ˈwɜːkfɔːs
workmate|ˈwɜːkmeɪt
workplace|ˈwɜːkpleɪs
works|wɜːks
wounded|ˈwuːndɪd'''
for row in IPA.splitlines():
 word,phonetic=row.split('|');data.setdefault(word,{})['phonetic']=phonetic
for word,phonetic in {'enable':'ɪˈneɪbəl','gather':'ˈɡæðə','main':'meɪn','matter':'ˈmætə','appointment':'əˈpɔɪntmənt','avoid':'əˈvɔɪd','invent':'ɪnˈvent','inventor':'ɪnˈventə','invention':'ɪnˈvenʃən','rise':'raɪz','turn':'tɜːn'}.items():data.setdefault(word,{})['phonetic']=phonetic
for word,meaning in {'laptop':'n. 笔记本电脑；便携式电脑','online':'adj. 在线的；联网的\nadv. 在网上','cosy':'adj. 温暖舒适的；惬意的','cd':'abbr. 光盘；激光唱片','dvd':'abbr. 数字视频光盘','mm':'abbr. 毫米（millimetre）'}.items():data.setdefault(word,{})['meaning']=meaning
CORE={
'a':('art. 一（个）；每一（个）（用于辅音音素开头的词前）','ə; eɪ'),
'an':('art. 一（个）（用于元音音素开头的词前）','ən; æn'),
'may':('modal v. 可以；可能；愿（表示祝愿）\nn. 五月（May）','meɪ'),
'will':('modal v. 将；愿意；会\nn. 意志；意愿；遗嘱','wɪl'),
'would':('modal v. 将会；愿意；（will的过去式）','wʊd'),
'can':('modal v. 能够；可以\nn. 罐；金属容器','kæn; kən'),
'could':('modal v. 能；可以；（can的过去式）','kʊd'),
'must':('modal v. 必须；一定（表示推测）','mʌst'),
'shall':('modal v. 将；要；（用于第一人称征求意见等）','ʃæl; ʃəl'),
'should':('modal v. 应该；应当；（shall的过去式）','ʃʊd'),
'be':('v. 是；存在；处于（某状态）\naux. 与其他动词构成进行时或被动语态等','biː'),
'have':('v. 有；吃；喝；经历\naux. 与过去分词构成完成时','hæv; həv'),
'do':('v. 做；干\naux. 用于构成一般现在时或过去时的疑问、否定等','duː; də')}
for word,(meaning,phonetic)in CORE.items():data.setdefault(word,{}).update(meaning=meaning,phonetic=phonetic)
(R/'teaching.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
print('Original teaching notes:',sum(bool(x.get('example'))for x in data.values()))
