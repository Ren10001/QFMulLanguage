package cn.study.cantonese;

import java.io.File;

/** Runs the exact Android transport on a desktop JVM, without mocking the speech service. */
public final class MicrosoftSpeechHarness {
    public static void main(String[] args) throws Exception {
        if (args[0].equals("token")) {
            for(int i=1;i<args.length;i++) System.out.println(EdgeToken.token(Long.parseLong(args[i])));
            return;
        }
        MicrosoftSpeech.Request request=new MicrosoftSpeech.Request();
        long start=System.nanoTime();
        MicrosoftSpeech.Result result=MicrosoftSpeech.synthesize(new File(args[1]), "你好，我哋一齊學廣東話。", args[2], args[3], request);
        System.out.println("{\"cached\":"+result.cached+",\"bytes\":"+result.file.length()+",\"elapsed_ms\":"
            +((System.nanoTime()-start)/1000000)+",\"file\":\""+result.file.getAbsolutePath().replace("\\","/")+"\"}");
    }
}
