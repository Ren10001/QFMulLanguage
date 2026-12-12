from pathlib import Path
import json,sys,shutil,subprocess,os,hashlib,zipfile
ROOT=Path(__file__).resolve().parent;APP=ROOT.parent;sys.path.insert(0,str(APP))
from prepare_audio_pack import pack
sdk=Path(r'F:\sizhubazi\Vscode2022\BaziAndroid\.tools\android-sdk')
jdk=Path(r'F:\sizhubazi\Vscode2022\BaziAndroid\.tools\jdk\jdk-17.0.18+8\bin');tools=sdk/'build-tools/35.0.0';jar=sdk/'platforms/android-35/android.jar'
release=APP/'release/v1.1.2';release.mkdir(parents=True,exist_ok=True)
for name in ['assets','classes','dex','res/drawable','src/cn/study/english/qingfeng']:(ROOT/name).mkdir(parents=True,exist_ok=True)
bank=json.loads((APP/'assets/bank.json').read_text(encoding='utf-8'));items=[i for i in bank['items']if i['word']in ['exchange','enable']]
info=pack(ROOT/'assets/qingfeng-audio.bin',items,ROOT/'src/cn/study/english/qingfeng/AudioPackInfo.java')
for name in ['AudioOutput.java','AudioAssets.java','PcmInput.java']:shutil.copyfile(APP/'src/cn/study/english/qingfeng'/name,ROOT/'src/cn/study/english/qingfeng'/name)
shutil.copyfile(APP/'res/drawable/ic_launcher.xml',ROOT/'res/drawable/ic_launcher.xml')
(ROOT/'AndroidManifest.xml').write_text('''<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="cn.study.english.qingfeng.audiocheck" android:versionCode="1" android:versionName="1.1.2">
<uses-sdk android:minSdkVersion="26" android:targetSdkVersion="35"/>
<application android:label="青峰英语发音验证" android:icon="@drawable/ic_launcher" android:theme="@android:style/Theme.Material.Light.NoActionBar" android:allowBackup="false">
<activity android:name=".MainActivity" android:exported="true"><intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter></activity>
</application></manifest>''',encoding='utf-8')
def run(args):subprocess.run([str(a)for a in args],check=True,cwd=ROOT)
run([tools/'aapt2.exe','compile','--dir','res','-o','resources.zip'])
run([tools/'aapt2.exe','link','-o','unsigned.apk','--manifest','AndroidManifest.xml','-I',jar,'-A','assets','-0','bin','resources.zip'])
run([jdk/'javac.exe','-encoding','UTF-8','-source','8','-target','8','-classpath',jar,'-d','classes',ROOT/'MainActivity.java',*[p for p in (ROOT/'src').rglob('*.java')]])
run([jdk/'jar.exe','cf','classes.jar','-C','classes','.'])
run([jdk/'java.exe','-cp',tools/'lib/d8.jar','com.android.tools.r8.D8','--release','--min-api','26','--lib',jar,'--output','dex','classes.jar'])
run([jdk/'jar.exe','uf','unsigned.apk','-C','dex','classes.dex'])
run([tools/'zipalign.exe','-f','-p','4','unsigned.apk','aligned.apk'])
apk=release/'qingfeng-audio-probe-1.1.2.apk'
os.environ['QINGFENG_PROBE_SIGNING_PASSWORD']=(APP/'.signing/password.txt').read_text().strip()
try:run([jdk/'java.exe','-jar',tools/'lib/apksigner.jar','sign','--ks',APP/'.signing/release.p12','--ks-key-alias','qingfeng','--ks-pass','env:QINGFENG_PROBE_SIGNING_PASSWORD','--v4-signing-enabled','false','--out',apk,'aligned.apk'])
finally:os.environ.pop('QINGFENG_PROBE_SIGNING_PASSWORD',None)
run([jdk/'java.exe','-jar',tools/'lib/apksigner.jar','verify','--verbose',apk])
with zipfile.ZipFile(apk)as z:
 assert z.testzip()is None;assert z.read('assets/qingfeng-audio.bin')==(ROOT/'assets/qingfeng-audio.bin').read_bytes();assert not any('/pcm/'in n for n in z.namelist())
 for name in ['AudioOutput.java','AudioAssets.java','PcmInput.java']:assert (ROOT/'src/cn/study/english/qingfeng'/name).read_bytes()==(APP/'src/cn/study/english/qingfeng'/name).read_bytes()
result={'apk':apk.name,'bytes':apk.stat().st_size,'sha256':hashlib.sha256(apk.read_bytes()).hexdigest(),'audioPack':info,'sameAudioSourceAsFullApp':True,'permissions':[],'deviceTested':False}
(release/'发音验证包核对.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False))
