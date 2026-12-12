from pathlib import Path
import urllib.request,json,hashlib,zipfile,tarfile,concurrent.futures
ROOT=Path(__file__).resolve().parent;V=ROOT/'vendor'
def get(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RecitationStudyBuild/1.0'}),timeout=180) as r:return r.read()
release=json.loads(get('https://api.github.com/repos/k2-fsa/sherpa-onnx/releases/tags/v1.12.17'))
assets=[r for r in release['assets'] if r['name'].endswith('.aar')]
print('AAR assets:',[(r['name'],r['size']) for r in assets],flush=True)
asset=next(r for r in assets if r['name']=='sherpa-onnx-static-link-onnxruntime-1.12.17.aar')
URLS={asset['name']:asset['browser_download_url'],
 'sensevoice-int8.tar.bz2':'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2',
 'kotlin-stdlib-1.9.25.jar':'https://repo.maven.apache.org/maven2/org/jetbrains/kotlin/kotlin-stdlib/1.9.25/kotlin-stdlib-1.9.25.jar',
 'SHERPA-LICENSE.txt':'https://raw.githubusercontent.com/k2-fsa/sherpa-onnx/v1.12.17/LICENSE',
 'SENSEVOICE-LICENSE.txt':'https://raw.githubusercontent.com/FunAudioLLM/SenseVoice/main/LICENSE'}
def fetch(pair):
 name,url=pair;p=V/name
 if not p.exists():
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RecitationStudyBuild/1.0'}),timeout=180) as r,open(p.with_suffix(p.suffix+'.part'),'wb') as out:
   while block:=r.read(1024*1024):out.write(block)
  p.with_suffix(p.suffix+'.part').replace(p)
 print(name,p.stat().st_size,flush=True)
 return {'file':name,'url':url,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,URLS.items()))
with zipfile.ZipFile(V/asset['name']) as z:z.extractall(V/'sherpa-cpu')
target=V/'sensevoice';target.mkdir(exist_ok=True)
with tarfile.open(V/'sensevoice-int8.tar.bz2') as t:t.extractall(target,filter='data')
files=list(target.rglob('model.int8.onnx'));assert len(files)==1
with zipfile.ZipFile(ROOT/'assets/model-sense.zip','w',zipfile.ZIP_STORED) as z:
 for name in ['model.int8.onnx','tokens.txt']:z.write(files[0].parent/name,'sensevoice/'+name)
(V/'sense-sources.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('SenseVoice packaged',flush=True)
