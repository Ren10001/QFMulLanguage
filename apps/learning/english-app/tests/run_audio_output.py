"""Run the actual AudioOutput controller against deterministic Android API doubles.
This verifies native wiring and lifecycle, not phone speakers or firmware.
"""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build/audio-controller-tests';OUT.mkdir(parents=True,exist_ok=True)
sources={
'android/content/Context.java':'''package android.content; import android.content.res.AssetManager;import android.content.pm.ApplicationInfo;import java.io.File; public class Context {public static final String AUDIO_SERVICE="audio";public final AssetManager assets;public final android.media.AudioManager manager=new android.media.AudioManager();private final File files;private final ApplicationInfo app=new ApplicationInfo();public Context(String dir){this(dir,"private-main");}public Context(String dir,String sub){assets=new AssetManager(dir);files=new File(dir,sub);files.mkdirs();app.sourceDir=new File(dir,"installed.apk").getPath();}public File getFilesDir(){return files;}public ApplicationInfo getApplicationInfo(){return app;}public AssetManager getAssets(){return assets;}public Object getSystemService(String s){return manager;}}''',
'android/content/pm/ApplicationInfo.java':'''package android.content.pm;public class ApplicationInfo{public String sourceDir;public String[] splitSourceDirs;}''',
'android/content/res/AssetManager.java':'''package android.content.res;import java.io.*;public class AssetManager {public static final int ACCESS_STREAMING=2;public static boolean failRoot,brokenRoot;private final File root;public AssetManager(String path){root=new File(path);}public InputStream open(String path,int mode)throws IOException{if(path.contains("/")||failRoot)throw new FileNotFoundException(path);if(brokenRoot)return new ByteArrayInputStream(new byte[]{1,2,3});return new FileInputStream(new File(root,path));}}''',
'android/os/Looper.java':'''package android.os;public class Looper{public static Looper getMainLooper(){return new Looper();}}''',
'android/os/Handler.java':'''package android.os;public class Handler{public Handler(Looper l){}}''',
'android/os/SystemClock.java':'''package android.os;public class SystemClock{public static long elapsedRealtime(){return System.nanoTime()/1000000;}public static void sleep(long n){try{Thread.sleep(n);}catch(InterruptedException e){Thread.currentThread().interrupt();}}}''',
'android/media/AudioAttributes.java':'''package android.media;public class AudioAttributes{public static final int USAGE_MEDIA=1,CONTENT_TYPE_SPEECH=1;public static class Builder{public Builder setUsage(int i){return this;}public Builder setContentType(int i){return this;}public AudioAttributes build(){return new AudioAttributes();}}}''',
'android/media/AudioFocusRequest.java':'''package android.media;public class AudioFocusRequest{public AudioManager.OnAudioFocusChangeListener listener;public static class Builder{private final AudioFocusRequest r=new AudioFocusRequest();public Builder(int i){}public Builder setAudioAttributes(AudioAttributes a){return this;}public Builder setOnAudioFocusChangeListener(AudioManager.OnAudioFocusChangeListener l,android.os.Handler h){r.listener=l;return this;}public AudioFocusRequest build(){return r;}}}''',
'android/media/AudioManager.java':'''package android.media;public class AudioManager{public static final int AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK=3,AUDIOFOCUS_REQUEST_GRANTED=1,STREAM_MUSIC=3;public interface OnAudioFocusChangeListener{void onAudioFocusChange(int change);}public volatile boolean deny;public volatile AudioFocusRequest focus;public int requestAudioFocus(AudioFocusRequest r){if(deny)return 0;focus=r;return 1;}public int abandonAudioFocusRequest(AudioFocusRequest r){if(focus==r)focus=null;return 1;}public int getStreamVolume(int stream){return 5;}public int getStreamMaxVolume(int stream){return 15;}}''',
'android/media/AudioFormat.java':'''package android.media;public class AudioFormat{public static final int CHANNEL_OUT_MONO=4,CHANNEL_OUT_STEREO=12,ENCODING_PCM_16BIT=2;public int rate,mask;public static class Builder{private final AudioFormat a=new AudioFormat();public Builder setEncoding(int e){return this;}public Builder setSampleRate(int i){a.rate=i;return this;}public Builder setChannelMask(int i){a.mask=i;return this;}public AudioFormat build(){return a;}}}''',
'android/media/AudioTrack.java':'''package android.media;
import java.io.*;import java.util.*;import java.util.concurrent.*;
public class AudioTrack{
public static final int STATE_INITIALIZED=1,MODE_STREAM=1,WRITE_BLOCKING=0;
public static final List<AudioTrack> tracks=new CopyOnWriteArrayList<>();public static volatile int failCode;public static volatile boolean block;
public final ByteArrayOutputStream written=new ByteArrayOutputStream();public final CountDownLatch entering=new CountDownLatch(1),resume=new CountDownLatch(1);public volatile boolean released;private AudioFormat format;
public static int getMinBufferSize(int rate,int mask,int encoding){return 2048;}public int getState(){return 1;}public void play(){}
public int write(byte[] b,int offset,int count,int mode){entering.countDown();if(block)try{resume.await(3,TimeUnit.SECONDS);}catch(InterruptedException e){Thread.currentThread().interrupt();return -3;}if(failCode<0)return failCode;int n=Math.min(count,1024);written.write(b,offset,n);return n;}
public int getPlaybackHeadPosition(){return written.size()/(format.mask==4?2:4);}public void pause(){resume.countDown();}public void flush(){}public void release(){released=true;}
public static class Builder{private final AudioTrack t=new AudioTrack();public Builder setAudioAttributes(AudioAttributes a){return this;}public Builder setAudioFormat(AudioFormat f){t.format=f;return this;}public Builder setTransferMode(int m){return this;}public Builder setBufferSizeInBytes(int n){return this;}public AudioTrack build(){tracks.add(t);return t;}}
}''',
'cn/study/english/qingfeng/AudioOutputTest.java':'''package cn.study.english.qingfeng;
import java.io.*;import java.nio.file.*;import java.util.*;import java.util.concurrent.*;import android.media.*;import android.content.Context;
public class AudioOutputTest{
static int checks;static final Queue<String> events=new ConcurrentLinkedQueue<>();static void check(boolean x,String name){if(!x)throw new AssertionError(name);checks++;}
static void await(String state)throws Exception{long end=System.currentTimeMillis()+5000;while(System.currentTimeMillis()<end){if(events.stream().anyMatch(e->e.startsWith(state+":")))return;Thread.sleep(5);}throw new AssertionError("Missing event "+state+" "+events);}
static AudioTrack latest(){return AudioTrack.tracks.get(AudioTrack.tracks.size()-1);}static void reset(){events.clear();AudioTrack.tracks.clear();AudioTrack.failCode=0;AudioTrack.block=false;}
public static void main(String[] args)throws Exception{
Context context=new Context(args[0]);AudioOutput output=new AudioOutput(context,(s,m)->events.add(s+":"+m));
byte[] word=Files.readAllBytes(Paths.get(args[0],"pcm/wab27b729d9.pcm"));
reset();output.tone();await("done");check(latest().written.size()==32000,"tone generates one second without audio files");
reset();output.words(new String[]{"wab27b729d9"});await("done");check(Arrays.equals(word,latest().written.toByteArray()),"actual English samples reached AudioTrack.write");check(latest().released,"single word resource released");check(context.manager.focus==null,"focus released on completion");
reset();output.words(new String[]{"wab27b729d9","we97166b545"});await("done");check(AudioTrack.tracks.size()==2,"group plays both words");check(AudioTrack.tracks.stream().allMatch(t->t.released),"group resources released");
reset();output.test();await("done");check(AudioTrack.tracks.size()==2,"test routes English and Chinese");check(Arrays.equals(word,AudioTrack.tracks.get(0).written.toByteArray()),"test English samples");byte[] praise;try(InputStream in=Files.newInputStream(Paths.get(args[1]))){PcmInput.Wave w=PcmInput.wave(in);praise=new byte[(int)w.bytes];new DataInputStream(in).readFully(praise);}check(Arrays.equals(praise,latest().written.toByteArray()),"Chinese samples exclude RIFF/fmt headers");
reset();output.recording(new File(args[1]));await("done");check(Arrays.equals(praise,latest().written.toByteArray()),"recording playback WAV path");
reset();AudioTrack.failCode=-6;output.words(new String[]{"wab27b729d9"});await("error");check(events.stream().anyMatch(e->e.contains("A_WRITE/-6")),"system error code is visible");check(latest().released,"error resource released");
reset();output.words(new String[]{"wab27b729d9"});await("done");check(Arrays.equals(word,latest().written.toByteArray()),"recover after write failure");
reset();context.manager.deny=true;output.words(new String[]{"wab27b729d9"});await("error");check(events.stream().anyMatch(e->e.contains("A_FOCUS")),"focus denied diagnostic");check(AudioTrack.tracks.isEmpty(),"no output without focus");context.manager.deny=false;
reset();AudioTrack.block=true;output.words(new String[]{"wab27b729d9","we97166b545"});long end=System.currentTimeMillis()+3000;while(AudioTrack.tracks.isEmpty()&&System.currentTimeMillis()<end)Thread.sleep(5);AudioTrack cancelled=latest();check(cancelled.entering.await(2,TimeUnit.SECONDS),"blocked write entered");output.stop();AudioTrack.block=false;output.words(new String[]{"we97166b545"});await("done");check(cancelled.released,"cancel releases previous track");check(AudioTrack.tracks.size()==2,"cancelled group does not play next stale word");check(events.stream().noneMatch(e->e.startsWith("error:")),"cancel has no spurious error");
output.close();check(context.manager.focus==null,"close abandons focus");System.out.println("PASS: "+checks+" actual AudioOutput-controller checks using Android API doubles; single/group/English+Chinese test, WAV replay, focus denial, cancellation, recovery and full sample identity. Not a device-speaker test.");
}}
'''
}
for name,content in sources.items():
 p=OUT/'src'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content,encoding='utf-8')
