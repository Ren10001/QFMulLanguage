package cn.study.yuestudio;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Insets;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebResourceRequest;
import android.view.WindowInsets;
import android.widget.FrameLayout;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.IOException;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.URI;
import java.net.URL;
import java.nio.file.Files;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.UUID;

public final class MainActivity extends Activity {
    private static final String START="file:///android_asset/index.html";
    private WebView web;
    private SharedPreferences prefs;
    private MediaPlayer player;
    private volatile int serial;
    private volatile MicrosoftSpeech.Request active;
    private volatile HttpURLConnection connection;
    private File currentFile,exportFile;
    private File results;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);prefs=getSharedPreferences("yuestudio",MODE_PRIVATE);
        results=new File(getFilesDir(),"results");results.mkdirs();
        FrameLayout frame=new FrameLayout(this);frame.setBackgroundColor(Color.rgb(16,25,24));
        web=new WebView(this);web.setBackgroundColor(Color.rgb(16,25,24));
        web.getSettings().setJavaScriptEnabled(true);web.getSettings().setMediaPlaybackRequiresUserGesture(false);
        web.getSettings().setAllowFileAccess(false);web.getSettings().setAllowContentAccess(false);
        web.setWebViewClient(new WebViewClient(){@Override public boolean shouldOverrideUrlLoading(WebView view,WebResourceRequest request){return !START.equals(request.getUrl().toString());}});
        web.addJavascriptInterface(new Bridge(),"StudioNative");frame.addView(web,new FrameLayout.LayoutParams(-1,-1));setContentView(frame);
        setVolumeControlStream(AudioManager.STREAM_MUSIC);
        if(Build.VERSION.SDK_INT>=30){getWindow().setDecorFitsSystemWindows(false);frame.setOnApplyWindowInsetsListener((view,insets)->{Insets bars=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());frame.setPadding(bars.left,bars.top,bars.right,bars.bottom);return WindowInsets.CONSUMED;});frame.requestApplyInsets();}
        web.loadUrl(START);
    }
    private void eval(String code){if(web!=null)web.evaluateJavascript(code,null);}
    private void notice(String message){runOnUiThread(()->eval("window.studioNotice&&studioNotice("+JSONObject.quote(message)+")"));}
    private void update(int id,int generation,int percent,String stage,String detail,boolean done,String error) {
        if(generation!=serial)return;
        try{JSONObject data=new JSONObject().put("percent",percent).put("stage",stage).put("detail",detail).put("done",done);if(error!=null)data.put("error",error);
            runOnUiThread(()->{if(generation==serial)eval("window.studioEvent&&studioEvent("+id+","+data.toString()+")");});
        }catch(Exception ignored){}
    }
    private void stopPlayer(){MediaPlayer old=player;player=null;if(old!=null)old.release();}
    private void cancel(){serial++;MicrosoftSpeech.Request request=active;active=null;if(request!=null)request.cancel();HttpURLConnection old=connection;connection=null;if(old!=null)old.disconnect();stopPlayer();}
    private void playFile(File file) {
        stopPlayer();
        if(file==null||!file.isFile()){notice("请先生成或打开一条成品。");return;}
        try{MediaPlayer clip=new MediaPlayer();player=clip;clip.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());clip.setDataSource(file.getAbsolutePath());
            clip.setOnPreparedListener(value->{if(player==value)value.start();});clip.setOnCompletionListener(value->{if(player==value){player=null;value.release();}});
            clip.setOnErrorListener((value,what,extra)->{if(player==value){player=null;value.release();notice("手机无法播放此音频，请重新生成。");}return true;});clip.prepareAsync();
        }catch(Exception error){stopPlayer();notice("播放失败："+error.getMessage());}
    }
    private static String base(String endpoint)throws Exception {
        URI uri=new URI(endpoint.trim());String host=uri.getHost();
        if(!"http".equals(uri.getScheme())||host==null||!host.matches("[0-9.]+")||uri.getUserInfo()!=null||uri.getQuery()!=null||uri.getFragment()!=null||!(uri.getPath().isEmpty()||uri.getPath().equals("/")))throw new IOException("请填写电脑显示的局域网 HTTP 地址，例如 http://192.168.1.10:8876");
        InetAddress address=InetAddress.getByName(host);if(!address.isSiteLocalAddress()&&!address.isLoopbackAddress())throw new IOException("电脑连接仅支持同一可信局域网的私有 IP 地址。");
        return "http://"+host+":"+(uri.getPort()>0?uri.getPort():8876);
    }
    private byte[] request(String base,String token,String path,JSONObject body,int limit)throws Exception {
        if(!token.matches("[A-Za-z0-9_-]{20,128}"))throw new IOException("请填写电脑工作台显示的配对码。");
        HttpURLConnection call=(HttpURLConnection)new URL(base+path).openConnection();connection=call;
        call.setConnectTimeout(8000);call.setReadTimeout(20000);call.setInstanceFollowRedirects(false);
        call.setRequestProperty("Authorization","Bearer "+token);call.setRequestProperty("Accept","application/json, audio/wav");
        try{
            if(body!=null){call.setRequestMethod("POST");call.setDoOutput(true);call.setRequestProperty("Content-Type","application/json");byte[] bytes=body.toString().getBytes("UTF-8");call.setFixedLengthStreamingMode(bytes.length);try(OutputStream stream=call.getOutputStream()){stream.write(bytes);}}
            int status=call.getResponseCode();InputStream raw=status>=200&&status<300?call.getInputStream():call.getErrorStream();
            if(raw==null)throw new IOException("无法读取电脑响应（"+status+"）。");
            ByteArrayOutputStream output=new ByteArrayOutputStream();try(InputStream input=raw){byte[] buffer=new byte[16384];int count;while((count=input.read(buffer))>=0){output.write(buffer,0,count);if(output.size()>limit)throw new IOException("电脑返回内容过长，请分段生成。");}}
            byte[] data=output.toByteArray();if(status<200||status>=300){String message="电脑连接失败（"+status+"）。";try{message=new JSONObject(new String(data,"UTF-8")).optString("error",message);}catch(Exception ignored){}throw new IOException(message);}return data;
        }finally{call.disconnect();if(connection==call)connection=null;}
    }
    private void remember(File file,String text,String title)throws Exception {
        JSONArray prior=new JSONArray(prefs.getString("history","[]")),next=new JSONArray();
        next.put(new JSONObject().put("id",file.getName().replace(".wav","")).put("text",text).put("title",title));
        for(int i=0;i<prior.length()&&next.length()<60;i++)next.put(prior.get(i));prefs.edit().putString("history",next.toString()).apply();
    }
    private void begin(int id,JSONObject body) {
        cancel();final int generation=serial;final int[] percent={0};
        MicrosoftSpeech.Request task=new MicrosoftSpeech.Request((value,stage,detail)->{percent[0]=Math.max(percent[0],value);update(id,generation,percent[0],stage,detail,false,null);});active=task;
        new Thread(()->{
            File destination=new File(results,UUID.randomUUID().toString().replace("-","")+".wav");
            try{
                String text=body.getString("text").trim();if(text.isEmpty()||text.length()>1000)throw new IOException("请填写 1–1000 字文稿。");
                String mode=body.getString("mode"),title;
                if(mode.equals("online")){
                    MicrosoftSpeech.Result result=MicrosoftSpeech.synthesize(new File(getCacheDir(),"microsoft"),text,body.getString("voice"),body.getString("speed"),task);
                    task.check();task.report(85,"正在导出 WAV","使用手机音频解码器转换为标准 WAV。");WaveDecoder.convert(result.file,destination,task);task.report(98,"WAV 已保存","正在写入本机生成历史。");title=body.getString("voice").equals("msMale")?"WanLung · 粤语男声":"HiuMaan · 粤语女声";
                }else if(mode.equals("local")){
                    String endpoint=base(body.optString("endpoint")),token=body.optString("token");
                    JSONObject payload=new JSONObject().put("text",text).put("voice_id",body.optString("voice_id")).put("allow_draft",body.optBoolean("allow_draft"));
                    JSONObject created=new JSONObject(new String(request(endpoint,token,"/api/jobs",payload,64000),"UTF-8"));String job=created.getString("id");if(!job.matches("[a-f0-9]{32}"))throw new IOException("电脑返回的任务编号无效。");
                    while(true){task.check();JSONObject state=new JSONObject(new String(request(endpoint,token,"/api/jobs/"+job,null,64000),"UTF-8"));int value=Math.min(94,state.optInt("percent"));task.report(value,state.optString("stage"),state.optString("detail"));if(state.optString("status").equals("error"))throw new IOException(state.optString("detail","电脑生成失败。"));if(state.optString("status").equals("done"))break;SystemClock.sleep(750);}
                    task.report(95,"电脑合成已完成","正在将 WAV 保存到手机。");byte[] wav=request(endpoint,token,"/api/jobs/"+job+"/audio",null,64*1024*1024);if(wav.length<44||!new String(wav,0,4,"US-ASCII").equals("RIFF")||!new String(wav,8,4,"US-ASCII").equals("WAVE"))throw new IOException("电脑返回的 WAV 无效。");task.check();Files.write(destination.toPath(),wav);title="电脑本地模型 · "+body.optString("voice_id");
                }else throw new IOException("请选择有效的合成方式。");
                task.check();remember(destination,text,title);runOnUiThread(()->{if(generation==serial){currentFile=destination;active=null;update(id,generation,100,"合成完成","WAV 和生成记录已保存，可以试听或导出。",true,null);}});
            }catch(Exception error){if(!task.cancelled)update(id,generation,percent[0],"生成未完成",error.getMessage()==null?"请检查网络或电脑状态。":error.getMessage(),false,error.getMessage()==null?"生成失败。":error.getMessage());}
        },"YueStudioSynthesis").start();
    }
    public final class Bridge {
        @JavascriptInterface public String settings(){try{return new JSONObject().put("draft",prefs.getString("draft","")).put("endpoint",prefs.getString("endpoint","")).put("token",prefs.getString("token","")).toString();}catch(Exception e){return "{}";}}
        @JavascriptInterface public void saveDraft(String value){if(value!=null&&value.length()<=1000)prefs.edit().putString("draft",value).apply();}
        @JavascriptInterface public String history(){return prefs.getString("history","[]");}
        @JavascriptInterface public void connectComputer(String endpoint,String token){new Thread(()->{try{String address=base(endpoint);JSONObject data=new JSONObject(new String(request(address,token,"/api/voices",null,64000),"UTF-8"));prefs.edit().putString("endpoint",address).putString("token",token).apply();runOnUiThread(()->eval("studioConnection("+data.toString()+")"));}catch(Exception error){try{JSONObject data=new JSONObject().put("error",error.getMessage());runOnUiThread(()->eval("studioConnection("+data.toString()+")"));}catch(Exception ignored){}}},"StudioPairing").start();}
        @JavascriptInterface public void generate(int id,String json){try{JSONObject body=new JSONObject(json);runOnUiThread(()->begin(id,body));}catch(Exception error){notice("生成参数不正确。");}}
        @JavascriptInterface public void play(){runOnUiThread(()->playFile(currentFile));}
        @JavascriptInterface public void stop(){runOnUiThread(MainActivity.this::cancel);}
        @JavascriptInterface public void openHistory(String id){if(id==null||!id.matches("[a-f0-9]{32}"))return;runOnUiThread(()->{File file=new File(results,id+".wav");if(file.isFile()){currentFile=file;notice("已打开本机历史成品。");playFile(file);}else notice("此历史文件已不存在。");});}
        @JavascriptInterface public void exportWav(){runOnUiThread(()->{if(currentFile==null||!currentFile.isFile()){notice("请先生成或打开成品。");return;}exportFile=currentFile;String name="粤语配音-"+new SimpleDateFormat("yyyyMMdd-HHmmss",Locale.ROOT).format(new Date())+".wav";Intent save=new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("audio/wav").addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_TITLE,name);try{startActivityForResult(save,301);}catch(Exception e){notice("手机无法打开保存位置选择器。");}});}
    }
    @Override protected void onActivityResult(int request,int result,Intent data){super.onActivityResult(request,result,data);if(request!=301||result!=RESULT_OK||data==null||data.getData()==null||exportFile==null)return;File source=exportFile;android.net.Uri uri=data.getData();new Thread(()->{try(InputStream input=new FileInputStream(source);OutputStream output=getContentResolver().openOutputStream(uri)){if(output==null)throw new IOException("无法写入所选位置。");byte[] buffer=new byte[16384];int count;while((count=input.read(buffer))>=0)output.write(buffer,0,count);notice("WAV 已保存到所选位置。");}catch(Exception error){notice("保存失败："+error.getMessage());}},"StudioExport").start();}
    @Override protected void onPause(){stopPlayer();super.onPause();}
    @Override protected void onDestroy(){cancel();if(web!=null){web.removeJavascriptInterface("StudioNative");web.destroy();web=null;}super.onDestroy();}
}
