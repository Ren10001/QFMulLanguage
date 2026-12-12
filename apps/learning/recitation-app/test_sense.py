from pathlib import Path
import sys,wave,audioop,json,time
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'tools'))
import sherpa_onnx,numpy as np
path=next((ROOT/'vendor/sensevoice').rglob('model.int8.onnx'))
recognizer=sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(path),tokens=str(path.parent/'tokens.txt'),num_threads=2,language='zh',use_itn=False,debug=False)
outputs=[]
for f in [ROOT/'assets/praise.wav',ROOT/'build/recitation-fixture.wav']:
 with wave.open(str(f),'rb') as w:
  audio=w.readframes(w.getnframes());rate=w.getframerate()
  if rate!=16000:audio=audioop.ratecv(audio,2,1,rate,16000,None)[0]
 samples=np.frombuffer(audio,dtype=np.int16).astype(np.float32)/32768
 stream=recognizer.create_stream();stream.accept_waveform(16000,samples);t=time.time();recognizer.decode_stream(stream)
 outputs.append({'audio':f.name,'seconds':round(len(samples)/16000,2),'elapsed':round(time.time()-t,2),'text':stream.result.text})
print(json.dumps(outputs,ensure_ascii=False,indent=2))
(ROOT/'build/sense-smoke-test.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2),encoding='utf-8')
