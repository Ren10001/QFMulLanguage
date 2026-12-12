package cn.study.yuestudio;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.net.URI;
import java.net.URL;
import java.net.Proxy;
import java.net.ProxySelector;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.text.SimpleDateFormat;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.TimeZone;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLParameters;
import javax.net.ssl.SSLSocketFactory;
import org.java_websocket.client.WebSocketClient;
import org.java_websocket.handshake.ServerHandshake;

/** Native TLS/WebSocket transport: no WebView cross-origin access or running PC required. */
final class MicrosoftSpeech {
    interface Progress { void update(int percent, String stage, String detail); }
    static final class Result {
        final File file;
        final boolean cached;
        Result(File file, boolean cached) { this.file=file; this.cached=cached; }
    }
    static final class Request {
        final Progress progress;
        Request(Progress progress) { this.progress=progress; }
        void report(int percent, String stage, String detail) { if(progress!=null&&!cancelled) progress.update(percent,stage,detail); }
        volatile boolean cancelled;
        volatile WebSocketClient socket;
        void cancel() { cancelled=true; WebSocketClient active=socket; if(active!=null) active.close(); }
        void check() throws IOException { if(cancelled) throw new IOException("已取消播放。"); }
    }
    private static volatile long skewMillis, clockChecked;
    private static String uuid() { return UUID.randomUUID().toString().replace("-", ""); }
    private static String xml(String text) {
        return text.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("\"","&quot;").replace("'","&apos;");
    }
    private static String voice(String value) {
        if("msMale".equals(value)) return "Microsoft Server Speech Text to Speech Voice (zh-HK, WanLungNeural)";
        if("msFemale".equals(value)) return "Microsoft Server Speech Text to Speech Voice (zh-HK, HiuMaanNeural)";
        throw new IllegalArgumentException("请选择 Microsoft 粤语男女声。");
    }
    private static String rate(String value) {
        if("slow".equals(value)) return "-25%";
        if("normal".equals(value)) return "+0%";
        if("fast".equals(value)) return "+25%";
        throw new IllegalArgumentException("请选择有效语速。");
    }
    private static String timestamp() {
        SimpleDateFormat format=new SimpleDateFormat("EEE MMM dd yyyy HH:mm:ss 'GMT+0000 (Coordinated Universal Time)'",Locale.US);
        format.setTimeZone(TimeZone.getTimeZone("UTC"));
        return format.format(new java.util.Date(System.currentTimeMillis()+skewMillis));
    }
    private static synchronized void clock() throws IOException {
        if(System.currentTimeMillis()-clockChecked<300000) return;
        HttpsURLConnection connection=(HttpsURLConnection)new URL("https://speech.platform.bing.com/consumer/speech/synthesize/readaloud/voices/list?trustedclienttoken="+EdgeConstants.TOKEN).openConnection();
        connection.setConnectTimeout(10000); connection.setReadTimeout(10000); connection.setRequestMethod("HEAD");
        try {
            long server=connection.getDate();
            if(server>0) { skewMillis=server-System.currentTimeMillis(); clockChecked=System.currentTimeMillis(); }
        } finally { connection.disconnect(); }
    }
    static Result synthesize(File directory, String text, String voiceId, String speed, Request request) throws Exception {
        request.report(2,"检查在线合成设置","验证文稿、音色与语速。");
        if(text==null || text.trim().isEmpty() || text.length()>1200) throw new IOException("请填写 1–1200 字的粤语朗读稿。");
        String name=voice(voiceId), tempo=rate(speed);
        text=text.trim().replaceAll("[\\x00-\\x08\\x0B\\x0C\\x0E-\\x1F]", "");
        if(!directory.isDirectory() && !directory.mkdirs()) throw new IOException("无法创建语音缓存。");
        String key=EdgeToken.hex(MessageDigest.getInstance("SHA-256").digest(("edge-yue-v1\n"+EdgeConstants.VERSION+"\n"+name+"\n"+tempo+"\n"+text).getBytes(StandardCharsets.UTF_8)));
        File destination=new File(directory,key+".mp3");
        request.check();
        request.report(6,"检查本地缓存","查找相同文稿、音色与语速的录音。");
        if(destination.isFile() && destination.length()>=256 && destination.length()<=8*1024*1024) {
            destination.setLastModified(System.currentTimeMillis());
            request.report(78,"已读取本地缓存","不需要重新联网生成。");
            return new Result(destination,true);
        }
        request.report(12,"连接 Microsoft 在线服务","等待服务返回语音。");
        clock();
        request.check();
        String url="wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1?TrustedClientToken="
            +EdgeConstants.TOKEN+"&ConnectionId="+uuid()+"&Sec-MS-GEC="+EdgeToken.token((System.currentTimeMillis()+skewMillis)/1000)
            +"&Sec-MS-GEC-Version="+EdgeConstants.VERSION;
        Map<String,String> headers=new HashMap<>();
        headers.put("Origin","chrome-extension://jdiccldimpdaibmpdkjnbmckianbfold");
        headers.put("Pragma","no-cache"); headers.put("Cache-Control","no-cache");
        headers.put("User-Agent","Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0");
        headers.put("Cookie","muid="+uuid().toUpperCase(Locale.ROOT)+";");
        ByteArrayOutputStream audio=new ByteArrayOutputStream();
        CountDownLatch finished=new CountDownLatch(1);
        Exception[] failure={null}; boolean[] complete={false};
        final String manuscript=text;
        WebSocketClient client=new WebSocketClient(new URI(url),headers) {
            @Override protected void onSetSSLParameters(SSLParameters parameters) {
                super.onSetSSLParameters(parameters);
                parameters.setEndpointIdentificationAlgorithm("HTTPS");
            }
            @Override public void onOpen(ServerHandshake handshake) {
                send("X-Timestamp:"+timestamp()+"\r\nContent-Type:application/json; charset=utf-8\r\nPath:speech.config\r\n\r\n"
                    +"{\"context\":{\"synthesis\":{\"audio\":{\"metadataoptions\":{\"sentenceBoundaryEnabled\":\"false\",\"wordBoundaryEnabled\":\"false\"},\"outputFormat\":\"audio-24khz-48kbitrate-mono-mp3\"}}}}\r\n");
                send("X-RequestId:"+uuid()+"\r\nContent-Type:application/ssml+xml\r\nX-Timestamp:"+timestamp()+"Z\r\nPath:ssml\r\n\r\n"
                    +"<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'><voice name='"+name
                    +"'><prosody pitch='+0Hz' rate='"+tempo+"' volume='+0%'>"+xml(manuscript)+"</prosody></voice></speak>");
            }
            @Override public void onMessage(String message) {
                if(message.contains("Path:turn.end\r\n")) { complete[0]=true; finished.countDown(); }
            }
            @Override public void onMessage(ByteBuffer frame) {
                try {
                    if(frame.remaining()<2) throw new IOException("语音帧不完整。");
                    int length=frame.getShort()&65535;
                    if(length>frame.remaining()) throw new IOException("语音帧头不完整。");
                    byte[] header=new byte[length]; frame.get(header);
                    String metadata=new String(header,StandardCharsets.UTF_8);
                    if(!metadata.contains("Path:audio")) throw new IOException("语音响应类型错误。");
                    if(!metadata.contains("Content-Type:audio/mpeg")) {
                        if(frame.remaining()==0) return;
                        throw new IOException("语音格式错误。");
                    }
                    if(audio.size()+frame.remaining()>8*1024*1024) throw new IOException("语音过长，请分段生成。");
                    byte[] bytes=new byte[frame.remaining()]; frame.get(bytes); audio.write(bytes);
                    request.report(35,"正在在线合成并接收语音",String.format(Locale.ROOT,"已接收 %.1f KB；服务未提供完整总量。",audio.size()/1024.0));
                } catch(Exception error) { failure[0]=error; finished.countDown(); close(); }
            }
            @Override public void onClose(int code,String reason,boolean remote) { finished.countDown(); }
            @Override public void onError(Exception error) { failure[0]=error; finished.countDown(); }
        };
        request.socket=client;
        // Honor an Android Wi-Fi/system proxy, without hard-coding the developer PC's address.
        ProxySelector selector=ProxySelector.getDefault();
        if(selector!=null) {
            for(Proxy proxy:selector.select(new URI("https://speech.platform.bing.com"))) {
                if(proxy.type()!=Proxy.Type.DIRECT) { client.setProxy(proxy); break; }
            }
        }
        client.setSocketFactory(SSLSocketFactory.getDefault());
        client.setConnectionLostTimeout(20);
        try {
            request.check();
            if(!client.connectBlocking(12,TimeUnit.SECONDS)) throw new IOException("无法连接 Microsoft，请检查网络。",failure[0]);
            if(!finished.await(60,TimeUnit.SECONDS)) throw new IOException("Microsoft 合成超时，请稍后重试。");
            request.check();
            if(failure[0]!=null) throw new IOException("Microsoft 在线合成失败，请检查网络后重试。",failure[0]);
            if(!complete[0] || audio.size()<256) throw new IOException("Microsoft 未返回完整语音。");
        } finally { client.close(); request.socket=null; }
        File temporary=new File(directory,key+"-"+uuid()+".tmp");
        request.report(72,"正在保存在线录音","等待本地音频写入完成。");
        try {
            Files.write(temporary.toPath(),audio.toByteArray());
            request.check();
            Files.move(temporary.toPath(),destination.toPath(),StandardCopyOption.REPLACE_EXISTING);
        } finally { temporary.delete(); }
        prune(directory,destination);
        request.report(80,"在线录音已保存","准备导出 WAV。");
        return new Result(destination,false);
    }
    private static void prune(File directory,File current) {
        File[] files=directory.listFiles((dir,name)->name.matches("[A-F0-9]{64}\\.mp3"));
        if(files==null) return;
        Arrays.sort(files,Comparator.comparingLong(File::lastModified));
        long total=0; for(File file:files) total+=file.length();
        for(File file:files) {
            if(total<=64*1024*1024) break;
            if(!file.equals(current)) { long size=file.length(); if(file.delete()) total-=size; }
        }
    }
}
