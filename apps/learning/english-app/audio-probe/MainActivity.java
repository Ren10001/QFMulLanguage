package cn.study.english.qingfeng.audiocheck;
import android.app.Activity;
import android.os.*;
import android.media.AudioManager;
import android.graphics.Color;
import android.widget.*;
import cn.study.english.qingfeng.AudioOutput;

/** Small standalone probe: exactly the production audio reader and output classes. */
public final class MainActivity extends Activity {
 private AudioOutput audio;private TextView log;
 @Override public void onCreate(Bundle state){
  super.onCreate(state);setVolumeControlStream(AudioManager.STREAM_MUSIC);
  ScrollView scroll=new ScrollView(this);LinearLayout root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);int p=(int)(20*getResources().getDisplayMetrics().density);root.setPadding(p,p,p,p);scroll.addView(root);setContentView(scroll);
  TextView title=new TextView(this);title.setText("青峰英语·发音验证 1.1.2");title.setTextSize(23);title.setTextColor(Color.rgb(21,99,88));root.addView(title);
  TextView description=new TextView(this);description.setText("此小包只检查声音，不读取、不修改原App学习记录。\n\n请先点①，听到短提示音后，再点②和③。\n②首次会准备内置音频包，请稍候。\n\n手机："+Build.MANUFACTURER+" "+Build.MODEL+" / Android "+Build.VERSION.RELEASE+"（API "+Build.VERSION.SDK_INT+"）\n");description.setTextSize(16);root.addView(description);
  button(root,"① 只测试提示音（不读文件）",()->audio.tone());
  button(root,"② 测试英语 exchange",()->audio.words(new String[]{"wab27b729d9"}));
  button(root,"③ 测试中文鼓励",()->audio.praise());
  button(root,"连续测试英语＋中文",()->audio.test());
  button(root,"停止",()->{audio.stop();append("已停止。");});
  log=new TextView(this);log.setTextSize(16);log.setTextIsSelectable(true);log.setPadding(0,p,0,0);root.addView(log);
  audio=new AudioOutput(this,(status,message)->runOnUiThread(()->append(message)));
  append("等待测试。无联网权限，无需麦克风权限。若某一步失败，请截取这里的完整提示。");
 }
 private void button(LinearLayout root,String label,Runnable action){Button b=new Button(this);b.setText(label);b.setAllCaps(false);b.setOnClickListener(v->action.run());root.addView(b,new LinearLayout.LayoutParams(-1,-2));}
 private void append(String text){String old=log.getText().toString();if(old.length()>8000)old=old.substring(old.length()-4000);log.setText(old+(old.isEmpty()?"":"\n\n")+text);}
 @Override protected void onPause(){super.onPause();if(audio!=null)audio.stop();}
 @Override protected void onDestroy(){if(audio!=null)audio.close();super.onDestroy();}
}
