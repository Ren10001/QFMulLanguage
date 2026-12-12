from pathlib import Path
import json,csv,re,zipfile,random,collections,sys,hashlib
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'recitation-app/tools'))
from opencc import OpenCC
cc=OpenCC('t2s')
R=ROOT/'reference';A=ROOT/'assets';A.mkdir(exist_ok=True)
rows=json.loads((R/'curriculum-2025.json').read_text(encoding='utf-8'))
dictionary={r['word'].lower():r for r in csv.DictReader((R/'ecdict.csv').open(encoding='utf-8'))}
def key(s):return re.sub(r'[^a-z0-9]','',s.lower())
FIXES={'humourous':'humorous'}
def splitlabel(label):
 if label=='according (to)':return ['according to']
 if label=='be (am, are, is)':return ['be','am','are','is']
 label=label.replace(' (=',' (').replace('Before the Common Era','before the common era').replace('Common Era','common era')
 parts=re.split(r'[/(),=]',label)
 return [FIXES.get(p.strip(),p.strip()) for p in parts if p.strip()]
members={};curriculum_links=[]
for row in rows:
 words=splitlabel(row['label']);links=[]
 for word in words:
  k=word.lower();members.setdefault(k,{'stage':row['stage'],'rows':[]})['rows'].append(row['number']);links.append(k)
 curriculum_links.append({**row,'words':links})
gk={w for w,r in dictionary.items() if 'gk' in r['tag'].split() and re.fullmatch(r"[a-z][a-z.' -]*",w)}-{'cance'}
allwords=gk|set(members)|{'enable','gather','main','matter','appointment','inventor','invention'}
aliases={'colour':['color'],'centre':['center'],'favourite':['favorite'],'flavour':['flavor'],'honour':['honor'],'humour':['humor'],'neighbour':['neighbor'],'neighbourhood':['neighborhood'],'labour':['labor'],'metre':['meter'],'kilometre':['kilometer'],'millimetre':['millimeter'],'centimetre':['centimeter'],'theatre':['theater'],'organise':['organize'],'organisation':['organization'],'recognise':['recognize'],'realise':['realize'],'criticise':['criticize'],'analyse':['analyze'],'apologise':['apologize'],'civilisation':['civilization'],'programme':['program'],'practise':['practice'],'grey':['gray'],'dialogue':['dialog'],'gramme':['gram'],'yoghurt':['yogurt'],'towards':['toward']}
# Variants share one learning card; gendered words and distinct grammatical forms remain separate.
variant_to_main={v:k for k,values in aliases.items() for v in values}
merged={variant_to_main.get(w,w) for w in allwords};meta={}
for word in merged:
 refs=[m for w,m in members.items() if variant_to_main.get(w,w)==word]
 meta[word]={'stage':min((m['stage'] for m in refs),key=lambda s:['衔接基础','高中必修','选择性必修'].index(s)) if refs else '扩展参考','rows':sorted({n for m in refs for n in m['rows']})}
override=json.loads((ROOT/'teaching.json').read_text(encoding='utf-8')) if (ROOT/'teaching.json').exists() else {}
manual_meanings={'according to':'prep. 根据；按照','artificial intelligence':'n. 人工智能','before the common era':'公元前','common era':'公元','a.m.':'abbr. 上午','p.m.':'abbr. 下午','due to':'prep. 由于；因为','mobile phone':'n. 手机','physical education':'n. 体育（学科）','per cent':'n. 百分之……','ice cream':'n. 冰淇淋','ought to':'modal v. 应该','kung fu':'n. 中国功夫','bean curd':'n. 豆腐','wi-fi':'n. 无线网络连接技术','ai':'abbr. 人工智能','ce':'abbr. 公元','bce':'abbr. 公元前','t-shirt':'n. T恤衫','x-ray':'n. X射线；X光检查','pe':'abbr. 体育（学科）','tv':'abbr. 电视','mr.':'先生（称呼）','mrs.':'夫人；太太（称呼）','ms.':'女士（称呼）'}
def meaning(word,rec):
 text=override.get(word,{}).get('meaning') or manual_meanings.get(word) or (rec or {}).get('translation','')
 text=text.replace('\\r','').replace('\r','').replace('\\n','\n')
 lines=[cc.convert(x).strip().rstrip('\\') for x in text.splitlines() if x.strip()]
 useful=[x for x in lines if not x.startswith('[')]
 return '\n'.join((useful or lines)[:4])
