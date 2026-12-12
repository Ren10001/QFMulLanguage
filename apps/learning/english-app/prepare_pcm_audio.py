"""Convert built-in word audio to raw mono PCM for direct AudioTrack playback."""
from pathlib import Path
import json,sys,subprocess,concurrent.futures,hashlib,array
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'tools'))
import imageio_ffmpeg
bank=json.loads((ROOT/'assets/bank.json').read_text(encoding='utf-8'))
out=ROOT/'assets/pcm';out.mkdir(exist_ok=True)
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
def convert(item):
 source=ROOT/'assets/words'/(item['id']+'.ogg');target=out/(item['id']+'.pcm')
 if not target.exists():
  temp=target.with_suffix('.partial')
  subprocess.run([ffmpeg,'-hide_banner','-loglevel','error','-nostdin','-y','-i',str(source),'-map_metadata','-1','-ar','16000','-ac','1','-c:a','pcm_s16le','-f','s16le',str(temp)],check=True,capture_output=True)
  temp.replace(target)
 data=target.read_bytes();samples=array.array('h');samples.frombytes(data)
 assert len(data)%2==0 and len(samples)>1600,item['word']
 assert max(abs(s)for s in samples)>100,item['word']
 return {'id':item['id'],'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'seconds':round(len(samples)/16000,4)}
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=6)as pool:
 for i,result in enumerate(pool.map(convert,bank['items']),1):
  results.append(result)
  if i%500==0:print('PCM audio',i,'/',len(bank['items']),flush=True)
for item in bank['items']:item['audio']='pcm/'+item['id']+'.pcm'
bank['audioFormat']={'encoding':'PCM_SIGNED_16_LE','sampleRate':16000,'channels':1,'bitsPerSample':16,'container':'raw','playback':'Android AudioTrack; AssetManager.open stream'}
(ROOT/'assets/bank.json').write_text(json.dumps(bank,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
(ROOT/'build/pcm-audit.json').write_text(json.dumps({'format':bank['audioFormat'],'files':results,'totalBytes':sum(r['bytes']for r in results)},ensure_ascii=False,indent=2),encoding='utf-8')
print('PASS:',len(results),'non-silent PCM files;',sum(r['bytes']for r in results),'bytes')
