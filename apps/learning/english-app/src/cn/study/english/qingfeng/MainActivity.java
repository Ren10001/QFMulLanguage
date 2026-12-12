package cn.study.english.qingfeng;

import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Insets;
import android.media.*;
import android.os.*;
import android.view.WindowInsets;
import android.webkit.*;
import android.widget.FrameLayout;
import org.json.*;
import com.k2fsa.sherpa.onnx.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.Executors;
import java.util.concurrent.ExecutorService;
import java.util.zip.*;
import java.util.ArrayList;

/** Built-in model only; no Android SpeechRecognizer, network permission or remote pages. */
public final class MainActivity extends Activity {
 private static final int MIC=21,EXPORT=31,IMPORT=32,MAX_BACKUP=12*1024*1024;
 private WebView web;
 private SharedPreferences prefs;
 private final ExecutorService worker=Executors.newSingleThreadExecutor();
 private volatile OfflineRecognizer model;
 private volatile boolean recording=false,processing=false,interrupted=false,destroyed=false;
 private boolean uiReady=false,foreground=false;
 private String modelState="loading",modelMessage="正在手机本地准备英语模型…",pendingId="",sessionId="",pendingExport;
 private AudioOutput audioOutput;
 private File audio;

 @Override public void onCreate(Bundle state){
  super.onCreate(state);setVolumeControlStream(AudioManager.STREAM_MUSIC);audioOutput=new AudioOutput(this,(stateName,message)->emit("audio",object("state",stateName,"message",message)));prefs=getSharedPreferences("qingfeng-english",MODE_PRIVATE);
  ReminderReceiver.schedule(this);
  if(state!=null)pendingExport=state.getString("pendingExport");
  FrameLayout root=new FrameLayout(this);root.setBackgroundColor(Color.rgb(246,243,235));
  web=new WebView(this);root.addView(web,new FrameLayout.LayoutParams(-1,-1));setContentView(root);
  if(Build.VERSION.SDK_INT>=30){getWindow().setDecorFitsSystemWindows(false);root.setOnApplyWindowInsetsListener((v,insets)->{Insets s=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());Insets k=insets.getInsets(WindowInsets.Type.ime());v.setPadding(s.left,s.top,s.right,Math.max(s.bottom,k.bottom));return insets;});root.requestApplyInsets();}
  WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(false);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setBlockNetworkLoads(true);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);s.setTextZoom(100);
  web.setBackgroundColor(Color.rgb(246,243,235));web.addJavascriptInterface(new Bridge(),"EnglishNative");
  web.setWebViewClient(new WebViewClient(){
   @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return true;}
   @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest r){return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));}
  });
  try(InputStream in=getAssets().open("index.html")){web.loadDataWithBaseURL("https://qingfeng.local.invalid/",new String(read(in,16*1024*1024),StandardCharsets.UTF_8),"text/html","UTF-8",null);}catch(Exception e){new AlertDialog.Builder(this).setMessage("界面读取失败，请重新安装此App。").setPositiveButton("关闭",(d,w)->finish()).show();}
  audio=new File(getCacheDir(),"last-recitation.wav");if(audio.exists())audio.delete();
  worker.execute(()->{try{
   File dir=unpackModel();OfflineSenseVoiceModelConfig sense=new OfflineSenseVoiceModelConfig();sense.setModel(new File(dir,"model.int8.onnx").getAbsolutePath());sense.setLanguage("en");sense.setUseInverseTextNormalization(false);
   OfflineModelConfig mc=new OfflineModelConfig();mc.setSenseVoice(sense);mc.setTokens(new File(dir,"tokens.txt").getAbsolutePath());mc.setNumThreads(2);mc.setProvider("cpu");mc.setModelType("sense_voice");
   OfflineRecognizerConfig config=new OfflineRecognizerConfig();config.setModelConfig(mc);OfflineRecognizer loaded=new OfflineRecognizer(null,config);
   if(destroyed){loaded.release();return;}model=loaded;updateModel("ready","SenseVoice英语离线模型已就绪");
  }catch(Throwable e){updateModel("error","离线模型加载失败。请检查可用存储空间后重开App。"+e.getClass().getSimpleName());}});
 }
 private void updateModel(String state,String message){runOnUiThread(()->{modelState=state;modelMessage=message;emit("model",object("state",state,"message",message));});}
 private File unpackModel()throws Exception{
  File root=new File(getFilesDir(),"sensevoice-int8-20240717");File done=new File(root,"ready");File dir=new File(root,"sensevoice");
  if(done.exists()&&new File(dir,"model.int8.onnx").length()>100000000&&new File(dir,"tokens.txt").length()>1000)return dir;
  if(!root.isDirectory()&&!root.mkdirs())throw new IOException("Cannot create model directory");
  if(getFilesDir().getUsableSpace()<400L*1024*1024)throw new IOException("Insufficient free space");
  String prefix=root.getCanonicalPath()+File.separator;long total=0;byte[] block=new byte[65536];
  try(ZipInputStream zip=new ZipInputStream(getAssets().open("model-sense.zip"))){ZipEntry entry;while((entry=zip.getNextEntry())!=null){if(destroyed)throw new IOException("Closed");File target=new File(root,entry.getName());if(!target.getCanonicalPath().startsWith(prefix))throw new IOException("Unsafe archive path");if(entry.isDirectory()){if(!target.isDirectory()&&!target.mkdirs())throw new IOException("Cannot create directory");}else{File parent=target.getParentFile();if(!parent.isDirectory()&&!parent.mkdirs())throw new IOException("Cannot create directory");try(FileOutputStream out=new FileOutputStream(target)){int n;while((n=zip.read(block))!=-1){total+=n;if(total>350L*1024*1024)throw new IOException("Archive too large");out.write(block,0,n);}}}zip.closeEntry();}}
  if(new File(dir,"model.int8.onnx").length()<100000000||!new File(dir,"tokens.txt").isFile())throw new IOException("Incomplete model");
  try(FileOutputStream out=new FileOutputStream(done)){out.write(1);}return dir;
 }
 private JSONObject object(String... pairs){JSONObject o=new JSONObject();try{for(int i=0;i+1<pairs.length;i+=2)o.put(pairs[i],pairs[i+1]);}catch(Exception ignored){}return o;}
 private void emit(String event,JSONObject value){runOnUiThread(()->{if(!destroyed&&uiReady)web.evaluateJavascript("window.NativeEvent&&window.NativeEvent("+JSONObject.quote(event)+","+value.toString()+")",null);});}
 private void fail(String id,String message){emit("error",object("id",id,"message",message));}
 private void start(String id){
  if(id==null||id.isEmpty())return;
  if(recording||processing){fail(id,"已有一次背诵正在录音或识别。");return;}
  if(model==null){fail(id,"英语模型尚未就绪，请稍候。");return;}
  if(!foreground){fail(id,"请回到App前台再开始录音。");return;}
  if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED){pendingId=id;requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},MIC);return;}
  stopPlayback();recording=true;interrupted=false;sessionId=id;getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
  worker.execute(()->capture(id));
 }
 private void capture(String id){
  AudioRecord recorder=null;RandomAccessFile wav=null;StringBuilder finalText=new StringBuilder();long samples=0,chunkStart=0;int silence=0;boolean failed=false;String failure="";ArrayList<Long> ends=new ArrayList<>();
  try{
   int minimum=AudioRecord.getMinBufferSize(16000,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT);
   if(minimum<=0)throw new IOException("Unsupported microphone format");
   recorder=new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION,16000,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT,Math.max(minimum*2,8192));
   if(recorder.getState()!=AudioRecord.STATE_INITIALIZED)throw new IOException("Microphone unavailable");
   wav=new RandomAccessFile(audio,"rw");wav.setLength(0);wav.write(new byte[44]);
   recorder.startRecording();if(recorder.getRecordingState()!=AudioRecord.RECORDSTATE_RECORDING)throw new IOException("Microphone cannot start");
   emit("started",object("id",id));short[] pcm=new short[3200];byte[] bytes=new byte[6400];long lastUpdate=0;
   while(recording&&!destroyed&&samples<16000L*600){
    int count=recorder.read(pcm,0,pcm.length);if(count<=0)throw new IOException("Microphone read error");
    long power=0;for(int i=0;i<count;i++){bytes[i*2]=(byte)(pcm[i]&255);bytes[i*2+1]=(byte)((pcm[i]>>8)&255);power+=(long)pcm[i]*pcm[i];}
    wav.write(bytes,0,count*2);samples+=count;
    double rms=Math.sqrt(power/(double)count);silence=rms<250?silence+count:0;
    if((samples-chunkStart>=16000*8&&silence>=16000*.8)||samples-chunkStart>=16000*24){ends.add(samples);chunkStart=samples;silence=0;}
    long now=SystemClock.elapsedRealtime();if(now-lastUpdate>250){lastUpdate=now;emit("transcript",object("id",id,"final","","partial","正在录音，结束后在手机本地识别…","seconds",String.valueOf(samples/16000),"level",String.valueOf(Math.min(100,rms/70))));}
   }
   recorder.stop();recorder.release();recorder=null;writeHeader(wav,samples*2);wav.close();wav=null;recording=false;processing=true;
   if(ends.isEmpty()||ends.get(ends.size()-1)<samples)ends.add(samples);
   long begin=0;int index=0;
   try(RandomAccessFile input=new RandomAccessFile(audio,"r")){
    for(long end:ends){if(interrupted||destroyed)break;index++;int count=(int)(end-begin);if(count<=0)continue;
     byte[] pcmBytes=new byte[count*2];input.seek(44+begin*2);input.readFully(pcmBytes);float[] speech=new float[count];long energy=0;
     for(int i=0;i<count;i++){short value=(short)((pcmBytes[i*2]&255)|(pcmBytes[i*2+1]<<8));speech[i]=value/32768f;energy+=(long)value*value;}
     emit("processing",object("id",id,"message","正在本地识别第"+index+" / "+ends.size()+"段，请稍候…"));
     // Avoid decoding digital silence; it must never create a false pass.
     if(Math.sqrt(energy/(double)count)>80){OfflineStream stream=model.createStream();try{stream.acceptWaveform(speech,16000);model.decode(stream);String text=model.getResult(stream).getText();finalText.append(text);}finally{stream.release();}}
     begin=end;emit("transcript",object("id",id,"final",finalText.toString(),"partial","本地识别中…","seconds",String.valueOf(samples/16000),"level","0"));
    }
   }
  }catch(Throwable e){failed=true;failure="录音或离线识别失败，请关闭其他录音应用并重试。"+e.getClass().getSimpleName();}
  finally{
   if(recorder!=null){try{recorder.stop();}catch(Exception ignored){}recorder.release();}
   if(wav!=null){try{writeHeader(wav,samples*2);wav.close();}catch(Exception ignored){}}
   recording=false;processing=false;final boolean wasInterrupted=interrupted;final boolean hadError=failed;final String error=failure;final String text=finalText.toString();final long seconds=samples/16000;
   runOnUiThread(()->{getWindow().clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);if(hadError)fail(id,error);else if(wasInterrupted)emit("interrupted",object("id",id,"text",text));else emit("finished",object("id",id,"text",text,"seconds",String.valueOf(seconds),"limit",String.valueOf(seconds>=600)));});
  }
 }
 private static void little(RandomAccessFile f,long v,int n)throws IOException{for(int i=0;i<n;i++)f.write((int)(v>>(8*i))&255);}
 private static void writeHeader(RandomAccessFile f,long bytes)throws IOException{f.seek(0);f.writeBytes("RIFF");little(f,36+bytes,4);f.writeBytes("WAVEfmt ");little(f,16,4);little(f,1,2);little(f,1,2);little(f,16000,4);little(f,32000,4);little(f,2,2);little(f,16,2);f.writeBytes("data");little(f,bytes,4);}
 private void stopPlayback(){if(audioOutput!=null)audioOutput.stop();}
 private void play(boolean praise){if(recording||processing)return;if(praise)audioOutput.praise();else{if(audio==null||!audio.exists()||audio.length()<=44){emit("notice",object("message","本次没有可回放录音。"));return;}audioOutput.recording(audio);}}
 private byte[] read(InputStream in,int limit)throws IOException{ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1){if(out.size()+n>limit)throw new IOException("File too large");out.write(b,0,n);}return out.toByteArray();}

 private void playBatch(String json){
  if(recording||processing)return;
  try{JSONArray array=new JSONArray(json);if(array.length()==0||array.length()>60)throw new IOException();String[] words=new String[array.length()];for(int i=0;i<array.length();i++){String id=array.getString(i);if(!id.matches("w[a-f0-9]{10}"))throw new IOException();words[i]=id;}audioOutput.words(words);}catch(Exception e){emit("audio",object("state","error","message","音频条目读取失败（A_LIST）。"));}
 }

 public final class Bridge{
  @JavascriptInterface public void playWords(String ids){runOnUiThread(()->playBatch(ids));}
  @JavascriptInterface public void stopAudio(){runOnUiThread(()->stopPlayback());}
  @JavascriptInterface public void testAudio(){runOnUiThread(()->{if(!recording&&!processing)audioOutput.test();});}
  @JavascriptInterface public void testTone(){runOnUiThread(()->{if(!recording&&!processing)audioOutput.tone();});}
  @JavascriptInterface public void setReminder(boolean enabled,int hour,int minute){runOnUiThread(()->{prefs.edit().putBoolean("reminder",enabled).putInt("hour",hour).putInt("minute",minute).apply();if(enabled&&Build.VERSION.SDK_INT>=33&&checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED){requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},55);}else{ReminderReceiver.schedule(MainActivity.this);emit("notice",object("message",enabled?"本地学习提醒已设置，系统可能延后通知。":"已关闭本地学习提醒。"));}});}
  @JavascriptInterface public void ready(){runOnUiThread(()->{uiReady=true;emit("model",object("state",modelState,"message",modelMessage));});}
  @JavascriptInterface public String readState(){return prefs.getString("state","{}");}
  @JavascriptInterface public boolean saveState(String json){if(json==null||json.getBytes(StandardCharsets.UTF_8).length>MAX_BACKUP)return false;try{new JSONObject(json);return prefs.edit().putString("state",json).commit();}catch(Exception e){return false;}}
  @JavascriptInterface public void startRecording(String id){if(id==null||id.length()>100)return;runOnUiThread(()->start(id));}
  @JavascriptInterface public void stopRecording(){recording=false;}
  @JavascriptInterface public void playLast(){runOnUiThread(()->play(false));}
  @JavascriptInterface public void praise(){runOnUiThread(()->play(true));}
  @JavascriptInterface public void deleteAudio(){runOnUiThread(()->{if(!recording){stopPlayback();audio.delete();emit("notice",object("message","本次临时录音已删除。"));}});}
  @JavascriptInterface public void exportBackup(String json){runOnUiThread(()->{if(recording)return;try{if(json.getBytes(StandardCharsets.UTF_8).length>MAX_BACKUP)throw new IOException();new JSONObject(json);pendingExport=json;Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("application/json");i.putExtra(Intent.EXTRA_TITLE,"青峰英语备份-"+System.currentTimeMillis()+".json");startActivityForResult(i,EXPORT);}catch(Exception e){emit("notice",object("message","备份导出未能启动。"));}});}
  @JavascriptInterface public void importBackup(){runOnUiThread(()->{if(recording)return;Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("*/*");try{startActivityForResult(i,IMPORT);}catch(Exception e){emit("notice",object("message","未能打开系统文件选择器。"));}});}
 }
 @Override public void onRequestPermissionsResult(int code,String[] p,int[] results){super.onRequestPermissionsResult(code,p,results);if(code==55){boolean granted=results.length>0&&results[0]==PackageManager.PERMISSION_GRANTED;if(!granted)prefs.edit().putBoolean("reminder",false).apply();ReminderReceiver.schedule(this);emit("reminder",object("enabled",String.valueOf(granted)));emit("notice",object("message",granted?"本地提醒已开启。":"通知权限未开启，可在App内查看每日计划。"));}if(code==MIC){String id=pendingId;if(id.isEmpty())return;if(results.length>0&&results[0]==PackageManager.PERMISSION_GRANTED){if(foreground){pendingId="";start(id);}}else{pendingId="";fail(id,"需要麦克风权限才能检查语音背诵。可在系统设置中为本App开启。仅在开始背诵后录音。");}}}
 @Override protected void onActivityResult(int request,int result,Intent intent){super.onActivityResult(request,result,intent);if(result!=RESULT_OK||intent==null||intent.getData()==null){if(request==EXPORT)pendingExport=null;return;}try{
  if(request==EXPORT&&pendingExport!=null){try(OutputStream out=getContentResolver().openOutputStream(intent.getData(),"wt")){if(out==null)throw new IOException();out.write(pendingExport.getBytes(StandardCharsets.UTF_8));}pendingExport=null;emit("notice",object("message","JSON备份已保存，不包含录音。"));}
  if(request==IMPORT){try(InputStream in=getContentResolver().openInputStream(intent.getData())){if(in==null)throw new IOException();String raw=new String(read(in,MAX_BACKUP),StandardCharsets.UTF_8);new JSONObject(raw);emit("backup",object("raw",raw));}}
 }catch(Exception e){pendingExport=null;emit("notice",object("message","文件读写失败或备份超过12MB。现有记录保留。"));}}
 @Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);b.putString("pendingExport",pendingExport);}
 @Override protected void onResume(){super.onResume();foreground=true;if(!pendingId.isEmpty()&&checkSelfPermission(Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED){String id=pendingId;pendingId="";start(id);}}
 @Override protected void onPause(){super.onPause();foreground=false;if(recording||processing){interrupted=true;recording=false;}stopPlayback();}
 @Override protected void onDestroy(){if(audioOutput!=null)audioOutput.close();destroyed=true;interrupted=true;recording=false;stopPlayback();worker.execute(()->{if(model!=null){model.release();model=null;}if(audio!=null)audio.delete();});worker.shutdown();if(web!=null)web.destroy();super.onDestroy();}
 @Override public void onBackPressed(){if(recording||processing){new AlertDialog.Builder(this).setMessage("背诵还在录音或本地识别。停止并放弃本次检查？").setPositiveButton("放弃",(d,w)->{interrupted=true;recording=false;}).setNegativeButton("继续",null).show();}else super.onBackPressed();}
}