missing=[];items=[]
manual_meanings.update({'café':'n. 咖啡馆；小餐馆','o’clock':'adv. （表示整点）……点钟'})
for index,word in enumerate(sorted(merged),1):
 rec=dictionary.get(word) or dictionary.get(word.replace('é','e').replace('’',"'")) or next((dictionary[v] for v in aliases.get(word,[]) if v in dictionary),None)
 definition=meaning(word,rec)
 if not definition:missing.append(word);continue
 rec=rec or {};exchange=[]
 for token in rec.get('exchange','').split('/'):
  if ':' not in token:continue
  typ,val=token.split(':',1)
  if typ in {'p','d','i','3','r','t','s'} and val!=word and val:exchange.append({'label':{'p':'过去式','d':'过去分词','i':'现在分词','3':'第三人称单数','r':'比较级','t':'最高级','s':'复数'}[typ],'word':val})
 phonetic=override.get(word,{}).get('phonetic')or rec.get('phonetic','').replace('ә','ə').replace("'",'ˈ').replace(':','ː')
 rank=next((int(rec[f])for f in ['frq','bnc']if str(rec.get(f,'')).isdigit()and int(rec[f])>0),999999)
 it={'id':'w'+hashlib.sha256(word.encode()).hexdigest()[:10],'word':word,'aliases':aliases.get(word,[]),'meaning':definition,'phonetic':phonetic,'definition':rec.get('definition','').replace('\\n','\n'),'forms':exchange,'stage':meta[word]['stage'],'curriculumRows':meta[word]['rows'],'rank':rank,'dictionarySource':'ECDICT / MIT','teaching':override.get(word,{})}
 items.append(it)
if missing:
 (R/'missing-meanings.json').write_text(json.dumps(missing,ensure_ascii=False,indent=2),encoding='utf-8');raise RuntimeError(f'{len(missing)} meanings missing: {missing}')
byword={it['word']:it for it in items}
assert all(variant_to_main.get(w,w) in byword for w in members)
# One auditable curriculum row can contain alternative spellings or several separate headwords.
for row in curriculum_links:row['ids']=list(dict.fromkeys(byword[variant_to_main.get(w,w)]['id'] for w in row['words']))
wordnet_examples=collections.defaultdict(list)
for path in (R/'wordnet-data/wordnet').glob('data.*'):
 for line in path.read_text(encoding='utf-8').splitlines():
  if ' | 'not in line or not line[:1].isdigit():continue
  data,gloss=line.split(' | ',1);parts=data.split();count=int(parts[3],16);lemmas=[parts[4+n*2].replace('_',' ') for n in range(count)]
  for example in re.findall(r'"([^"\n]+)"',gloss):
   if not 4<=len(example.split())<=22:continue
   for lemma in lemmas:
    if re.search(r'(?<![a-z])'+re.escape(lemma)+r'(?![a-z])',example,re.I):wordnet_examples[lemma].append(example)
