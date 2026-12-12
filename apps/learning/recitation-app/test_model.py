from pathlib import Path
import sys,zipfile,wave,audioop,json,time
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from vosk import Model,KaldiRecognizer,SetLogLevel
SetLogLevel(-1)
target=ROOT/'build/model-test';target.mkdir(parents=True,exist_ok=True)
if not (target/'vosk-model-small-cn-0.22/am/final.mdl').exists():
 with zipfile.ZipFile(ROOT/'assets/model.zip') as z:z.extractall(target)
model=Model(str(target/'vosk-model-small-cn-0.22'))
outputs=[]
for path in [ROOT/'assets/praise.wav',ROOT/'build/recitation-fixture.wav']:
 if not path.exists():continue
 with wave.open(str(path),'rb') as w:
  assert w.getnchannels()==1 and w.getsampwidth()==2
  audio=w.readframes(w.getnframes());rate=w.getframerate()
  if rate!=16000:audio=audioop.ratecv(audio,2,1,rate,16000,None)[0]
 rec=KaldiRecognizer(model,16000);start=time.time();texts=[]
 for offset in range(0,len(audio),8000):
  if rec.AcceptWaveform(audio[offset:offset+8000]):texts.append(json.loads(rec.Result()).get('text',''))
 texts.append(json.loads(rec.FinalResult()).get('text',''))
 outputs.append({'audio':path.name,'seconds':len(audio)/32000,'elapsed':round(time.time()-start,2),'text':' '.join(texts)})
print(json.dumps(outputs,ensure_ascii=False,indent=2))
(ROOT/'build/model-smoke-test.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2),encoding='utf-8')
