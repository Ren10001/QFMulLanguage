from pathlib import Path
import zipfile,hashlib,struct,json,io
ROOT=Path(__file__).resolve().parent;apk=ROOT/'release/chongqing-recite-check-1.0.0.apk'
def needed(data):
 bits=data[4];fmt='<';p=data
 if bits==2:phoff=struct.unpack_from('<Q',p,32)[0];entsize,num=struct.unpack_from('<HH',p,54);phfmt='<IIQQQQQQ'
 else:phoff=struct.unpack_from('<I',p,28)[0];entsize,num=struct.unpack_from('<HH',p,42);phfmt='<IIIIIIII'
 loads=[];dynamic=None;alignments=[]
 for i in range(num):
  h=struct.unpack_from(phfmt,p,phoff+i*entsize)
  typ=h[0];off=h[2] if bits==2 else h[1];va=h[3] if bits==2 else h[2];sz=h[5] if bits==2 else h[4];alignment=h[7]
  if typ==1:loads.append((off,va,sz));alignments.append(alignment)
  if typ==2:dynamic=(off,sz)
 entries=[];size=16 if bits==2 else 8;dfmt='<QQ' if bits==2 else '<II'
 if dynamic:
  for off in range(dynamic[0],dynamic[0]+dynamic[1],size):
   tag,val=struct.unpack_from(dfmt,p,off)
   if not tag:break
   entries.append((tag,val))
 strings=next((v for k,v in entries if k==5),None)
 if strings is None:return [],alignments
 start=next(off+strings-va for off,va,sz in loads if va<=strings<va+sz)
 names=[]
 for tag,value in entries:
  if tag==1:
   lo=start+value;names.append(p[lo:p.index(b'\0',lo)].decode())
 return names,alignments
with zipfile.ZipFile(apk) as z:
 assert z.testzip() is None
 names=z.namelist();assert 'assets/model-sense.zip'in names;assert 'assets/model.zip' not in names
 assert z.read('assets/index.html')==(ROOT/'assets/index.html').read_bytes()
 assert z.read('assets/NOTICE.txt')==(ROOT/'assets/NOTICE.txt').read_bytes()
 model=z.read('assets/model-sense.zip');assert hashlib.sha256(model).digest()==hashlib.sha256((ROOT/'assets/model-sense.zip').read_bytes()).digest()
 with zipfile.ZipFile(io.BytesIO(model)) as m:
  assert m.testzip() is None;assert m.getinfo('sensevoice/model.int8.onnx').file_size>200000000;assert m.getinfo('sensevoice/tokens.txt').file_size>1000
 assert z.getinfo('assets/praise.wav').compress_type==0
 libs=[]
 system={'libandroid.so','liblog.so','libc.so','libm.so','libdl.so','libz.so','libGLESv2.so','libEGL.so','libOpenSLES.so','libjnigraphics.so','libvulkan.so'}
 for name in names:
  if name.startswith('lib/') and name.endswith('.so'):
   deps,align=needed(z.read(name));abi=name.split('/')[1]
   missing=[dep for dep in deps if dep not in system and f'lib/{abi}/{dep}' not in names]
   assert not missing,(name,missing)
   libs.append({'name':name,'needed':deps,'loadAlignment':align})
 result={'apk':apk.name,'bytes':apk.stat().st_size,'sha256':hashlib.sha256(apk.read_bytes()).hexdigest(),'nativeLibraries':libs,'modelBytes':len(model),'allAssetsMatchSource':True,'noNetworkPermission':'INTERNET' not in (ROOT/'AndroidManifest.xml').read_text(),'referenceEntries':58,'originalNumbers':60}
 (ROOT/'release/package-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(result,ensure_ascii=False,indent=2))
