package cn.study.english.qingfeng;
import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.os.Build;
import java.util.Calendar;
import java.util.TimeZone;
public final class ReminderReceiver extends BroadcastReceiver {
 static void schedule(Context c){
  android.content.SharedPreferences p=c.getSharedPreferences("qingfeng-english",Context.MODE_PRIVATE);
  AlarmManager alarms=(AlarmManager)c.getSystemService(Context.ALARM_SERVICE);PendingIntent pending=PendingIntent.getBroadcast(c,9,new Intent(c,ReminderReceiver.class),PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);alarms.cancel(pending);
  if(!p.getBoolean("reminder",false))return;if(Build.VERSION.SDK_INT>=33&&c.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)return;
  Calendar when=Calendar.getInstance(TimeZone.getTimeZone("Asia/Shanghai"));when.set(Calendar.HOUR_OF_DAY,p.getInt("hour",20));when.set(Calendar.MINUTE,p.getInt("minute",30));when.set(Calendar.SECOND,0);when.set(Calendar.MILLISECOND,0);if(when.getTimeInMillis()<=System.currentTimeMillis())when.add(Calendar.DATE,1);
  alarms.setWindow(AlarmManager.RTC_WAKEUP,when.getTimeInMillis(),15*60*1000,pending);
 }
 @Override public void onReceive(Context c,Intent i){
  if(Intent.ACTION_BOOT_COMPLETED.equals(i.getAction())){schedule(c);return;}
  if(!c.getSharedPreferences("qingfeng-english",Context.MODE_PRIVATE).getBoolean("reminder",false))return;
  NotificationManager n=(NotificationManager)c.getSystemService(Context.NOTIFICATION_SERVICE);n.createNotificationChannel(new NotificationChannel("daily-english","青峰每日学习",NotificationManager.IMPORTANCE_DEFAULT));
  if(Build.VERSION.SDK_INT<33||c.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)==PackageManager.PERMISSION_GRANTED){PendingIntent open=PendingIntent.getActivity(c,4,new Intent(c,MainActivity.class),PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);Notification notification=new Notification.Builder(c,"daily-english").setSmallIcon(android.R.drawable.ic_dialog_info).setContentTitle("青峰英语 · 今天的词汇计划").setContentText("先复习到期词，再完成今天的新词检查。十几分钟也算进步。").setContentIntent(open).setAutoCancel(true).build();n.notify(1,notification);}
  schedule(c);
 }
}