with zipfile.ZipFile(R/'cmn-eng.zip') as z:
 sentences=[]
 for line in z.read('cmn.txt').decode('utf-8').splitlines():
  cols=line.split('\t');
  if len(cols)<3:continue
  en,zh,credit=cols[:3];tokens=re.findall(r"[a-z]+(?:'[a-z]+)?",en.lower())
  if not 4<=len(tokens)<=18 or len(en)>145 or any(x in en.lower() for x in ['kill','suicide','sex','murder','drunk','naked','stupid','idiot','hate you','dead','death','gun','rape','porn','cocaine']):continue
  sentences.append((en,cc.convert(zh),credit,set(tokens)))
 inverted=collections.defaultdict(list)
 for en,zh,credit,tokens in sentences:
  for w in tokens:inverted[w].append((en,zh,credit))
 no_examples=[]
 for it in items:
  t=it['teaching']
  if t.get('example'):
   it['example']={'en':t['example'],'zh':t.get('translation',''),'credit':'本App原创教学例句'};continue
  options=list(inverted.get(it['word'],[]))
  for spelling in it['aliases']:options+=inverted.get(spelling,[])
  if not options:
   for form in it['forms']:options+=inverted.get(form['word'],[])
  if options:
   en,zh,credit=min(options,key=lambda s:abs(len(s[0].split())-9)+len(s[0])*.015+('Tom' in s[0])*1)
   it['example']={'en':en,'zh':zh,'credit':credit+'；经本App简体转换'}
  elif wordnet_examples[it['word']]:
   example=min(wordnet_examples[it['word']],key=lambda s:abs(len(s.split())-9))
   it['example']={'en':example,'zh':'','credit':'Princeton WordNet 3.0 / WordNet License','note':'词典英文语境例句：先结合词义理解，再自行译成中文。'}
  else:no_examples.append(it['word']);it['example']=None
 originals={}
 for line in (ROOT/'contexts.tsv').read_text(encoding='utf-8').splitlines():
  fields=line.split('|')
  if len(fields)>=2:originals[fields[0]]={'en':fields[1],'zh':fields[2] if len(fields)>2 else '', 'credit':'青峰原创教学例句'}
 for it in items:
  if it['example']is None and it['word']in originals:it['example']=originals[it['word']]
 no_examples=[it['word']for it in items if it['example']is None]
 (R/'needs-context.json').write_text(json.dumps(no_examples,ensure_ascii=False,indent=2),encoding='utf-8')
# Four study sections, 40 Lists. These are study priorities, not exam frequency claims.
foundation=sorted([it for it in items if it['stage']=='衔接基础'],key=lambda i:i['rank'])
basic=foundation[:min(600,len(foundation))];basic_ids={i['id']for i in basic}
core=sorted([i for i in items if i['stage']!='扩展参考' and i['id']not in basic_ids],key=lambda i:i['rank'])
extension=sorted([i for i in items if i['stage']=='扩展参考'],key=lambda i:i['rank'])
partitions=[('核心应用',core[:1800],18),('阅读进阶',core[1800:],12),('基础识记',basic,5),('扩展迁移',extension,5)]
lists=[];seq=1;rng=random.Random(20261031)
for label,words,count in partitions:
 rng.shuffle(words)
 for j in range(count):
  chunk=words[len(words)*j//count:len(words)*(j+1)//count]
  groups=[]
  for k in range(0,len(chunk),20):
   group=chunk[k:k+20];gid=f'L{seq:02d}G{k//20+1}'
   groups.append({'id':gid,'name':'Group '+str(k//20+1),'words':[i['id']for i in group]})
   for it in group:it.update(list=seq,group=gid,section=label)
  lists.append({'id':seq,'name':'List '+str(seq),'section':label,'groups':groups,'count':len(chunk)});seq+=1
assert len(lists)==40 and sum(l['count']for l in lists)==len(items)
for it in items:
 it['audio']='words/'+it['id']+'.ogg'
 it['memory']=it['teaching'].get('memory') or ('先读清重音，再遮住单词拼写；不要只看着词卡点“会了”。' if not it['forms'] else '把本词和词形变化放在一起读，再遮住词形，分别写出。')
 it['highlight']=it['teaching'].get('highlight') or (it['forms'][0]['label']+'：'+it['forms'][0]['word'] if it['forms'] else '先掌握中文词义，再做“中文→英文”回忆。')
output={'version':1,'name':'重庆高中英语青峰背诵检查','notice':'覆盖2025年课标附录2主词表（按原文合并写法提取并拆分词形），另含ECDICT高考标签扩展参考词。通用三年词库，不等同于某一教材逐课单词表或重庆独立考试大纲。分区为学习安排，不代表高考命题频次。','items':items,'lists':lists,'curriculumRows':curriculum_links,'statistics':{'total':len(items),'curriculumRows':len(rows),'curriculumCards':sum(bool(i['curriculumRows'])for i in items),'extensions':sum(not i['curriculumRows'] for i in items),'examples':sum(i['example'] is not None for i in items),'noExample':len(no_examples)},'sources':json.loads((R/'sources.json').read_text(encoding='utf-8'))}
(A/'bank.json').write_text(json.dumps(output,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(json.dumps(output['statistics'],ensure_ascii=False));print('Stage counts:',dict(collections.Counter(i['stage']for i in items)));print('Sections:',[(p[0],len(p[1]))for p in partitions]);print('Uncontextualized sample:',no_examples[:100])
