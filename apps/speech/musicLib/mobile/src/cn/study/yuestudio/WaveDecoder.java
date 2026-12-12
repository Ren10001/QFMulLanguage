package cn.study.yuestudio;

import android.media.AudioFormat;
import android.media.MediaCodec;
import android.media.MediaExtractor;
import android.media.MediaFormat;
import android.os.SystemClock;
import java.io.File;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.ByteBuffer;

/** Decode the system-supported MP3 format to standard PCM16 WAV for export. */
final class WaveDecoder {
    private static void intLE(RandomAccessFile file,int value)throws IOException { file.write(value);file.write(value>>>8);file.write(value>>>16);file.write(value>>>24); }
    private static void shortLE(RandomAccessFile file,int value)throws IOException { file.write(value);file.write(value>>>8); }
    static void convert(File mp3,File destination,MicrosoftSpeech.Request request)throws Exception {
        MediaExtractor extractor=new MediaExtractor();
        MediaCodec codec=null;
        File temp=new File(destination.getParentFile(),destination.getName()+".part");
        try(RandomAccessFile output=new RandomAccessFile(temp,"rw")) {
            extractor.setDataSource(mp3.getAbsolutePath());
            if(extractor.getTrackCount()<1)throw new IOException("在线录音没有可解码的音轨。");
            extractor.selectTrack(0);
            MediaFormat format=extractor.getTrackFormat(0);
            format.setInteger(MediaFormat.KEY_PCM_ENCODING,AudioFormat.ENCODING_PCM_16BIT);
            codec=MediaCodec.createDecoderByType(format.getString(MediaFormat.KEY_MIME));
            codec.configure(format,null,null,0);codec.start();
            int rate=format.getInteger(MediaFormat.KEY_SAMPLE_RATE),channels=format.getInteger(MediaFormat.KEY_CHANNEL_COUNT);
            output.setLength(0);output.write(new byte[44]);
            boolean inputEnded=false,done=false;
            MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
            long deadline=SystemClock.elapsedRealtime()+60000;
            while(!done) {
                request.check();if(SystemClock.elapsedRealtime()>deadline)throw new IOException("WAV 导出超时。");
                if(!inputEnded) {
                    int index=codec.dequeueInputBuffer(10000);
                    if(index>=0) {
                        ByteBuffer buffer=codec.getInputBuffer(index);
                        int count=extractor.readSampleData(buffer,0);
                        if(count<0) { codec.queueInputBuffer(index,0,0,0,MediaCodec.BUFFER_FLAG_END_OF_STREAM);inputEnded=true; }
                        else { codec.queueInputBuffer(index,0,count,extractor.getSampleTime(),0);extractor.advance(); }
                    }
                }
                int index=codec.dequeueOutputBuffer(info,10000);
                if(index==MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    MediaFormat decoded=codec.getOutputFormat();
                    rate=decoded.getInteger(MediaFormat.KEY_SAMPLE_RATE);channels=decoded.getInteger(MediaFormat.KEY_CHANNEL_COUNT);
                    if(decoded.containsKey(MediaFormat.KEY_PCM_ENCODING)&&decoded.getInteger(MediaFormat.KEY_PCM_ENCODING)!=AudioFormat.ENCODING_PCM_16BIT)throw new IOException("此手机返回的音频格式暂不支持 WAV 导出。");
                } else if(index>=0) {
                    ByteBuffer buffer=codec.getOutputBuffer(index);
                    if(info.size>0 && (info.flags&MediaCodec.BUFFER_FLAG_CODEC_CONFIG)==0) {
                        buffer.position(info.offset);buffer.limit(info.offset+info.size);
                        byte[] data=new byte[info.size];buffer.get(data);output.write(data);
                        if(output.length()>64L*1024*1024)throw new IOException("音频过长，请分段生成。");
                    }
                    done=(info.flags&MediaCodec.BUFFER_FLAG_END_OF_STREAM)!=0;codec.releaseOutputBuffer(index,false);
                }
            }
            int size=(int)output.length()-44;
            if(size<=0)throw new IOException("WAV 没有有效音频数据。");
            output.seek(0);output.writeBytes("RIFF");intLE(output,size+36);output.writeBytes("WAVEfmt ");intLE(output,16);
            shortLE(output,1);shortLE(output,channels);intLE(output,rate);intLE(output,rate*channels*2);shortLE(output,channels*2);shortLE(output,16);output.writeBytes("data");intLE(output,size);
        } finally { extractor.release();if(codec!=null){try{codec.stop();}catch(Exception ignored){}codec.release();} }
        request.check();
        if(!temp.renameTo(destination))throw new IOException("无法保存导出的 WAV。");
    }
}
