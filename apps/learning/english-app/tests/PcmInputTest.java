package cn.study.english.qingfeng;
import java.io.*;
import java.nio.file.*;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.zip.*;

public final class PcmInputTest {
 private interface Run {void run()throws Exception;}
 private static int checks;
 private static void check(boolean ok,String label){if(!ok)throw new AssertionError(label);checks++;}
 private static void fails(Run action,String label)throws Exception{try{action.run();}catch(IOException expected){checks++;return;}throw new AssertionError(label);}
 private static void little(OutputStream out,long n,int count)throws IOException{for(int i=0;i<count;i++)out.write((int)(n>>(i*8))&255);}
 private static byte[] wav(byte[] pcm,int code,int rate,int channels,boolean extras)throws IOException{
  ByteArrayOutputStream out=new ByteArrayOutputStream();out.write("RIFF".getBytes("US-ASCII"));little(out,36+pcm.length+(extras?14:0),4);out.write("WAVE".getBytes("US-ASCII"));
  if(extras){out.write("JUNK".getBytes("US-ASCII"));little(out,3,4);out.write(new byte[]{1,2,3,0});}
  out.write("fmt ".getBytes("US-ASCII"));little(out,extras?18:16,4);little(out,code,2);little(out,channels,2);little(out,rate,4);little(out,rate*channels*2,4);little(out,channels*2,2);little(out,16,2);if(extras)little(out,0,2);
  out.write("data".getBytes("US-ASCII"));little(out,pcm.length,4);out.write(pcm);return out.toByteArray();
 }
 private static long copy(InputStream in,long length,int channels,ByteArrayOutputStream out)throws IOException{return PcmInput.pump(in,length,channels,(b,o,n)->{int k=Math.min(n,6-(6%(channels*2)));out.write(b,o,k);return k;},()->true);}
 public static void main(String[] args)throws Exception{
  byte[] pcm=new byte[40000];for(int i=0;i<pcm.length;i++)pcm[i]=(byte)(i*7);
  InputStream shortReads=new FilterInputStream(new ByteArrayInputStream(pcm)){@Override public int read(byte[] b,int o,int n)throws IOException{return super.read(b,o,Math.min(3,n));}};
  ByteArrayOutputStream copied=new ByteArrayOutputStream();check(copy(shortReads,-1,1,copied)==pcm.length,"raw byte count");check(java.util.Arrays.equals(pcm,copied.toByteArray()),"short reads and partial writes preserve every sample");
  for(boolean extras:new boolean[]{false,true}){InputStream in=new ByteArrayInputStream(wav(pcm,1,16000,1,extras));PcmInput.Wave h=PcmInput.wave(in);check(h.sampleRate==16000&&h.channels==1&&h.bytes==pcm.length,"wave header and optional chunks");copied.reset();check(copy(in,h.bytes,h.channels,copied)==pcm.length,"wave samples");check(java.util.Arrays.equals(pcm,copied.toByteArray()),"wave position");}
  InputStream stereo=new ByteArrayInputStream(wav(pcm,1,22050,2,false));PcmInput.Wave sh=PcmInput.wave(stereo);copied.reset();check(copy(stereo,sh.bytes,sh.channels,copied)==pcm.length,"stereo align");
  fails(()->PcmInput.wave(new ByteArrayInputStream(wav(pcm,3,16000,1,false))),"float is rejected");
  fails(()->PcmInput.wave(new ByteArrayInputStream(wav(pcm,1,16000,3,false))),"unsupported channel count");
  fails(()->PcmInput.wave(new ByteArrayInputStream(new byte[12])),"bad RIFF rejected");
  fails(()->copy(new ByteArrayInputStream(new byte[]{1}),-1,1,new ByteArrayOutputStream()),"odd raw frame rejected");
  fails(()->copy(new ByteArrayInputStream(new byte[0]),-1,1,new ByteArrayOutputStream()),"empty raw rejected");
  fails(()->copy(new ByteArrayInputStream(pcm),pcm.length+2,1,new ByteArrayOutputStream()),"truncated data rejected");
  fails(()->PcmInput.pump(new ByteArrayInputStream(pcm),-1,1,(b,o,n)->-6,()->true),"negative AudioTrack code");
  fails(()->PcmInput.pump(new ByteArrayInputStream(pcm),-1,1,(b,o,n)->n+2,()->true),"bad sink count");
  AtomicBoolean active=new AtomicBoolean(true);check(PcmInput.pump(new ByteArrayInputStream(pcm),-1,1,(b,o,n)->{active.set(false);return 2;},active::get)==2,"cancel stops after partial output");
  AtomicBoolean first=new AtomicBoolean(true);check(PcmInput.pump(new ByteArrayInputStream(pcm),-1,1,(b,o,n)->first.getAndSet(false)?0:n,()->true)==pcm.length,"transient zero write retries");
  // Actual shipped Chinese praise file has an 18-byte fmt chunk, not the common 16.
  try(InputStream in=Files.newInputStream(Paths.get(args[0]))){PcmInput.Wave h=PcmInput.wave(in);check(h.sampleRate==22050&&h.channels==1,"actual praise format");copied.reset();check(copy(in,h.bytes,h.channels,copied)==h.bytes,"actual praise read");}
  for(int i=1;i<args.length;i++){byte[] actual=Files.readAllBytes(Paths.get(args[i]));copied.reset();check(copy(new ByteArrayInputStream(actual),-1,1,copied)==actual.length,"actual word bytes");check(java.util.Arrays.equals(actual,copied.toByteArray()),"actual word sample identity");}
  // APK assets can be ZIP-compressed: playback uses a stream, never openFd offsets.
  ByteArrayOutputStream zipped=new ByteArrayOutputStream();try(ZipOutputStream z=new ZipOutputStream(zipped)){z.putNextEntry(new ZipEntry("word.pcm"));z.write(pcm);z.closeEntry();}
  try(ZipInputStream z=new ZipInputStream(new ByteArrayInputStream(zipped.toByteArray()))){z.getNextEntry();copied.reset();check(copy(z,-1,1,copied)==pcm.length,"compressed asset stream");check(java.util.Arrays.equals(pcm,copied.toByteArray()),"compressed asset samples");}
  System.out.println("PASS: "+checks+" actual PCM-reader checks: compressed assets, header variants, complete samples, short reads/partial writes, cancellation and bad output codes.");
 }
}
