from pathlib import Path
import sys,wave,audioop,json,time
import numpy as np
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'recitation-app';sys.path.insert(0,str(OLD/'tools'))
import sherpa_onnx
model=next((OLD/'vendor/sensevoice').rglob('model.int8.onnx'))
recognizer=sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(model),tokens=str(model.parent/'tokens.txt'),num_threads=2,language='en',use_itn=False,debug=False)
f=ROOT/'build/english-20-words.wav'
with wave.open(str(f),'rb')as w:
 audio=w.readframes(w.getnframes());rate=w.getframerate()
 if rate!=16000:audio=audioop.ratecv(audio,2,1,rate,16000,None)[0]
samples=np.frombuffer(audio,dtype=np.int16).astype(np.float32)/32768
stream=recognizer.create_stream();stream.accept_waveform(16000,samples);t=time.time();recognizer.decode_stream(stream)
data={'targetWords':['avoid','gather','enable','matter','main','appointment','invent','invention','rise','turn','expect','achieve','collect','improve','library','decision','challenge','protect','environment','opportunity'],'seconds':round(len(samples)/16000,2),'elapsed':round(time.time()-t,2),'text':stream.result.text,'note':'电脑上的英文离线合成语音测试；不能推算真人或手机麦克风准确率。'}
(ROOT/'build/english-model-test.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(data,ensure_ascii=False,indent=2))
