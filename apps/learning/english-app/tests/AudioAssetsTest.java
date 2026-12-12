package cn.study.english.qingfeng;
import android.content.Context;
import android.content.res.AssetManager;
import java.io.*;
import java.nio.file.*;
import java.util.*;
public final class AudioAssetsTest {
 interface Run{void run()throws Exception;}static int checks;
 static void check(boolean ok,String why){if(!ok)throw new AssertionError(why);checks++;}
 static void fails(Run run,String text)throws Exception{try{run.run();}catch(IOException e){check(e.getMessage().contains(text),text+" actual:"+e);return;}throw new AssertionError("Expected "+text);}
 static byte[] all(InputStream in)throws IOException{try(InputStream stream=in;ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[] b=new byte[4096];int n;while((n=stream.read(b))!=-1)out.write(b,0,n);return out.toByteArray();}}
 static File cache(Context c){return new File(c.getFilesDir(),"audio-pack/"+AudioPackInfo.SHA256.substring(0,16)+".zip");}
 public static void main(String[] args)throws Exception{
  String root=args[0],runSuffix=String.valueOf(System.nanoTime());byte[] word=Files.readAllBytes(Paths.get(root,"pcm/wab27b729d9.pcm"));
  Context normal=new Context(root,"assets-normal"+runSuffix);fails(()->normal.getAssets().open("pcm/wab27b729d9.pcm",2),"pcm/wab27b729d9.pcm");
  AudioAssets a=new AudioAssets(normal);a.prepare(m->{});check(Arrays.equals(word,all(a.open("pcm/wab27b729d9.pcm"))),"root archive works despite every nested asset lookup failing");check(cache(normal).length()==AudioPackInfo.BYTES,"complete private pack");
  fails(()->a.open("pcm/w0000000000.pcm"),"A_PACK_ENTRY");fails(()->a.open("../private-state.json"),"A_PACK_PATH");a.close();fails(()->a.open("praise.wav"),"A_PACK_NOT_READY");
  try(FileOutputStream out=new FileOutputStream(cache(normal))){out.write(new byte[]{1,2});}
  AudioAssets repaired=new AudioAssets(normal);repaired.prepare(m->{});check(Arrays.equals(word,all(repaired.open("pcm/wab27b729d9.pcm"))),"corrupt cache repaired with hash validation");repaired.close();
  AssetManager.failRoot=true;Context fallback=new Context(root,"assets-apk-fallback"+runSuffix);AudioAssets b=new AudioAssets(fallback);List<String> notices=new ArrayList<>();b.prepare(notices::add);check(Arrays.equals(word,all(b.open("pcm/wab27b729d9.pcm"))),"direct APK ZIP fallback");check(notices.stream().anyMatch(m->m.contains("安装包直读")),"fallback notice");b.close();
  Context split=new Context(root,"assets-split-fallback"+runSuffix);split.getApplicationInfo().sourceDir=Paths.get(root,"empty.apk").toString();split.getApplicationInfo().splitSourceDirs=new String[]{Paths.get(root,"installed.apk").toString()};AudioAssets c=new AudioAssets(split);c.prepare(m->{});check(Arrays.equals(word,all(c.open("pcm/wab27b729d9.pcm"))),"split APK fallback");c.close();
  Context missing=new Context(root,"assets-missing"+runSuffix);missing.getApplicationInfo().sourceDir=Paths.get(root,"empty.apk").toString();AudioAssets d=new AudioAssets(missing);fails(()->d.prepare(m->{}),"A_PACK_NOT_IN_APK");check(!cache(missing).exists(),"failed pack never marked ready");d.close();
  AssetManager.failRoot=false;AssetManager.brokenRoot=true;AudioAssets e=new AudioAssets(new Context(root,"assets-bad-source"+runSuffix));e.prepare(m->{});check(Arrays.equals(word,all(e.open("pcm/wab27b729d9.pcm"))),"bad AssetManager bytes fall back to checked APK ZIP");e.close();AssetManager.brokenRoot=false;
  System.out.println("PASS: "+checks+" actual AudioAssets checks: reproduced nested FileNotFoundException, root archive, private cache/hash repair, direct/base/split APK fallback, bad source and missing-entry diagnostics. Android API doubles, not a phone test.");
 }
}
