from pathlib import Path
import sys,re,json,logging
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'tools'))
logging.getLogger('pypdf').setLevel(logging.ERROR)
from pypdf import PdfReader
reader=PdfReader(ROOT/'reference/english-standard-2025.pdf')
texts=[p.extract_text() for p in reader.pages]
start=next(i for i,t in enumerate(texts)if 'abandon' in t and 'ability' in t)
end=next(i for i,t in enumerate(texts)if i>start and '国   家 COUNTRY' in t)
raw=[];last_heading=''
for page in range(start,end+1):
 for line in texts[page].splitlines():
  line=line.strip()
  if '国' in line and 'COUNTRY' in line:break
  if re.fullmatch('[A-Z]',line):
   if line=='I' and last_heading=='I':raw.append({'line':'I','page':page+1})
   last_heading=line;continue
  if not re.match('[A-Za-z]',line):continue
  if line.startswith(('RELATED','PERSON','COUNTRY')):continue
  raw.append({'line':line,'page':page+1})
entries=[]
for row in raw:
 text=row['line'];count=text.count('*');label=re.sub(r'\*','',text).strip()
 if entries and entries[-1]['raw'].count('(')>entries[-1]['raw'].count(')'):
  entries[-1]['raw']+=' '+text;continue
 entries.append({'raw':text,'page':row['page']})
for n,r in enumerate(entries,1):
 s=r['raw'];stars=s.count('*');s=s.replace('*','').strip();r.update(number=n,label=s,stage=['衔接基础','高中必修','选择性必修'][min(stars,2)])
(ROOT/'reference/curriculum-2025.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2),encoding='utf-8')
print('PDF pages:',start+1,end+1,'rows:',len(entries))
print('First:',entries[:8]);print('Last:',entries[-8:])
print('Complex:',[r['label'] for r in entries if re.search(r'[/()=, .-]',r['label'])])
