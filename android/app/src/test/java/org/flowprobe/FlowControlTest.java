package org.flowprobe;

import android.Manifest;
import android.app.*;
import android.content.Intent;
import android.os.*;
import android.view.View;
import android.widget.CompoundButton;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import org.json.JSONObject;
import org.junit.*;
import org.junit.runner.RunWith;
import org.robolectric.Robolectric;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import static org.junit.Assert.*;
import static org.robolectric.Shadows.shadowOf;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=34, application=FlowControlTest.App.class)
public class FlowControlTest {
    public static class App extends Application implements FlowControl.Port {
        FlowControl control;
        int returns,stops,retries,closed;
        boolean ready,keysReady;
        int keysLast;
        public void onCreate(){
            super.onCreate();
            control=new FlowControl(this,new AtomicInteger(1));
        }
        public FlowControl flowControl(){return control;}
        public void shutdown(){stops++;}
        public void keepDevices(){retries++;}
        public void releaseWaiting(){closed++;}
        public void note(String value){}
        public boolean mouseReady(){return ready;}
        public boolean keyboardReady(){return keysReady;}
        public int keyboardLast(){return keysLast;}
        public boolean returnDevices(int side){
            assertEquals(6,control.gate.get());
            assertEquals(1,side);
            returns++;
            ready=false;
            return true;
        }
    }
    private App app;
    private FlowControl flow;
    private void advance(long ms){shadowOf(Looper.getMainLooper()).idleFor(ms,TimeUnit.MILLISECONDS);}
    @Before public void setup(){
        app=(App)RuntimeEnvironment.getApplication();
        shadowOf(app).grantPermissions(Manifest.permission.BLUETOOTH_CONNECT);
        flow=app.control;
        flow.route.set(1);
    }
    @Test public void serviceLivesWithoutActivityAndStopsFromNotification(){
        assertTrue(flow.start());
        flow.sync(1,0);
        assertFalse(flow.setEnabled(true));
        flow.sync(0,1);
        assertTrue(flow.setEnabled(true));
        var lifecycle=Robolectric.buildService(FlowService.class).create();
        FlowService service=lifecycle.get();
        service.onStartCommand(new Intent(),0,1);
        advance(2600);
        assertTrue(app.retries>=2);
        assertTrue(flow.active);
        service.onStartCommand(new Intent("org.flowprobe.STOP"),0,2);
        int retries=app.retries;
        advance(6000);
        assertEquals(retries,app.retries);
        assertFalse(flow.active || flow.enabled || flow.automatic.get());
        assertEquals(0,flow.route.get());
        assertEquals(1,app.stops);
        assertEquals(1,app.closed);
        lifecycle.destroy();
    }
    @Test public void linkedEdgeWaitsForBothEvenWhenTheMouseArrivesFirst(){
        flow.active=true;
        app.ready=true;
        flow.sync(0,1);
        assertTrue(flow.setEnabled(true));
        flow.setBoth(true);
        assertFalse(flow.offerKeyboard.get());
        flow.gate.set(3);
        flow.update();
        assertEquals(7,flow.gate.get());
        flow.gate.set(1);
        advance(1500);
        flow.requestReturn(1);
        assertEquals(0,app.returns);
        app.keysLast=3;
        app.keysReady=true;
        flow.sync(0,1);
        assertTrue(flow.offerKeyboard.get());
        assertFalse(flow.canReturn(1));
        advance(1300);
        assertTrue(flow.canReturn(1));
        app.keysReady=false;
        flow.requestReturn(1);
        assertEquals(0,app.returns);
        flow.sync(0,1);
        assertTrue(flow.offerKeyboard.get());
        app.keysReady=true;
        flow.sync(0,1);
        advance(1300);
        flow.requestReturn(1);
        assertEquals(1,app.returns);
        assertEquals(1,flow.gate.get());
        assertTrue(new FlowControl(app,new AtomicInteger(0)).both);
        flow.setBoth(false);
        assertFalse(flow.offerKeyboard.get());
        flow.end();
    }
    @Test public void dashboardCanEnableAutoAndCancelPendingReturn() throws Exception {
        Activity activity=Robolectric.buildActivity(Activity.class).setup().get();
        activity.setTheme(R.style.Theme_FlowProbe);
        NativeDashboard ui=new NativeDashboard(activity,(cmd,arg)->"");
        activity.setContentView(ui);
        flow.active=true;
        app.ready=true;
        flow.sync(0,1);
        JSONObject state=new JSONObject()
            .put("profile","Tablet|192.168.42.23|Personal PC|Work PC|Tablet|MX Master 4|MX Keys B|system")
            .put("mode",2).put("discoveryRunning",1).put("gate",1).put("verified",1)
            .put("mouseReady",1).put("mouse",3).put("mouseSlots",3)
            .put("snapshot","PC layout includes this tablet\nTap Arm\nEdge=0\nHorizontal / PC position 2 / tablet position 3\nMove to edge");
        ui.render(state);
        CompoundButton auto=ui.findViewWithTag("automatic");
        assertTrue(auto.isEnabled());
        auto.performClick();
        assertTrue(flow.enabled && flow.automatic.get());
        assertFalse(flow.across);
        assertEquals(View.VISIBLE,ui.findViewWithTag("overlay").getVisibility());
        assertFalse(flow.canReturn(1));
        advance(1300);
        assertTrue(flow.canReturn(1));
        View source=new View(activity){
            @Override public boolean hasWindowFocus(){return true;}
        };
        activity.setContentView(source);
        flow.edge().schedule(source,1);
        advance(250);
        flow.edge().cancel(source);
        advance(500);
        assertEquals(0,app.returns);
        flow.edge().schedule(source,1);
        flow.route.set(2);
        advance(500);
        assertEquals(0,app.returns);
        flow.route.set(1);
        flow.edge().schedule(source,1);
        advance(500);
        assertEquals(1,app.returns);
        assertEquals(1,flow.gate.get());
        assertFalse(flow.canReturn(1));
        flow.sync(0,0);
        assertFalse(flow.active || flow.enabled);
    }
    @Test public void stripRejectsOtherDevicesCornersDragsAndMissingCtrl(){
        assertTrue(ReturnEdge.accepts(1,true,"MX Master 4",0,false));
        assertTrue(ReturnEdge.accepts(9,true,"MX Master 4 Mouse",0,true));
        assertFalse(ReturnEdge.accepts(9,true,"MX Master 4",0,false));
        assertFalse(ReturnEdge.accepts(1,true,"MX Master 4",1,false));
        assertFalse(ReturnEdge.accepts(1,false,"MX Master 4",0,false));
        assertFalse(ReturnEdge.accepts(1,true,"Another mouse",0,false));
        assertTrue(ReturnEdge.inside(1,1,300,900,600,8));
        assertTrue(ReturnEdge.inside(2,899,300,900,600,8));
        assertTrue(ReturnEdge.inside(3,450,1,900,600,8));
        assertTrue(ReturnEdge.inside(12,450,598,900,600,8));
        assertFalse(ReturnEdge.inside(1,1,1,900,600,8));
        assertFalse(ReturnEdge.inside(1,899,300,900,600,8));
        assertFalse(ReturnEdge.inside(1,Float.NaN,300,900,600,8));
    }
}
