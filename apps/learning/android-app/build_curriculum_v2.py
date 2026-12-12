import json,re
from pathlib import Path
from textbook_v2 import CATALOG
from recitation_v2 import USER_ROWS,PRIORITY,REFERENCE_GROUPS,RANGE_NOTES

ROOT=Path(__file__).resolve().parent
def norm(s):return re.sub(r'[\W_]+','',s).lower()
def main():
 old=json.loads((ROOT/'migration/curriculum-1.1.0.json').read_text(encoding='utf-8'))
 oldbooks={b['id']:b for b in old['books']}
 books=[];lessons=[]
 for bid,rows in CATALOG.items():
  base=oldbooks[bid]
  b={k:base[k] for k in ['id','title','grade','term','path']};b['units']=[]
  for uid,utitle,kind,lines in rows:
   u=dict(id=uid,title=utitle,refs='',lessons=[],questions=[])
   for n,line in enumerate(filter(None,(l.strip() for l in lines.strip().splitlines())),1):
    fields=line.split('|');assert len(fields)==7,(uid,n,fields)
    title,author,prompt,answers,task,p1,p2=fields;variant=title.startswith('?');title=title.lstrip('?')
    lid=f'{uid}l{n}'
    tag='文言理解' if kind=='classical' else '诗歌鉴赏' if kind=='poetry' else '文本分析'
    fix=f'回到《{title}》所学文本，找出与本题相关的原句、细节或论证，再独立重答。'
    qs=[dict(id=lid+'q1',type='fill',stem=f'《{title}》：{prompt}',answers=answers.split('/'),explanation='参考关键词：'+answers.replace('/',' / ')+'。这是一道限定关键词的题；其他合理表达可向老师核对。',tag=tag,fix=fix,max=1,lessonId=lid),dict(id=lid+'q2',type='rubric',stem=f'《{title}》：{task}',rubric=[p1,p2],explanation='对照要点逐项核查：答案需要有该篇的具体依据，并解释依据与判断的关系。可以有不同合理表述；本题由你自评，不作语义自动判卷。',tag=tag,fix=fix,max=2,lessonId=lid)]
    lesson=dict(id=lid,title=title,author=author,kind=kind,bookId=bid,unitId=uid,variant=variant,editionNote='人教社2025年公开配套资料出现的印次/目录差异项；是否为本校正文请对照手头教材确认。' if variant else '',questions=qs)
    u['lessons'].append(lesson);u['questions']+=qs;lessons.append(lesson)
   u['refs']='；'.join(l['title'] for l in u['lessons']);b['units'].append(u)
  books.append(b)
 # Preserve review material as its own track. It is not a textbook lesson.
 review=oldbooks['r3']; rb={k:review[k] for k in ['id','title','grade','term','path']};rb['units']=[]
 for ou in review['units']:
  lid=ou['id']+'l1';qs=[]
  for i,q in enumerate(ou['questions'],1):qs.append({**q,'id':lid+'q'+str(i),'lessonId':lid})
  lesson=dict(id=lid,title=ou['title'],author='综合复习',kind='review',bookId='r3',unitId=ou['id'],variant=False,editionNote='',questions=qs)
  rb['units'].append(dict(id=ou['id'],title=ou['title'],refs=ou['refs'],lessons=[lesson],questions=qs));lessons.append(lesson)
 books.append(rb)
 # Preserve old question metadata for historical record display; do not relabel generic
 # 1.1 answers as proof of newly added lesson mastery.
 legacy=[]
 for b in old['books']:
  for u in b['units']:
   for q in u['questions']:legacy.append(dict(**q,book=b['title'],unit=u['title']))
 lookup={norm(l['title']):l for l in lessons}
 def locate(title):
  key=norm(title)
  aliases={'报任安书节选':'报任安书','离骚节选':'离骚节选','琵琶行并序':'琵琶行并序'}
  return lookup.get(aliases.get(key,key))
 recs=[];byname={}
 for group,lines in REFERENCE_GROUPS:
  for line in filter(None,(l.strip() for l in lines.strip().splitlines())):
   title,author,scope=line.split('|');item=dict(id='rc'+str(len(recs)+1).zfill(3),title=title,author=author,referenceGroup=group,referenceRange=scope,userNumbers=[],userRanges=[],priority=False,rangeNote=RANGE_NOTES.get(title,''))
   recs.append(item);byname[norm(title)]=item
 assert len(recs)==72
 userlist=[]
 authors={'大学之道':'《礼记》','人皆有不忍人之心':'《孟子》','五石之瓠':'《庄子》','苏武传':'班固','氓':'《诗经·卫风》','水龙吟·登建康赏心亭':'辛弃疾'}
 for n,line in enumerate(filter(None,(l.strip() for l in USER_ROWS.strip().splitlines())),1):
  title,scope=line.split('|');item=byname.get(norm(title))
  if item is None:
   item=dict(id='ru'+str(n).zfill(3),title=title,author=authors.get(title,locate(title)['author'] if locate(title) else ''),referenceGroup='',referenceRange='',userNumbers=[],userRanges=[],priority=False,rangeNote=RANGE_NOTES.get(title,''));recs.append(item);byname[norm(title)]=item
  item['userNumbers'].append(n);item['userRanges'].append(scope)
  userlist.append(dict(number=n,recitationId=item['id'],title=title,range=scope))
 assert len(userlist)==60
 for item in recs:
  lesson=locate(item['title']);item['lessonId']=lesson['id'] if lesson else None
  item['bookId']=lesson['bookId'] if lesson else None
  item['unitId']=lesson['unitId'] if lesson else None
  item['location']=(oldbooks[lesson['bookId']]['title']+' / '+next(u['title'] for b in books for u in b['units'] if u['id']==lesson['unitId'])) if lesson else '课标/学校补充：不强行归入五册正文'
  item['priority']=norm(item['title']) in {norm(t) for t in PRIORITY}
 assert sum(bool(x['userNumbers']) for x in recs)==58
 data=dict(version=2,checkedAt='2026-10-28',notice='逐课目录以统编人教版常见五册为基础并校正单元归属；人教社公开配套资料与常用目录有个别印次差异，差异条目单独标注，请按手头教材选择。每篇至少2道起步诊断题，不等于全考点覆盖；简答需有原文依据并由学生自评。',books=books,sources=old['sources']+[dict(title='教育部发布的2020年高中语文课标原文（教育局公开PDF）',url='https://jyj.changdu.gov.cn/cdsjyj/c101476/202205/764ee1914e3c45aaba8e372f1b628a34/files/1acfb4938a16408e925ac26bca555e06.pdf')],legacyQuestions=legacy,recitations=recs,userRecitationList=userlist,recitationNotice='本次用户提供60条、去重58篇。保存为用户提供的学校清单，不据此断言重庆高考只考这些篇目。另附已核对的2020版课标72项参考；具体考试与校内背诵要求按老师及正式通知确认。',catalogNotes=['中册第三单元为史传，第四单元为外国文学。','大堰河、再别康桥、一个消逝了的山村、秦腔、茶馆归下册第二单元。','登快阁、临安春雨初霁归下册古诗词诵读；春江花月夜归上册古诗词诵读。','父母与孩子之间的爱、我们的裁缝店及题名不明的过龙门未冒充统编正文；报任安书列入背诵清单的补充范围。'])
 (ROOT/'diagnostic/curriculum.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
 core=[l for l in lessons if l['bookId']!='r3'];print(f'Lesson bank: {len(core)} textbook/practice entries ({sum(l["variant"] for l in core)} marked edition variants), {sum(len(l["questions"]) for l in lessons)} questions; {len(recs)} recitation entries, 60 user rows -> 58 unique.')
if __name__=='__main__':main()
