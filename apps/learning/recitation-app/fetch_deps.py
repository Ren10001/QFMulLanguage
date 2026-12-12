from pathlib import Path
import urllib.request, json, hashlib, zipfile, concurrent.futures
ROOT=Path(__file__).resolve().parent
VENDOR=ROOT/'vendor'
VENDOR.mkdir(exist_ok=True)
URLS={
 'vosk-android-0.3.75.aar':'https://repo.maven.apache.org/maven2/com/alphacephei/vosk-android/0.3.75/vosk-android-0.3.75.aar',
 'jna-5.18.1.aar':'https://repo.maven.apache.org/maven2/net/java/dev/jna/jna/5.18.1/jna-5.18.1.aar',
 'vosk-model-small-cn-0.22.zip':'https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip',
 'VOSK-LICENSE.txt':'https://raw.githubusercontent.com/alphacep/vosk-api/master/COPYING',
 'JNA-LICENSE.txt':'https://raw.githubusercontent.com/java-native-access/jna/5.18.1/LICENSE',
}
def fetch(pair):
 name,url=pair;p=VENDOR/name
 if not p.exists():
  request=urllib.request.Request(url,headers={'User-Agent':'RecitationStudyBuild/1.0'})
  with urllib.request.urlopen(request,timeout=180) as r,open(p.with_suffix(p.suffix+'.part'),'wb') as out:
   while block:=r.read(1024*1024):out.write(block)
  p.with_suffix(p.suffix+'.part').replace(p)
 return {'file':name,'url':url,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 records=list(pool.map(fetch,URLS.items()))
for name in ['vosk-android-0.3.75.aar','jna-5.18.1.aar']:
 out=VENDOR/name.removesuffix('.aar');out.mkdir(exist_ok=True)
 with zipfile.ZipFile(VENDOR/name) as z:z.extractall(out)
assets=ROOT/'assets';assets.mkdir(exist_ok=True)
# Preserve the original model archive in the APK. The app safely extracts it once locally.
import shutil
shutil.copyfile(VENDOR/'vosk-model-small-cn-0.22.zip',assets/'model.zip')
(VENDOR/'sources.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
for row in records:print(row['file'],row['bytes'],row['sha256'])
