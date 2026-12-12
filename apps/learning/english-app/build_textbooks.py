"""Attach PEP 2019 seven-book routes to the stable 1.0 dictionary cards.

Community sheets supply English labels and fallback lexical references; unit boundaries are checked against
publisher-authored PDF pages. Dictionary/new teaching material is kept separate.
"""
from pathlib import Path
import json,re,csv,hashlib,collections,zipfile,sys
ROOT=Path(__file__).resolve().parent;R=ROOT/'reference';P=R/'pep'
sys.path.insert(0,str(ROOT.parent/'recitation-app/tools'))
from opencc import OpenCC
cc=OpenCC('t2s')
bank=json.loads((R/'bank-1.0.0.json').read_text(encoding='utf-8'))
dictionary={r['word'].lower():r for r in csv.DictReader((R/'ecdict.csv').open(encoding='utf-8'))}
# (book ID, title, first label of each unit, reference-name section, PDF page of unit heading)
specs=[
 ('c1','必修第一册',['exchange','teenage','castle','fitness','disaster','billion'],[None,'Chicago','the Eiffel Tower',None,'Ecuador','Korean'],[120,121,121,122,123,125]),
 ('c2','必修第二册',['heritage','poster','blog','Confucius','classical'],['Aswan Dam','Tibetan','the World Wide Web','Wales','Eric Whitacre'],[109,110,111,112,113]),
 ('c3','必修第三册',['lantern','moral','diverse','astronaut','basis'],['Coming-of-Age Day','Peking Union Medical College','San Francisco','Sputnik','Roderick'],[110,111,112,114,115]),
 ('o1','选择性必修第一册',['physiology','phrase','buffet','interaction','hybrid'],['Nobel Prize','Melbourne','Sarek National Park','Brazil','Vietnam'],[114,115,116,117,118]),
 ('o2','选择性必修第二册',['cholera','complex','cuisine','airline','technique'],['Queen Victoria','Rome','Kazak','Halifax','Taylor'],[116,117,118,119,120]),
 ('o3','选择性必修第三册',['precise','tobacco','graph','adversity','drama'],['The Middle Ages','Aristotle','Norway','Ernest Shackleton','Shakespeare'],[114,115,116,117,118]),
 ('o4','选择性必修第四册',['fiction','iconic','tale','parcel','bounce'],['Isaac Asimov','Aborigine','Marco Polo','Papua New Guinea','Marie Curie'],[114,115,116,117,118]),
]
titles={
 'c1':['Welcome Unit','Teenage Life','Travelling Around','Sports and Fitness','Natural Disasters','Languages Around the World'],
 'c2':['Cultural Heritage','Wildlife Protection','The Internet','History and Traditions','Music'],
 'c3':['Festivals and Celebrations','Morals and Virtues','Diverse Cultures','Space Exploration','The Value of Money'],
 'o1':['People of Achievement','Looking into the Future','Fascinating Parks','Body Language','Working the Land'],
 'o2':['Science and Scientists','Bridging Cultures','Food and Culture','Journey Across a Vast Land','First Aid'],
 'o3':['Art','Healthy Lifestyle','Environmental Protection','Adversity and Courage','Poems'],
 'o4':['Science Fiction','Iconic Attractions','Sea Exploration','Sharing','Launching Your Career'],
}
aliases={'commercialise':['commercialize'],'commercialisation':['commercialization'],'fertiliser':['fertilizer'],'moustache':['mustache'],'harbour':['harbor'],'enrol':['enroll'],'backwards':['backward'],'gramme':['gram'],'license':['licence'],'categorise':['categorize'],'rumour':['rumor'],'cosy':['cozy'],'vigour':['vigor'],'diarrhoea':['diarrhea'],'enquire':['inquire'],'résumé':['resume']}
canonical={v:k for k,vs in aliases.items()for v in vs}
lookup={s.lower():i for i in bank['items']for s in [i['word']]+i['aliases']}
new=[];books=[];links=[];reference_names=[]
def expanded(s):
 return re.sub(r'\s+',' ',s.replace('...', ' ').replace('…',' ').replace('sb.', 'somebody').replace('sth.', 'something')).strip()
