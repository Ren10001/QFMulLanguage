"""One root asset instead of thousands of device AssetManager directory lookups."""
from pathlib import Path
import json,zipfile,hashlib
ROOT=Path(__file__).resolve().parent
def pack(destination,items,info_path):
 destination.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for item in items:z.write(ROOT/'assets'/item['audio'],item['audio'])
  z.write(ROOT.parent/'recitation-app/assets/praise.wav','praise.wav')
 data=destination.read_bytes();digest=hashlib.sha256(data).hexdigest()
 info={'file':destination.name,'sha256':digest,'bytes':len(data),'entries':len(items)+1,'words':len(items)}
 info_path.parent.mkdir(parents=True,exist_ok=True)
 info_path.write_text('''package cn.study.english.qingfeng;
/** Generated from the exact packaged archive. */
public final class AudioPackInfo {
 public static final String FILE="%s", SHA256="%s";
 public static final long BYTES=%dL;
 public static final int ENTRIES=%d, WORDS=%d;
 private AudioPackInfo(){}
}
'''%(destination.name,digest,len(data),len(items)+1,len(items)),encoding='utf-8')
 return info
if __name__=='__main__':
 bank=json.loads((ROOT/'assets/bank.json').read_text(encoding='utf-8'))
 info=pack(ROOT/'assets/qingfeng-audio.bin',bank['items'],ROOT/'src/cn/study/english/qingfeng/AudioPackInfo.java')
 (ROOT/'build/audio-pack-info.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
 print(json.dumps(info),flush=True)
