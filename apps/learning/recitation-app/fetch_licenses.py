from pathlib import Path
import urllib.request
ROOT=Path(__file__).resolve().parent
urls={
 'ONNXRUNTIME-LICENSE.txt':'https://raw.githubusercontent.com/microsoft/onnxruntime/main/LICENSE',
 'KOTLIN-LICENSE.txt':'https://raw.githubusercontent.com/JetBrains/kotlin/v1.9.25/license/LICENSE.txt'}
for name,url in urls.items():
 path=ROOT/'vendor'/name
 if not path.exists():
  with urllib.request.urlopen(url,timeout=45) as r:path.write_bytes(r.read())
parts=['重庆高中语文背诵检查 1.0.0\n离线识别：SenseVoice INT8 + sherpa-onnx v1.12.17\nhttps://github.com/k2-fsa/sherpa-onnx\nhttps://github.com/FunAudioLLM/SenseVoice\n公版古文：维基文库，具体作品链接内置。只使用古文原作，未使用现代译注。\n中文表扬语音：本机Microsoft Huihui离线合成输出。\n读音表构建使用pypinyin：https://github.com/mozillazg/python-pinyin\nKotlin stdlib 1.9.25：https://github.com/JetBrains/kotlin\n']
for name in ['SHERPA-LICENSE.txt','SENSEVOICE-LICENSE.txt','ONNXRUNTIME-LICENSE.txt','KOTLIN-LICENSE.txt']:
 parts.append(name+'\n'+(ROOT/'vendor'/name).read_text(encoding='utf-8'))
for path in (ROOT/'tools').glob('pypinyin-*.dist-info/**/LICENSE*'):
 if path.is_file():parts.append('pypinyin\n'+path.read_text(encoding='utf-8'))
(ROOT/'assets/NOTICE.txt').write_text('\n\n'.join(parts),encoding='utf-8')
print('License notices prepared')