def make_card(raw,row):
 key=raw.lower();key=canonical.get(key,key)
 existing=lookup.get(key)or lookup.get(raw.lower())
 if not existing and key!='résumé':existing=next((lookup[v]for v in aliases.get(key,[])if v in lookup),None)
 if existing:
  for label in [raw.lower(),key]+aliases.get(key,[]):
   if label!=existing['word']and label not in existing['aliases']:existing['aliases'].append(label)
   lookup[label]=existing
  return existing
 rec=dictionary.get(key)or{};translation=rec.get('translation','').replace('\\n','\n').replace('\\r','').strip()
 meanings=[cc.convert(x).strip()for x in translation.splitlines()if x.strip()and not x.startswith('[')]
 # The public sheet's brief lexical gloss is a fallback, not its examples or audio.
 if not meanings:
  gloss=row[3]if len(row)>3 else row[-1]
  meanings=[cc.convert(x).strip()for x in gloss.splitlines()if x.strip()]
 phonetic=rec.get('phonetic','').replace('ә','ə').replace("'",'ˈ').replace(':','ː')
 if not phonetic and len(row)>2 and row[1].startswith('['):phonetic=row[1].strip('[] /')
 speech=expanded(key)
 aa=list(aliases.get(key,[]))
 if speech!=key:aa += [speech,speech.replace('somebody','someone')]
 forms=[]
 for token in rec.get('exchange','').split('/'):
  if ':'not in token:continue
  kind,value=token.split(':',1)
  if kind in {'p','d','i','3','r','t','s'}and value and value!=key:forms.append({'label':{'p':'过去式','d':'过去分词','i':'现在分词','3':'第三人称单数','r':'比较级','t':'最高级','s':'复数'}[kind],'word':value})
 it={'id':'w'+hashlib.sha256(key.encode()).hexdigest()[:10],'word':key,'aliases':list(dict.fromkeys(aa)),'speech':speech,'meaning':'\n'.join(meanings[:4]),'phonetic':phonetic,'definition':rec.get('definition','').replace('\\n','\n'),'forms':forms,'stage':'教材补充','curriculumRows':[],'rank':999999,'dictionarySource':'ECDICT / MIT'if rec else'人教版词条简义核对；个人学习参考','teaching':{},'example':None,'audio':'words/'+'w'+hashlib.sha256(key.encode()).hexdigest()[:10]+'.ogg','memory':'先听发音，再遮住英文回忆；短语要连同介词和固定结构一起记。','highlight':'短语中的sb.读somebody，sth.读something；省略号不读。'if speech!=key else'本词属于教材同步补充；先掌握本单元含义，再联系词形。'}
 if key=='confucius':it['meaning']='n. 孔子（人名；用于本单元历史文化语境）'
 if key=='artemisinin':it['meaning']='n. 青蒿素';it['phonetic']='ˌɑːtɪˈmiːsɪnɪn'
 if key=='chiwen':it['meaning']='n. 鸱吻（传统建筑屋脊上的装饰构件）';it['phonetic']='';it['speech']='chi wen';it['aliases']+=['chi wen']
 if key=='cm':it['speech']='c m';it['aliases']+=['c m','centimetre','centimeter','centimetres','centimeters'];it['phonetic']='ˌsiː ˈem'
 if key=='bbq':it['speech']='barbecue';it['aliases']+=['barbecue','b b q'];it['phonetic']='ˈbɑːbɪkjuː'
 if key=='iv needle':it['speech']='I V needle';it['aliases']+=['i v needle','intravenous needle']
 if key=='résumé':it['phonetic']='ˈrezjʊmeɪ'
 if key=='sewed':it['phonetic']='səʊd'
 if not it['meaning']:raise ValueError('Missing meaning '+key)
 if it['id']in {i['id']for i in bank['items']}:raise ValueError('ID collision '+key)
 bank['items'].append(it);new.append(it)
 for s in [key]+it['aliases']:lookup[s]=it
 return it

