from pathlib import Path
import shutil,re
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'recitation-app'
target=ROOT/'src/cn/study/english/qingfeng';target.mkdir(parents=True,exist_ok=True)
src=(OLD/'src/cn/study/yuwen/recitation/MainActivity.java').read_text(encoding='utf-8')
src=src.replace('package cn.study.yuwen.recitation;','package cn.study.english.qingfeng;').replace('"recitation"','"qingfeng-english"').replace('ReciteNative','EnglishNative').replace('sense.setLanguage("zh")','sense.setLanguage("en")').replace('SenseVoice中文离线模型','SenseVoice英语离线模型').replace('中文离线模型','英语离线模型').replace('中文模型','英语模型').replace('重庆语文背诵备份','青峰英语备份').replace('MAX_BACKUP=5*1024*1024','MAX_BACKUP=12*1024*1024').replace('备份超过5MB','备份超过12MB').replace('recitation.local.invalid','qingfeng.local.invalid')
src=src.replace('private MediaPlayer player;','private AudioOutput audioOutput;')
src=src.replace('read(in,3*1024*1024)','read(in,16*1024*1024)')
src=re.sub(r' private void stopPlayback\(\).*? private byte\[\] read', ''' private void stopPlayback(){if(audioOutput!=null)audioOutput.stop();}
 private void play(boolean praise){if(recording||processing)return;if(praise)audioOutput.praise();else{if(audio==null||!audio.exists()||audio.length()<=44){emit("notice",object("message","本次没有可回放录音。"));return;}audioOutput.recording(audio);}}
 private byte[] read''',src,flags=re.S)

insert='''
 private void playBatch(String json){
  if(recording||processing)return;
  try{JSONArray array=new JSONArray(json);if(array.length()==0||array.length()>60)throw new IOException();String[] words=new String[array.length()];for(int i=0;i<array.length();i++){String id=array.getString(i);if(!id.matches("w[a-f0-9]{10}"))throw new IOException();words[i]=id;}audioOutput.words(words);}catch(Exception e){emit("audio",object("state","error","message","音频条目读取失败（A_LIST）。"));}
 }
'''
src=src.replace(' public final class Bridge{',insert+'\n public final class Bridge{')
src=src.replace('@JavascriptInterface public void ready()', '''@JavascriptInterface public void playWords(String ids){runOnUiThread(()->playBatch(ids));}
  @JavascriptInterface public void stopAudio(){runOnUiThread(()->stopPlayback());}\n  @JavascriptInterface public void testAudio(){runOnUiThread(()->{if(!recording&&!processing)audioOutput.test();});}\n  @JavascriptInterface public void testTone(){runOnUiThread(()->{if(!recording&&!processing)audioOutput.tone();});}
  @JavascriptInterface public void setReminder(boolean enabled,int hour,int minute){runOnUiThread(()->{prefs.edit().putBoolean("reminder",enabled).putInt("hour",hour).putInt("minute",minute).apply();if(enabled&&Build.VERSION.SDK_INT>=33&&checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED){requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},55);}else{ReminderReceiver.schedule(MainActivity.this);emit("notice",object("message",enabled?"本地学习提醒已设置，系统可能延后通知。":"已关闭本地学习提醒。"));}});}
  @JavascriptInterface public void ready()''')
src=src.replace('super.onCreate(state);prefs=', 'super.onCreate(state);setVolumeControlStream(AudioManager.STREAM_MUSIC);audioOutput=new AudioOutput(this,(stateName,message)->emit("audio",object("state",stateName,"message",message)));prefs=')
src=src.replace('@Override protected void onDestroy(){destroyed=true;', '@Override protected void onDestroy(){if(audioOutput!=null)audioOutput.close();destroyed=true;')
src=src.replace('if(state!=null)pendingExport=', 'ReminderReceiver.schedule(this);\n  if(state!=null)pendingExport=')
src=src.replace('super.onRequestPermissionsResult(code,p,results);if(code==MIC)', 'super.onRequestPermissionsResult(code,p,results);if(code==55){boolean granted=results.length>0&&results[0]==PackageManager.PERMISSION_GRANTED;if(!granted)prefs.edit().putBoolean("reminder",false).apply();ReminderReceiver.schedule(this);emit("reminder",object("enabled",String.valueOf(granted)));emit("notice",object("message",granted?"本地提醒已开启。":"通知权限未开启，可在App内查看每日计划。"));}if(code==MIC)')
(target/'MainActivity.java').write_text(src,encoding='utf-8')
res=ROOT/'res/drawable';res.mkdir(parents=True,exist_ok=True)
(res/'ic_launcher.xml').write_text('''<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108"><path android:fillColor="#156358" android:pathData="M0,0h108v108h-108z"/><path android:fillColor="#D7ED96" android:pathData="M12,82L42,27L59,59L73,41L98,82z"/><path android:fillColor="#FFFFFF" android:pathData="M34,42L42,27L51,44L42,39zM66,52L73,41L81,55L73,50z"/><path android:fillColor="#8AC5AE" android:pathData="M12,86h86v5h-86z"/></vector>''',encoding='utf-8')
build=(OLD/'build.ps1').read_text(encoding='utf-8').replace('chongqing-recite-check','qingfeng-english-check').replace('RECITATION_SIGNING_PASSWORD','QINGFENG_SIGNING_PASSWORD').replace('-alias recitation','-alias qingfeng').replace('--ks-key-alias recitation','--ks-key-alias qingfeng').replace('Chongqing Recitation Check','Qingfeng English Check')
build=build.replace("$sherpa='vendor\\sherpa-cpu\\classes.jar'","$sherpa='..\\recitation-app\\vendor\\sherpa-cpu\\classes.jar'").replace("$kotlin='vendor\\kotlin-stdlib-1.9.25.jar'","$kotlin='..\\recitation-app\\vendor\\kotlin-stdlib-1.9.25.jar'")
build=build.replace('"vendor\\sherpa-cpu\\jni\\$abi\\','"..\\recitation-app\\vendor\\sherpa-cpu\\jni\\$abi\\')
build=build.replace("foreach($name in @('index.html','model-sense.zip','praise.wav','NOTICE.txt')){Copy-Item -LiteralPath \"assets\\$name\" -Destination 'build\\assets-sense' -Force}","foreach($name in @('index.html','NOTICE.txt','qingfeng-audio.bin')){Copy-Item -LiteralPath \"assets\\$name\" -Destination 'build\\assets-sense' -Force}\nCopy-Item -LiteralPath '..\\recitation-app\\assets\\model-sense.zip' -Destination 'build\\assets-sense' -Force")
build=build.replace('-0 wav build\\resources.zip','-0 wav -0 bin build\\resources.zip')
build=build.replace('1.0.0','1.1.2').replace('release\\qingfeng-', 'release\\v1.1.2\\qingfeng-').replace("'release','.signing'","'release','release\\v1.1.2','.signing'").replace('release\\SHA256.txt','release\\v1.1.2\\SHA256.txt')
build=build.replace('assets-sense','assets-packed-v112')
(ROOT/'build.ps1').write_text(build,encoding='utf-8')
print('Prepared native offline English shell and build script')
