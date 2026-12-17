package org.flowprobe.smoketest;

import android.app.*;
import android.content.Intent;
import android.os.Bundle;
import android.os.SystemClock;
import android.service.notification.StatusBarNotification;
import java.util.concurrent.atomic.AtomicBoolean;

/** CI instrumentation APK only. Exercise the real two-DEX interface with an
 * idle worker flag. No credentials, sockets or Bluetooth device are required. */
public final class SessionSmoke extends Instrumentation {
    private Application state;
    private Object control;
    private Throwable error;

    @Override public void onCreate(Bundle args){super.onCreate(args);start();}
    private void check(boolean valid,String description){
        if(!valid)throw new AssertionError(description);
    }
    private void setup(){
        try{
            Class<?> type=state.getClass();
            control=type.getMethod("flowControl").invoke(state);
            // A synthetic host report may supply history for a verified tablet
            // slot. No GATT object is present, so it can never permit a write.
            Object keys=type.getField("keyboard").get(state);
            check(keys!=null,"Missing keyboard session");
            Class<?> session=keys.getClass();
            check(session.getField("isKeys").getInt(keys)==1,"Wrong device role");
            session.getField("feature").setInt(keys,9);
            session.getField("ready").setInt(keys,1);
            session.getMethod("received",byte[].class).invoke(keys,new byte[]{9,11,3,2});
            check((Integer)type.getMethod("keyboardLast").invoke(state)==3,"Keyboard channel report");
            check(!(Boolean)type.getMethod("keyboardReady").invoke(state),"History authorised a write");
            check(!(Boolean)type.getMethod("returnDevices",int.class).invoke(state,1),"Unguarded return");
            session.getMethod("disconnect").invoke(keys);
            check((Integer)type.getMethod("keyboardLast").invoke(state)==3,"Lost last channel");
            type.getField("mode").setInt(state,2);
            type.getField("stop").set(state,new AtomicBoolean());
            type.getField("discoveryRunning").setInt(state,1);
            check((Boolean)control.getClass().getMethod("start").invoke(control),"Foreground start");
            type.getMethod("refresh").invoke(state);
        }catch(Throwable problem){error=problem;}
    }
    private Notification find(){
        NotificationManager nm=state.getSystemService(NotificationManager.class);
        for(StatusBarNotification entry:nm.getActiveNotifications()){
            if("device-session".equals(entry.getNotification().getChannelId()))return entry.getNotification();
        }
        return null;
    }
    @Override public void onStart(){
        Bundle report=new Bundle();
        try{
            Intent launch=new Intent().setClassName(getTargetContext(),"org.flowprobe.MainActivity")
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_CLEAR_TASK);
            Activity screen=startActivitySync(launch);
            state=screen.getApplication();
            runOnMainSync(this::setup);
            if(error!=null)throw error;
            for(int i=0;i<60 && find()==null;i++)SystemClock.sleep(100);
            check(find()!=null,"No service notification");
            runOnMainSync(screen::finish);
            for(int i=0;i<50 && !screen.isDestroyed();i++)SystemClock.sleep(100);
            check(screen.isDestroyed(),"Activity did not finish");
            SystemClock.sleep(2800);
            Notification notification=find();
            check(notification!=null && (notification.flags&Notification.FLAG_FOREGROUND_SERVICE)!=0,
                    "Foreground service did not survive activity destruction");
            notification.actions[0].actionIntent.send();
            AtomicBoolean stop=(AtomicBoolean)state.getClass().getField("stop").get(state);
            for(int i=0;i<60 && (!stop.get() || find()!=null);i++)SystemClock.sleep(100);
            check(stop.get() && find()==null,"Disconnect action did not stop the session");
            report.putString("stream","SERVICE_CHECK_PASSED");
            finish(Activity.RESULT_OK,report);
        }catch(Throwable failure){
            report.putString("stream",android.util.Log.getStackTraceString(failure));
            finish(Activity.RESULT_CANCELED,report);
        }
    }
}