for book_id,title,starts,cuts,pages in specs:
 rows=json.loads((P/('人教版高中英语'+title+'.json')).read_text(encoding='utf-8'))[1:]
 labels=[r[0]for r in rows];offsets=[labels.index(s)for s in starts]+[len(rows)]
 book={'id':book_id,'name':title,'edition':'人教版（2019新教材）','units':[],'sourceFile':'英语'+title+'.pdf'}
 for n,start in enumerate(starts):
  number=n if book_id=='c1'else n+1;uid=f'{book_id}-u{number}';name='Welcome Unit'if number==0 else'Unit '+str(number)
  segment=rows[offsets[n]:offsets[n+1]];cut=next((j for j,r in enumerate(segment)if cuts[n]and r[0]==cuts[n]),len(segment));main=segment[:cut];refs=segment[cut:]
  entries=[]
  for row in main:
   raw=row[0]
   if raw=='from on':continue # Community-sheet extra; publisher page only has "from then on".
   card=make_card(raw,row);card.setdefault('textbooks',[])
   loc={'book':book_id,'bookName':title,'unit':uid,'unitName':name,'title':titles[book_id][n]}
   if loc not in card['textbooks']:card['textbooks'].append(loc)
   entries.append({'label':raw,'id':card['id']});links.append({'book':book_id,'unit':uid,'label':raw,'id':card['id']})
  ids=list(dict.fromkeys(e['id']for e in entries));groups=[{'id':uid+'-g'+str(k//20+1),'name':'Group '+str(k//20+1),'words':ids[k:k+20]}for k in range(0,len(ids),20)]
  ref_labels=[r[0]for r in refs];reference_names.extend({'book':book_id,'unit':uid,'label':r}for r in ref_labels)
  book['units'].append({'id':uid,'name':name,'number':number,'title':titles[book_id][n],'entries':entries,'groups':groups,'count':len(ids),'referenceNames':ref_labels,'sourcePage':pages[n],'printedPage':pages[n]-8,'startLabel':start})
 books.append(book)

# Keep all forty legacy Lists stable for upgrade compatibility, add new cards after them.
for k in range(0,len(new),100):
 seq=41+k//100;chunk=new[k:k+100];groups=[]
 for j in range(0,len(chunk),20):
  group=chunk[j:j+20];gid=f'L{seq:02d}G{j//20+1}';groups.append({'id':gid,'name':'Group '+str(j//20+1),'words':[i['id']for i in group]})
  for it in group:it.update(list=seq,group=gid,section='教材补充')
 bank['lists'].append({'id':seq,'name':'List '+str(seq),'section':'教材补充','groups':groups,'count':len(chunk)})

# General-purpose dictionary senses can be inappropriate in a school unit.
# Prefer independently edited core meanings, never a literal "无" placeholder.
meaning_fixes={}
for line in (ROOT/'pep-meanings.tsv').read_text(encoding='utf-8').splitlines():
 fields=line.split('|')
 if len(fields)==2:meaning_fixes[fields[0]]=fields[1]
for it in bank['items']:
 if it['word']in meaning_fixes:it['meaning']=meaning_fixes[it['word']];it['dictionarySource']='青峰教材语境词义校订；词形与参考音标见原词典来源'
assert all(it['meaning'].strip()not in {'无','暂无','-'}for it in bank['items'])

wordnet=collections.defaultdict(list)
for f in (R/'wordnet-data/wordnet').glob('data.*'):
 for line in f.read_text(encoding='utf-8').splitlines():
  if ' | 'not in line or not line[:1].isdigit():continue
  data,gloss=line.split(' | ',1);parts=data.split();count=int(parts[3],16);lemmas=[parts[4+n*2].replace('_',' ')for n in range(count)]
  for ex in re.findall(r'"([^"\n]+)"',gloss):
   if 4<=len(ex.split())<=22:
    for lemma in lemmas:
     if re.search(r'(?<![a-z])'+re.escape(lemma)+r'(?![a-z])',ex,re.I):wordnet[lemma].append(ex)
with zipfile.ZipFile(R/'cmn-eng.zip')as z:
 corpus=[]
 for line in z.read('cmn.txt').decode('utf-8').splitlines():
  cols=line.split('\t')
  if len(cols)<3:continue
  en,zh,credit=cols[:3]
  if 4<=len(en.split())<=18 and len(en)<145 and not any(s in en.lower()for s in ['kill','suicide','sex','murder','drunk','naked','idiot','porn','rape','cocaine']):corpus.append((en,cc.convert(zh),credit,set(re.findall(r'[a-z]+',en.lower()))))
 inverse=collections.defaultdict(list)
 for en,zh,credit,ts in corpus:
  for t in ts:inverse[t].append((en,zh,credit))
 for it in new:
  key=it['word'];options=[]
  for label in [key]+it['aliases']:
   ts=re.findall(r'[a-z]+',label)
   if not ts:continue
   regex=r'(?<![a-z])'+re.escape(label)+r'(?![a-z])'
   options += [x for x in inverse[ts[0]]if re.search(regex,x[0],re.I)]
  if options:
   en,zh,credit=min(options,key=lambda x:abs(len(x[0].split())-9))
   it['example']={'en':en,'zh':zh,'credit':credit+'；经本App简体转换'}
  elif wordnet[key]:it['example']={'en':min(wordnet[key],key=lambda x:abs(len(x.split())-9)),'zh':'','credit':'Princeton WordNet 3.0 / WordNet License','note':'词典英文语境例句：结合本词含义理解。'}
  else:it['exercise']='用“'+key+'”说一个符合本单元主题的句子，再检查词性、搭配和介词。此处为原创应用任务。'

originals={}
for line in (ROOT/'pep-contexts.tsv').read_text(encoding='utf-8').splitlines():
 fields=line.split('|')
 if len(fields)>=2:originals[fields[0]]={'en':fields[1],'zh':fields[2]if len(fields)>2 else'','credit':'青峰原创教材配套例句（非教材原句、非高考真题）','note':'原创英文语境：结合中文释义理解，再尝试翻译。'}
for it in new:
 if not it['example']and it['word']in originals:it['example']=originals[it['word']];it.pop('exercise',None)

bank['textbooks']=books;bank['version']=2
bank['statistics'].update(total=len(bank['items']),extensions=sum(not i['curriculumRows']for i in bank['items']),examples=sum(bool(i['example'])for i in bank['items']),noExample=sum(not i['example']for i in bank['items']),textbookBooks=len(books),textbookUnits=sum(len(b['units'])for b in books),textbookEntries=len(links),textbookCards=len({l['id']for l in links}),textbookAdded=len(new),textbookReferenceNames=len(reference_names))
bank['notice']='以人教版（2019新教材）必修3册、选择性必修4册的单元词汇为主线；课标主词及扩展词作补充。教材专名参考项另列，不自动计入新词；英美变体和重复词条共享词卡进度。单元边界按教材原页核对；不声明为重庆独立考试大纲。'
bank['textbookSources']={'labels':json.loads((P/'sources.json').read_text(encoding='utf-8')),'pdf':json.loads((P/'pdf-sources.json').read_text(encoding='utf-8')),'boundaryMethod':'逐册核对人教版原教材Words and Expressions in Each Unit标题、单元起始词及页码；不用均分单元。','notices':'教材版权属人民教育出版社等权利人；同步索引用于个人非商业学习，释义与例句来源另列。'}
(ROOT/'assets/bank.json').write_text(json.dumps(bank,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
(P/'mapping.json').write_text(json.dumps({'statistics':bank['statistics'],'books':books,'references':reference_names,'addedWords':[i['word']for i in new]},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(bank['statistics'],ensure_ascii=False));print('New example gaps:',[i['word']for i in new if not i['example']]);print('Missing IPA:',[i['word']for i in new if not i['phonetic']])
