package cn.study.english.qingfeng;

import java.io.*;
import java.util.function.BooleanSupplier;

/** Bounded PCM reader, independent of Android's media extractor/codec service. */
public final class PcmInput {
 public interface Sink { int write(byte[] data,int offset,int count)throws IOException; }
 public static final class Wave {
  public final int sampleRate,channels;public final long bytes;
  Wave(int rate,int channels,long bytes){this.sampleRate=rate;this.channels=channels;this.bytes=bytes;}
 }
 private static final long LIMIT=64L*1024*1024;
 private static byte[] exact(InputStream in,int n)throws IOException{
  byte[] b=new byte[n];int offset=0;
  while(offset<n){int count=in.read(b,offset,n-offset);if(count<0)throw new EOFException("A_HEADER");if(count==0){int one=in.read();if(one<0)throw new EOFException("A_HEADER");b[offset++]=(byte)one;}else offset+=count;}return b;
 }
 private static long little(byte[] b,int offset,int n){long x=0;for(int i=0;i<n;i++)x|=(long)(b[offset+i]&255)<<(8*i);return x;}
 private static boolean tag(byte[] b,int offset,String text){for(int i=0;i<text.length();i++)if(b[offset+i]!=(byte)text.charAt(i))return false;return true;}
 private static void skip(InputStream in,long n)throws IOException{while(n>0){long k=in.skip(n);if(k>0)n-=k;else{if(in.read()<0)throw new EOFException("A_HEADER");n--;}}}
 public static Wave wave(InputStream in)throws IOException{
  byte[] riff=exact(in,12);if(!tag(riff,0,"RIFF")||!tag(riff,8,"WAVE"))throw new IOException("A_WAVE");
  int rate=0,channels=0;long headerBytes=12;
  while(headerBytes<1024*1024){byte[] h=exact(in,8);long size=little(h,4,4);headerBytes+=8;
   if(tag(h,0,"fmt ")){if(size<16||size>4096)throw new IOException("A_FORMAT");byte[] f=exact(in,(int)size);channels=(int)little(f,2,2);rate=(int)little(f,4,4);
    if(little(f,0,2)!=1||(channels!=1&&channels!=2)||rate<8000||rate>48000||little(f,14,2)!=16||little(f,12,2)!=channels*2||little(f,8,4)!=(long)rate*channels*2)throw new IOException("A_FORMAT");
   }else if(tag(h,0,"data")){if(rate==0||size<=0||size>LIMIT||size%(channels*2)!=0)throw new IOException("A_DATA");return new Wave(rate,channels,size);
   }else{if(size>1024*1024)throw new IOException("A_HEADER_LIMIT");skip(in,size);}
   if((size&1)!=0)skip(in,1);headerBytes+=size+(size&1);
  }throw new IOException("A_HEADER_LIMIT");
 }
 /** Handles short input reads, partial AudioTrack writes, EOF and cancellation. */
 public static long pump(InputStream in,long expectedBytes,int channels,Sink sink,BooleanSupplier active)throws IOException{
  if(channels!=1&&channels!=2)throw new IOException("A_CHANNELS");int frame=channels*2;
  if(expectedBytes>LIMIT||expectedBytes< -1||expectedBytes>=0&&expectedBytes%frame!=0)throw new IOException("A_SIZE");
  byte[] block=new byte[8192];long read=0,written=0;
  while(active.getAsBoolean()){
   int wanted=expectedBytes<0?block.length:(int)Math.min(block.length,expectedBytes-read);if(wanted==0)break;
   int filled=0;boolean eof=false;
   while(filled<wanted&&active.getAsBoolean()){int n=in.read(block,filled,wanted-filled);if(n<0){eof=true;break;}if(n==0){int one=in.read();if(one<0){eof=true;break;}block[filled++]=(byte)one;}else filled+=n;}
   if(!active.getAsBoolean())return written;
   if(filled%frame!=0)throw new IOException("A_TRUNCATED_FRAME");if(eof&&expectedBytes>=0&&read+filled<expectedBytes)throw new EOFException("A_TRUNCATED_DATA");
   read+=filled;if(read>LIMIT)throw new IOException("A_SIZE");int offset=0,zeros=0;
   while(offset<filled&&active.getAsBoolean()){
    int n=sink.write(block,offset,filled-offset);if(n<0||n>filled-offset||n%frame!=0)throw new IOException("A_WRITE/"+n);
    if(n==0){if(++zeros>100)throw new IOException("A_WRITE_TIMEOUT");try{Thread.sleep(10);}catch(InterruptedException e){Thread.currentThread().interrupt();return written;}}else{zeros=0;offset+=n;written+=n;}
   }
   if(eof)break;
  }
  if(active.getAsBoolean()&&written==0)throw new IOException("A_EMPTY");return written;
 }
 private PcmInput(){}
}
