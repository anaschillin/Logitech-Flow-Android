package org.flowprobe;

import android.app.Activity;
import android.app.Application;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.view.View;
import android.widget.TextView;
import android.view.ViewGroup;
import android.widget.CompoundButton;
import org.json.JSONObject;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.Robolectric;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.GraphicsMode;
import java.io.File;
import java.io.FileOutputStream;
import java.util.ArrayList;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=34, application=Application.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
public class NativeDashboardTest {
    private static final String PROFILE="Tablet|192.168.42.23|Personal PC|Work PC|Tablet|MX Master 4|MX Keys B|system";
    private static final String LAYOUT="PC layout includes this tablet\nTap Arm, then cross from PC 1 towards this tablet\nEdge=0  Reply=0  Motion=0\nHorizontal / PC position 2 / tablet position 3\nMove to edge / Keyboard link off / Enabled=1,1,1\nConfirmed 15 / 1800 s\nCurrent=20 s\nHeartbeat in=1  out=1";
    private static final String EVENTS="10:07:04 [INFO] [Bluetooth] Mouse connected on channel 3\n10:07:10 [INFO] [Flow] Registration sent\n10:07:11 [INFO] [Flow] PC layout includes this tablet\n10:07:14 [INFO] [Switching] Armed for one crossing\n10:07:26 [INFO] [Flow] Heartbeats received/sent 1/1\n";
    private final ArrayList<String> commands=new ArrayList<>();
    private NativeDashboard ui;
    private JSONObject model;
    private void start(boolean dark) throws Exception {
        Activity host=Robolectric.buildActivity(Activity.class).setup().get();
        host.setTheme(R.style.Theme_FlowProbe);
        ui=new NativeDashboard(host,(cmd,arg)->{commands.add(cmd);return "";});
        host.setContentView(ui);
        model=new JSONObject().put("profile",dark?PROFILE.replace("system","dark"):PROFILE)
            .put("tab","home").put("filter","All").put("mouse",3).put("keys",3)
            .put("mouseReady",1).put("keysReady",1).put("verified",1).put("mouseSlots",3).put("keysSlots",3)
            .put("snapshot",LAYOUT).put("lines",EVENTS).put("mode",2).put("discoveryRunning",1).put("gate",1);
        ui.render(model);
    }
    private void render(int w,int h,String name) throws Exception {
        ui.measure(View.MeasureSpec.makeMeasureSpec(w,View.MeasureSpec.EXACTLY),View.MeasureSpec.makeMeasureSpec(h,View.MeasureSpec.EXACTLY));
        ui.layout(0,0,w,h);
        Bitmap bitmap=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);
        ui.draw(new Canvas(bitmap));
        File dir=new File("build/previews");dir.mkdirs();
        try(FileOutputStream stream=new FileOutputStream(new File(dir,name+".png"))){
            bitmap.compress(Bitmap.CompressFormat.PNG,100,stream);
        }
    }
    private TextView find(View root,String text){
        if(root instanceof TextView && ((TextView)root).getText().toString().equals(text))return (TextView)root;
        if(root instanceof ViewGroup){
            ViewGroup g=(ViewGroup)root;
            for(int i=0;i<g.getChildCount();i++){
                TextView v=find(g.getChildAt(i),text);if(v!=null)return v;
            }
        }
        return null;
    }
    @Test @Config(qualifiers="w1280dp-h800dp-mdpi")
    public void tablet() throws Exception{
        start(false);
        render(1280,800,"tablet");
        TextView arm=ui.findViewWithTag("arm");
        assertTrue(arm.isShown()&&arm.isEnabled());
        arm.performClick();assertTrue(commands.contains("arm"));
        ui.render(model.put("gate",2));
        assertTrue(arm.getText().toString().startsWith("Disarm"));
        arm.performClick();assertTrue(commands.contains("disarm"));
        ui.render(model.put("gate",0).put("discoveryRunning",0));
        assertTrue(arm.isShown());assertFalse(arm.isEnabled());
        assertFalse(ui.findViewWithTag("mouse3").isEnabled());
        ui.findViewWithTag("mouse1").performClick();assertTrue(commands.contains("mouse1"));
        ((CompoundButton)find(ui,"Switch both")).setChecked(true);
        ui.findViewWithTag("keys2").performClick();assertTrue(commands.contains("both2"));
        ui.render(model.put("keysReady",0));assertFalse(ui.findViewWithTag("mouse1").isEnabled());
        ui.findViewById(102).performClick();
        render(1280,800,"journal");
        ui.findViewWithTag("copy").performClick();assertTrue(commands.contains("copy"));
        find(ui,"Copy summary").performClick();assertTrue(commands.contains("summary"));
        find(ui,"Errors").performClick();assertNotNull(find(ui,"No matching events."));
        find(ui,"Pause scroll").performClick();assertNotNull(find(ui,"Resume scroll"));
        ui.findViewById(103).performClick();
        render(1280,800,"settings");
        assertTrue(ui.findViewWithTag("setting1").isEnabled());
        ui.render(model.put("remembered",44));assertFalse(ui.findViewWithTag("setting1").isEnabled());
    }
    @Test @Config(qualifiers="w1280dp-h800dp-mdpi",application=FlowControlTest.App.class)
    public void autoReturnOnTablet() throws Exception{
        FlowControlTest.App app=(FlowControlTest.App)org.robolectric.RuntimeEnvironment.getApplication();
        app.control.active=true;
        app.ready=true;
        app.control.route.set(1);
        app.control.sync(0,1);
        start(false);
        ui.findViewWithTag("automatic").performClick();
        assertTrue(app.control.enabled);
        assertNotNull(find(ui,"Mouse to PC 1"));
        assertNotNull(find(ui,"Other apps"));
        render(1280,800,"return");
        ui.findViewWithTag("arm").performClick();
        assertTrue(commands.contains("mouse1"));
        ui.findViewWithTag("linked").performClick();
        assertTrue(app.control.both);
        assertTrue(((CompoundButton)ui.findViewWithTag("linked")).isChecked());
        // Re-open the dashboard to check the saved state without capturing
        // the switch thumb in the first frame of its transition.
        start(false);
        assertTrue(((CompoundButton)ui.findViewWithTag("linked")).isChecked());
        ui.render(model.put("snapshot",LAYOUT.replace("Keyboard link off","Keyboard 3 mapped")));
        assertNotNull(find(ui,"Both to PC 1"));
        assertNotNull(find(ui,"Both on tablet"));
        render(1280,800,"linked");
        ui.findViewWithTag("arm").performClick();
        assertTrue(commands.contains("both1"));
        ui.render(model.put("keys",0).put("keysReady",0).put("keysLast",3).put("keysRequested",1)
            .put("keyboardStatus","Away · Waiting for channel 3."));
        assertFalse(ui.findViewWithTag("arm").isEnabled());
        assertFalse(ui.findViewWithTag("keys3").isSelected());
        assertFalse(ui.findViewWithTag("keys1").isSelected());
        assertTrue(ui.findViewWithTag("mouse3").isSelected());
        assertNotNull(find(ui,"Live · Channel 3"));
        assertNotNull(find(ui,"Requested 1 · Last seen on 3"));
        render(1280,800,"waiting");
        ui.render(model.put("keys",3).put("keysReady",1).put("keysRequested",0));
        assertEquals(View.GONE,ui.findViewWithTag("keysHistory").getVisibility());
        assertTrue(ui.findViewWithTag("arm").isEnabled());
        ui.findViewWithTag("linked").performClick();
        ui.findViewWithTag("automatic").performClick();
        assertFalse(app.control.enabled);
        app.control.end();
    }
    @Test @Config(qualifiers="w360dp-h780dp-mdpi")
    public void phone() throws Exception{
        start(true);
        render(360,780,"phone");
        assertTrue(ui.findViewWithTag("arm").getHeight()>=48);
        ui.findViewById(101).performClick();
        render(360,780,"flow");
        assertNotNull(find(ui,"PC layout"));
        ui.render(model.put("gate",0).put("stopping",1));
        assertFalse(ui.findViewWithTag("arm").isEnabled());
    }
}