# The test assets are local immutable files, and the native sources are compiled unchanged.
fixtures=OUT/'fixtures';(fixtures/'pcm').mkdir(parents=True,exist_ok=True)
import shutil
for name in ['wab27b729d9','we97166b545']:shutil.copyfile(ROOT/'assets/pcm'/f'{name}.pcm',fixtures/'pcm'/f'{name}.pcm')
praise=ROOT.parent/'recitation-app/assets/praise.wav';shutil.copyfile(praise,fixtures/'praise.wav')
# Root-only assets reproduce the failing nested-file access contract.
import zipfile
pack_file=ROOT/'audio-probe/assets/qingfeng-audio.bin'
shutil.copyfile(pack_file,fixtures/'qingfeng-audio.bin')
with zipfile.ZipFile(fixtures/'installed.apk','w')as z:z.write(pack_file,'assets/qingfeng-audio.bin')
with zipfile.ZipFile(fixtures/'empty.apk','w'):pass
shutil.copyfile(ROOT/'audio-probe/src/cn/study/english/qingfeng/AudioPackInfo.java',OUT/'src/cn/study/english/qingfeng/AudioPackInfo.java')
shutil.copyfile(ROOT/'tests/AudioAssetsTest.java',OUT/'src/cn/study/english/qingfeng/AudioAssetsTest.java')
jdk=Path(r'F:\sizhubazi\Vscode2022\BaziAndroid\.tools\jdk\jdk-17.0.18+8\bin')
javafiles=[str(p)for p in (OUT/'src').rglob('*.java')]+[str(ROOT/'src/cn/study/english/qingfeng'/n)for n in ['PcmInput.java','AudioOutput.java','AudioAssets.java']]
(OUT/'classes').mkdir(exist_ok=True)
subprocess.run([str(jdk/'javac.exe'),'-encoding','UTF-8','-d',str(OUT/'classes'),*javafiles],check=True)
subprocess.run([str(jdk/'java.exe'),'-cp',str(OUT/'classes'),'cn.study.english.qingfeng.AudioOutputTest',str(fixtures),str(praise)],check=True)

subprocess.run([str(jdk/'java.exe'),'-cp',str(OUT/'classes'),'cn.study.english.qingfeng.AudioAssetsTest',str(fixtures)],check=True)
