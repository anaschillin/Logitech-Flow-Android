package org.flowprobe;

import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.os.*;
import android.provider.Settings;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;

/** Process-owned controls. All calls except the network atomics use the main looper. */
public final class FlowControl {
    public interface Port {
        FlowControl flowControl();
        void shutdown();
        void keepDevices();
        void releaseWaiting();
        void note(String value);
        boolean mouseReady();
        boolean returnMouse(int expectedRoute);
    }
    final Port port;
    final Application app;
    final AtomicInteger gate;
    public final AtomicInteger route=new AtomicInteger();
    public final AtomicBoolean automatic=new AtomicBoolean();
    private final Handler handler=new Handler(Looper.getMainLooper());
    private final ReturnEdge edge;
    private FlowService service;
    boolean active,enabled,across;
    private boolean running,ready,watching;
    private long readyAt;
    private int lastRoute;
    private final BroadcastReceiver display=new BroadcastReceiver(){
        @Override public void onReceive(Context context,Intent intent){
            if(Intent.ACTION_SCREEN_OFF.equals(intent.getAction())){
                automatic.set(false);
                edge.hide();
            }else update();
        }
    };
    private final Runnable tick=new Runnable(){
        @Override public void run(){
            if(!active)return;
            if(!permitted()){
                port.note("Nearby devices permission lost. Stopping Flow.");
                disconnect();
                return;
            }
            if(running)port.keepDevices();
            update();
            if(active)handler.postDelayed(this,2500);
        }
    };
    public FlowControl(Application app,AtomicInteger gate){
        this.app=app;
        this.port=(Port)app;
        this.gate=gate;
        edge=new ReturnEdge(this);
    }
    public boolean isActive(){return active;}
    boolean permitted(){
        return app.checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT)==PackageManager.PERMISSION_GRANTED;
    }
    private boolean unlocked(){
        return app.getSystemService(PowerManager.class).isInteractive() &&
            !app.getSystemService(KeyguardManager.class).isKeyguardLocked();
    }
    private Intent intent(){return new Intent(app,FlowService.class);}

    /** Invoked only from the Connect button while the activity is visible. */
    public boolean start(){
        if(active || !permitted())return false;
        active=true;
        try{
            app.startForegroundService(intent());
            return true;
        }catch(RuntimeException error){
            active=false;
            return false;
        }
    }
    void attached(FlowService instance){
        service=instance;
        IntentFilter filter=new IntentFilter(Intent.ACTION_SCREEN_OFF);
        filter.addAction(Intent.ACTION_SCREEN_ON);
        filter.addAction(Intent.ACTION_USER_PRESENT);
        if(!watching){
            app.registerReceiver(display,filter);
            watching=true;
        }
        handler.removeCallbacks(tick);
        handler.post(tick);
        port.note("Background connection started");
    }
    void detached(FlowService instance){
        if(service!=instance)return;
        service=null;
        if(active)disconnect();
    }
    public void sync(int reading,int working){
        if(!active)return;
        running=working!=0;
        if(!running && reading==0)end();
        else update();
    }
    public void disconnect(){
        if(!active)return;
        end();
        port.shutdown();
    }
    public void end(){
        if(!active)return;
        active=false;
        enabled=across=ready=running=false;
        automatic.set(false);
        route.set(0);
        edge.hide();
        handler.removeCallbacks(tick);
        if(watching){
            app.unregisterReceiver(display);
            watching=false;
        }
        service=null;
        app.stopService(intent());
        port.releaseWaiting();
    }
    boolean setEnabled(boolean on){
        if(on && (!active || !running || gate.get()!=1))return false;
        enabled=on;
        if(!on){
            across=false;
            edge.hide();
        }
        update();
        port.note(on?"Automatic switching enabled for this session":"Automatic switching off");
        return true;
    }
    boolean setAcross(boolean on){
        if(on && (!enabled || !Settings.canDrawOverlays(app)))return false;
        across=on;
        update();
        port.note(across?"Edge strip enabled in other apps":"Edge strip off in other apps");
        return across==on;
    }
    void update(){
        if(!active)return;
        boolean awake=unlocked();
        automatic.set(enabled && running && awake);
        int side=route.get();
        boolean now=running && port.mouseReady();
        if(side!=lastRoute || now!=ready){
            edge.hide();
            lastRoute=side;
            ready=now;
            readyAt=SystemClock.uptimeMillis();
        }
        // Distinguish a fresh HID++ identity check from in-app movement.
        if(ready && gate.get()==3 && automatic.get())gate.compareAndSet(3,7);
        if(across && !Settings.canDrawOverlays(app))across=false;
        if(across && ready && side!=0 && automatic.get() && gate.get()==1)edge.show(side);
        else edge.hideOverlay();
        if(service!=null)service.describe(gate.get()==0?"Waiting for the PC layout":
                !enabled?"Connected · Manual switching":
                !awake?"Connected · Switching paused while locked":
                ready?"Connected · Mouse on tablet":"Connected · Waiting for mouse on channel 3");
    }
    boolean canReturn(int side){
        return active && running && automatic.get() && unlocked() && permitted()
                && gate.get()==1 && side!=0 && route.get()==side && ready && port.mouseReady()
                && SystemClock.uptimeMillis()-readyAt>=1200;
    }
    void requestReturn(int side){
        if(!canReturn(side) || !gate.compareAndSet(1,6))return;
        boolean accepted;
        try{
            accepted=port.returnMouse(side);
        }finally{
            gate.compareAndSet(6,1);
        }
        port.note(accepted?"Return edge · Mouse switch requested to PC 1":
                "Return edge · Mouse unavailable or layout changed");
        update();
    }
    ReturnEdge edge(){return edge;}
}
