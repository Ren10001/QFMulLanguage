package cn.study.english.qingfeng;

import android.content.Context;
import android.content.pm.ApplicationInfo;
import android.content.res.AssetManager;
import java.io.*;
import java.security.*;
import java.util.*;
import java.util.zip.*;

/** Reads one root archive; a direct APK ZIP fallback avoids AssetManager failures. */
public final class AudioAssets implements Closeable {
 public interface Notice {void message(String text);}
 private final Context context;private ZipFile ready;private boolean closed;
 public AudioAssets(Context context){this.context=context;}
 private static MessageDigest digest()throws IOException{try{return MessageDigest.getInstance("SHA-256");}catch(NoSuchAlgorithmException e){throw new IOException("A_PACK_DIGEST",e);}}
 private static String hex(byte[] bytes){StringBuilder s=new StringBuilder();for(byte b:bytes)s.append(String.format(java.util.Locale.ROOT,"%02x",b&255));return s.toString();}
 private static boolean valid(File file)throws IOException{
  if(!file.isFile()||file.length()!=AudioPackInfo.BYTES)return false;
  MessageDigest d=digest();byte[] block=new byte[65536];try(InputStream in=new FileInputStream(file)){int n;while((n=in.read(block))!=-1){if(Thread.currentThread().isInterrupted())throw new InterruptedIOException("A_CANCELLED");d.update(block,0,n);}}
  return hex(d.digest()).equals(AudioPackInfo.SHA256);
 }
 private InputStream fromApk()throws IOException{
  ApplicationInfo app=context.getApplicationInfo();ArrayList<String> sources=new ArrayList<>();if(app.sourceDir!=null)sources.add(app.sourceDir);if(app.splitSourceDirs!=null)Collections.addAll(sources,app.splitSourceDirs);
  IOException last=null;
  for(String source:sources){ZipFile apk=null;try{apk=new ZipFile(source);ZipEntry entry=apk.getEntry("assets/"+AudioPackInfo.FILE);if(entry==null){apk.close();continue;}final ZipFile owned=apk;return new FilterInputStream(apk.getInputStream(entry)){@Override public void close()throws IOException{try{super.close();}finally{owned.close();}}};}catch(IOException e){last=e;if(apk!=null)try{apk.close();}catch(IOException ignored){}}}
  throw new IOException("A_PACK_NOT_IN_APK",last);
 }
 private void copy(File target,boolean direct)throws IOException{
  File temp=new File(target.getPath()+".part");MessageDigest d=digest();long bytes=0;
  try(InputStream in=direct?fromApk():context.getAssets().open(AudioPackInfo.FILE,AssetManager.ACCESS_STREAMING);FileOutputStream out=new FileOutputStream(temp)){
   byte[] block=new byte[65536];int n;while((n=in.read(block))!=-1){if(Thread.currentThread().isInterrupted())throw new InterruptedIOException("A_CANCELLED");bytes+=n;if(bytes>AudioPackInfo.BYTES)throw new IOException("A_PACK_SIZE");d.update(block,0,n);out.write(block,0,n);}out.getFD().sync();
  }catch(IOException|RuntimeException e){temp.delete();throw e;}
  if(bytes!=AudioPackInfo.BYTES||!hex(d.digest()).equals(AudioPackInfo.SHA256)){temp.delete();throw new IOException("A_PACK_HASH");}
  if(target.exists()&&!target.delete()){temp.delete();throw new IOException("A_PACK_REPLACE");}
  if(!temp.renameTo(target)){temp.delete();throw new IOException("A_PACK_SAVE");}
 }
 public synchronized void prepare(Notice notice)throws IOException{
  if(closed)throw new IOException("A_PACK_CLOSED");if(ready!=null)return;
  File dir=new File(context.getFilesDir(),"audio-pack");if(!dir.isDirectory()&&!dir.mkdirs())throw new IOException("A_PACK_DIRECTORY");
  File file=new File(dir,AudioPackInfo.SHA256.substring(0,16)+".zip");
  notice.message("正在核对本机音频包，首次准备请稍候…");
  if(!valid(file)){
   if(dir.getUsableSpace()<AudioPackInfo.BYTES+8L*1024*1024)throw new IOException("A_PACK_NO_SPACE");
   try{copy(file,false);}catch(IOException|RuntimeException first){if(Thread.currentThread().isInterrupted())throw new InterruptedIOException("A_CANCELLED");notice.message("正在使用安装包直读方式准备音频…");try{copy(file,true);}catch(IOException|RuntimeException second){throw new IOException("A_PACK_SOURCE/"+first.getClass().getSimpleName()+"/"+second.getClass().getSimpleName()+":"+second.getMessage(),second);}}
  }
  ZipFile zip=new ZipFile(file);boolean accepted=false;
  try{if(zip.size()!=AudioPackInfo.ENTRIES||zip.getEntry("pcm/wab27b729d9.pcm")==null||zip.getEntry("praise.wav")==null)throw new IOException("A_PACK_INDEX");ready=zip;accepted=true;}finally{if(!accepted)zip.close();}
  notice.message("音频包已校验："+AudioPackInfo.WORDS+"条英语＋中文鼓励，开始播放。");
 }
 public synchronized InputStream open(String name)throws IOException{
  if(closed||ready==null)throw new IOException("A_PACK_NOT_READY");if(!name.matches("pcm/w[a-f0-9]{10}\\.pcm|praise\\.wav"))throw new IOException("A_PACK_PATH");
  ZipEntry entry=ready.getEntry(name);if(entry==null)throw new IOException("A_PACK_ENTRY:"+name);return ready.getInputStream(entry);
 }
 @Override public synchronized void close(){closed=true;if(ready!=null){try{ready.close();}catch(IOException ignored){}ready=null;}}
}
