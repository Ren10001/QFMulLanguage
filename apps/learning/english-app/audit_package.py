from pathlib import Path
import zipfile,hashlib,json,ast,struct,io,array
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'recitation-app'
# Reuse the read-only ELF dependency parser without executing the other app's audit.
tree=ast.parse((OLD/'audit_package.py').read_text(encoding='utf-8'))
fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='needed')
namespace={'struct':struct};exec(compile(ast.Module(body=[fn],type_ignores=[]),'elf-parser','exec'),namespace);needed=namespace['needed']
bank=json.loads((ROOT/'assets/bank.json').read_text(encoding='utf-8'));apk=ROOT/'release/v1.1.2/qingfeng-english-check-1.1.2.apk'
with zipfile.ZipFile(apk)as z:
 assert z.testzip()is None
 assert z.read('assets/index.html')==(ROOT/'assets/index.html').read_bytes()
 assert z.read('assets/NOTICE.txt')==(ROOT/'assets/NOTICE.txt').read_bytes()
 data=z.read('assets/model-sense.zip');assert hashlib.sha256(data).digest()==hashlib.sha256((OLD/'assets/model-sense.zip').read_bytes()).digest()
 with zipfile.ZipFile(io.BytesIO(data))as model:assert model.testzip()is None
 names=z.namelist();assert not any(n.startswith('assets/pcm/')or n.startswith('assets/words/')for n in names)
 packdata=z.read('assets/qingfeng-audio.bin');packinfo=json.loads((ROOT/'build/audio-pack-info.json').read_text(encoding='utf-8'))
 assert len(packdata)==packinfo['bytes'] and hashlib.sha256(packdata).hexdigest()==packinfo['sha256']
 assert z.getinfo('assets/qingfeng-audio.bin').compress_type==0
 assert hashlib.sha256((ROOT/'assets/qingfeng-audio.bin').read_bytes()).hexdigest()==packinfo['sha256']
 infoSource=(ROOT/'src/cn/study/english/qingfeng/AudioPackInfo.java').read_text(encoding='utf-8');assert packinfo['sha256']in infoSource and str(packinfo['bytes'])in infoSource
 with zipfile.ZipFile(io.BytesIO(packdata))as audiozip:
  assert audiozip.testzip()is None
  packed_audio=[n for n in audiozip.namelist()if n.startswith('pcm/')and n.endswith('.pcm')]
  assert len(packed_audio)==len(bank['items']) and len(audiozip.namelist())==len(bank['items'])+1
  for w in bank['items']:
   data=audiozip.read(w['audio']);assert data==(ROOT/'assets'/w['audio']).read_bytes();assert len(data)>3200 and len(data)%2==0;pcm=array.array('h');pcm.frombytes(data);assert max(abs(x)for x in pcm)>100
  assert audiozip.read('praise.wav')==(OLD/'assets/praise.wav').read_bytes()
 assert bank['audioFormat']['sampleRate']==16000 and bank['audioFormat']['bitsPerSample']==16
 audioSource=(ROOT/'src/cn/study/english/qingfeng/AudioOutput.java').read_text(encoding='utf-8');assert 'AudioTrack.Builder()'in audioSource and 'assets.open('in audioSource and 'openFd('not in audioSource
 assetSource=(ROOT/'src/cn/study/english/qingfeng/AudioAssets.java').read_text(encoding='utf-8');assert 'getApplicationInfo()'in assetSource and 'new ZipFile('in assetSource and 'SHA-256'in assetSource
 assert 'new MediaPlayer('not in (ROOT/'src/cn/study/english/qingfeng/MainActivity.java').read_text(encoding='utf-8')
 dex=z.read('classes.dex');assert b'Lcn/study/english/qingfeng/AudioAssets;'in dex and b'testTone'in dex and packinfo['sha256'].encode()in dex
 system={'libandroid.so','liblog.so','libc.so','libm.so','libdl.so','libz.so'};libraries=[]
 for path in names:
  if path.startswith('lib/')and path.endswith('.so'):
   deps,align=needed(z.read(path));abi=path.split('/')[1];assert all(d in system or f'lib/{abi}/{d}'in names for d in deps),(path,deps);assert min(align)>=16384
   libraries.append({'path':path,'needed':deps,'loadAlignment':align})
 source=(ROOT/'src/cn/study/english/qingfeng/MainActivity.java').read_text(encoding='utf-8');assert 'sense.setLanguage("en")'in source;assert 'read(in,16*1024*1024)'in source
 manifest=(ROOT/'AndroidManifest.xml').read_text(encoding='utf-8');assert 'INTERNET'not in manifest
 result={'apk':apk.name,'bytes':apk.stat().st_size,'sha256':hashlib.sha256(apk.read_bytes()).hexdigest(),'allAssetsMatchSource':True,'allWordsHaveBundledAudio':len(packed_audio),'statistics':bank['statistics'],'nativeLibraries':libraries,'audioPack':packinfo,'audioFormat':bank['audioFormat'],'rawPcmAssets':len(packed_audio),'speechLanguage':'en','noInternetPermission':True}
 (ROOT/'release/v1.1.2/package-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps({k:v for k,v in result.items()if k!='nativeLibraries'},ensure_ascii=False,indent=2))
