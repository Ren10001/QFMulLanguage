package cn.study.yuestudio;
import java.io.File;
public final class TransportCheck {
 public static void main(String[] args)throws Exception{
  MicrosoftSpeech.Request request=new MicrosoftSpeech.Request((percent,stage,detail)->System.out.println("stage="+percent+" "+stage));
  MicrosoftSpeech.Result result=MicrosoftSpeech.synthesize(new File(args[0]),"你好，我哋一齊學廣東話。","msFemale","normal",request);
  System.out.println("cached="+result.cached+" bytes="+result.file.length()+" file="+result.file.getAbsolutePath());
 }
}
