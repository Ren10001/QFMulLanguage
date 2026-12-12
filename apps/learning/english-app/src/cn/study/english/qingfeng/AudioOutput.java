package cn.study.english.qingfeng;

import android.content.Context;
import android.media.*;
import android.os.*;
import java.io.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicLong;

/** Checked private audio pack -> PCM -> AudioTrack. No MediaPlayer or TTS. */
public final class AudioOutput implements AutoCloseable {
 public interface Listener {void state(String state,String message);}
 private final AudioAssets assets;private final AudioManager manager;private final Listener listener;
 private final ExecutorService executor=Executors.newSingleThreadExecutor();
 private final AtomicLong generation=new AtomicLong();private final Object lock=new Object();
 private final AudioAttributes attributes=new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build();
 private AudioTrack current;private AudioFocusRequest focus;private volatile boolean closed;
 public AudioOutput(Context context,Listener listener){this.assets=new AudioAssets(context);this.manager=(AudioManager)context.getSystemService(Context.AUDIO_SERVICE);this.listener=listener;}
 private boolean active(long token){return !closed&&generation.get()==token&&!Thread.currentThread().isInterrupted();}
 public void stop(){generation.incrementAndGet();synchronized(lock){if(current!=null){try{current.pause();current.flush();}catch(RuntimeException ignored){}}if(focus!=null){manager.abandonAudioFocusRequest(focus);focus=null;}}}
 private void notify(long token,String state,String message){if(active(token))listener.state(state,message);}
 private void queue(String[] paths,String[] labels,File recording){
  stop();if(closed)return;final long token=generation.get();
  try{executor.execute(()->run(paths,labels,recording,token));}catch(RejectedExecutionException ignored){}
 }
 public void words(String[] ids){String[] paths=new String[ids.length],labels=new String[ids.length];for(int i=0;i<ids.length;i++){if(!ids[i].matches("w[a-f0-9]{10}")){listener.state("error","音频条目无效（A_ID）。");return;}paths[i]="pcm/"+ids[i]+".pcm";labels[i]="第"+(i+1)+" / "+ids.length+"条英语发音";}queue(paths,labels,null);}
 public void praise(){queue(new String[]{"praise.wav"},new String[]{"中文鼓励"},null);}
 public void recording(File file){queue(new String[]{"recording"},new String[]{"录音回听"},file);}
 public void test(){queue(new String[]{"pcm/wab27b729d9.pcm","praise.wav"},new String[]{"英语测试：exchange","中文鼓励测试"},null);}
 public void tone(){queue(new String[]{"#tone"},new String[]{"提示音测试（不读取语音文件）"},null);}
 private static byte[] toneBytes(){byte[] data=new byte[16000*2];for(int i=0;i<16000;i++){double fade=Math.min(1,Math.min(i,15999-i)/640.0);short value=(short)(Math.sin(2*Math.PI*440*i/16000)*4000*fade);data[i*2]=(byte)value;data[i*2+1]=(byte)(value>>8);}return data;}
 private void run(String[] paths,String[] labels,File recording,long token){
  if(!active(token)||paths.length==0)return;
  AudioFocusRequest request=new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK).setAudioAttributes(attributes).setOnAudioFocusChangeListener(change->{if(change<0&&active(token))stop();},new Handler(Looper.getMainLooper())).build();
  String phase="准备音频包";
  try{
   if(recording==null&&!(paths.length==1&&paths[0].equals("#tone")))assets.prepare(message->notify(token,"loading",message));
   phase="取得媒体输出";
   synchronized(lock){if(!active(token))return;if(manager.requestAudioFocus(request)!=AudioManager.AUDIOFOCUS_REQUEST_GRANTED)throw new IOException("A_FOCUS");focus=request;}
   int volume=manager.getStreamVolume(AudioManager.STREAM_MUSIC),max=manager.getStreamMaxVolume(AudioManager.STREAM_MUSIC);
   for(int i=0;i<paths.length&&active(token);i++){
    notify(token,"playing",labels[i]+" · 媒体音量 "+volume+" / "+max+(volume==0?"，请按手机音量键调高":""));
    phase="读取音频";
    try(InputStream in=new BufferedInputStream(recording!=null?new FileInputStream(recording):paths[i].equals("#tone")?new ByteArrayInputStream(toneBytes()):assets.open(paths[i]),16384)){
     int rate=16000,channels=1;long bytes=-1;if(recording!=null||!paths[i].endsWith(".pcm")&&!paths[i].equals("#tone")){PcmInput.Wave wave=PcmInput.wave(in);rate=wave.sampleRate;channels=wave.channels;bytes=wave.bytes;}
     phase="输出声音";
     render(in,rate,channels,bytes,token);
    }
    if(i+1<paths.length&&active(token)){try{Thread.sleep(500);}catch(InterruptedException e){Thread.currentThread().interrupt();return;}}
   }
   notify(token,"done","播放已完成。若未听到，请检查媒体音量及蓝牙／耳机的声音输出位置。");
  }catch(Exception e){notify(token,"error","发音失败［"+phase+" / "+e.getClass().getSimpleName()+" / "+e.getMessage()+"］。请反馈此整条提示。");}
  finally{synchronized(lock){if(focus==request){manager.abandonAudioFocusRequest(request);focus=null;}}}
 }
 private void render(InputStream in,int rate,int channels,long bytes,long token)throws IOException{
  int mask=channels==1?AudioFormat.CHANNEL_OUT_MONO:AudioFormat.CHANNEL_OUT_STEREO;
  int minimum=AudioTrack.getMinBufferSize(rate,mask,AudioFormat.ENCODING_PCM_16BIT);if(minimum<=0)throw new IOException("A_BUFFER/"+minimum);
  AudioTrack track=new AudioTrack.Builder().setAudioAttributes(attributes).setAudioFormat(new AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(rate).setChannelMask(mask).build()).setTransferMode(AudioTrack.MODE_STREAM).setBufferSizeInBytes(Math.max(minimum*2,16384)).build();
  try{
   if(track.getState()!=AudioTrack.STATE_INITIALIZED)throw new IOException("A_INIT");
   synchronized(lock){if(!active(token))return;current=track;track.play();}
   long written=PcmInput.pump(in,bytes,channels,(data,offset,count)->track.write(data,offset,count,AudioTrack.WRITE_BLOCKING),()->active(token));
   long frames=written/(channels*2),deadline=SystemClock.elapsedRealtime()+Math.max(3000,frames*1000/rate+3000);
   while(active(token)&&(track.getPlaybackHeadPosition()&0xffffffffL)<frames){if(SystemClock.elapsedRealtime()>deadline)throw new IOException("A_DRAIN_TIMEOUT");SystemClock.sleep(10);}
  }finally{synchronized(lock){if(current==track)current=null;try{track.pause();track.flush();}catch(RuntimeException ignored){}track.release();}}
 }
 @Override public void close(){closed=true;stop();try{executor.execute(()->assets.close());}catch(RejectedExecutionException ignored){}executor.shutdown();}
}
