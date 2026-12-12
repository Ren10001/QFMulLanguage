from pathlib import Path
import json,sys,subprocess,array
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'tools'))
import imageio_ffmpeg
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe();bank=json.loads((ROOT/'assets/bank.json').read_text(encoding='utf-8'))
indices=set(range(0,len(bank['items']),max(1,len(bank['items'])//28)))
for word in ['a.m.','p.m.','I','i','enable','café','o’clock','mr.','dvd','wi-fi','cm','bbq','iv needle','chiwen','leave ... alone','résumé','take sb.\'s breath away']:
 for i,item in enumerate(bank['items']):
  if item['word']==word:indices.add(i)
rows=[]
for index in sorted(indices):
 item=bank['items'][index];data=subprocess.run([ffmpeg,'-hide_banner','-loglevel','error','-nostdin','-f','s16le','-ar','16000','-ac','1','-i',str(ROOT/'assets'/item['audio']),'-ar','16000','-ac','1','-f','s16le','-'],check=True,capture_output=True).stdout
 samples=array.array('h');samples.frombytes(data);assert len(samples)>1600,item['word'];assert max(abs(x)for x in samples)>100,item['word']
 rows.append({'word':item['word'],'duration':round(len(samples)/16000,2),'peak':max(abs(x)for x in samples)})
(ROOT/'build/audio-sample-audit.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
print('PASS: '+str(len(rows))+' distributed and special-spelling audio files decode with non-silent PCM; complete bank audio separately checked for presence and package identity.')
