package org.flowprobe;

import android.app.*;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.IBinder;

/** A single user-started run. No restart after the user or OS stops the process. */
public final class FlowService extends Service {
    private static final String CHANNEL="device-session";
    private static final String STOP="org.flowprobe.STOP";
    private static final int ID=18;
    private FlowControl owner;
    private String last;

    @Override public IBinder onBind(Intent intent){return null;}

    @Override public int onStartCommand(Intent intent,int flags,int id){
        owner=((FlowControl.Port)getApplication()).flowControl();
        if(intent==null || !owner.active || STOP.equals(intent.getAction())){
            if(owner.active) owner.disconnect();
            stopSelf(id);
            return START_NOT_STICKY;
        }
        try {
            NotificationChannel channel=new NotificationChannel(CHANNEL,"Flow connection",
                    NotificationManager.IMPORTANCE_LOW);
            channel.setShowBadge(false);
            getSystemService(NotificationManager.class).createNotificationChannel(channel);
            startForeground(ID,notification("Connecting to the saved PC"),
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_CONNECTED_DEVICE);
            owner.attached(this);
        } catch(RuntimeException error) {
            owner.port.note("Background service unavailable. Check Nearby devices.");
            owner.disconnect();
            stopSelf(id);
        }
        return START_NOT_STICKY;
    }

    private Notification notification(String detail){
        Intent home=new Intent().setClassName(this,"org.flowprobe.MainActivity")
                .addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP|Intent.FLAG_ACTIVITY_CLEAR_TOP);
        int flags=PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT;
        PendingIntent open=PendingIntent.getActivity(this,0,home,flags);
        PendingIntent stop=PendingIntent.getService(this,1,new Intent(this,FlowService.class)
                .setAction(STOP),flags);
        return new Notification.Builder(this,CHANNEL)
                .setSmallIcon(R.drawable.ic_mouse).setContentTitle("Flow Probe")
                .setContentText(detail).setContentIntent(open)
                .setCategory(Notification.CATEGORY_SERVICE)
                .setOnlyAlertOnce(true).setOngoing(true)
                .setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE)
                .addAction(new Notification.Action.Builder(null,"Disconnect",stop).build())
                .build();
    }

    void describe(String detail){
        if(detail.equals(last))return;
        last=detail;
        NotificationManager manager=getSystemService(NotificationManager.class);
        if(manager.areNotificationsEnabled()) manager.notify(ID,notification(detail));
    }

    @Override public void onDestroy(){
        if(owner!=null)owner.detached(this);
        stopForeground(STOP_FOREGROUND_REMOVE);
        super.onDestroy();
    }
}
