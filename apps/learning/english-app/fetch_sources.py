from pathlib import Path
import urllib.request,json,hashlib,concurrent.futures
ROOT=Path(__file__).resolve().parent
V=ROOT/'reference';V.mkdir(exist_ok=True)
URLS={
 'ecdict.csv':'https://raw.githubusercontent.com/skywind3000/ECDICT/bc015ed2e24a7abef49fc6dbbb7fe32c1dadaf8b/ecdict.csv',
 'ECDICT-LICENSE.txt':'https://raw.githubusercontent.com/skywind3000/ECDICT/bc015ed2e24a7abef49fc6dbbb7fe32c1dadaf8b/LICENSE',
 'cmn-eng.zip':'https://www.manythings.org/anki/cmn-eng.zip',
 'english-standard-2020.pdf':'https://www.pep.com.cn/xw/zt/rjwy/gzkb2020/202205/P020220517522153664167.pdf',
 'english-standard-2025.pdf':'https://cdn.zizzs.com/zixunzhan/普通高中英语课程标准日常修订版（2017年版2025年修订）1762759636958.pdf',
}
def fetch(pair):
 name,url=pair;p=V/name
 if not p.exists():
  from urllib.parse import quote,urlsplit,urlunsplit
  u=urlsplit(url);url=urlunsplit((u.scheme,u.netloc,quote(u.path,safe='/%'),u.query,u.fragment))
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'QingfengStudyBuild/1.0'}),timeout=180) as r,open(p.with_suffix(p.suffix+'.part'),'wb') as out:
    while block:=r.read(1024*1024):out.write(block)
   p.with_suffix(p.suffix+'.part').replace(p)
  except Exception as e:return {'file':name,'url':url,'error':str(e)}
 row={'file':name,'url':url,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()};print(name,row['bytes'],flush=True);return row
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:rows=list(pool.map(fetch,URLS.items()))
(V/'sources.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
for row in rows:
 if 'error'in row:print(row,flush=True)
