package org.flowprobe;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.provider.Settings;
import android.content.res.ColorStateList;
import android.content.res.Configuration;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.SystemClock;
import android.text.*;
import android.view.*;
import android.widget.*;

import com.google.android.material.bottomnavigation.BottomNavigationView;
import com.google.android.material.button.MaterialButton;
import com.google.android.material.card.MaterialCardView;
import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.google.android.material.materialswitch.MaterialSwitch;
import com.google.android.material.navigation.NavigationBarView;
import com.google.android.material.navigationrail.NavigationRailView;
import com.google.android.material.textfield.TextInputEditText;
import com.google.android.material.textfield.TextInputLayout;
import org.json.JSONObject;
import java.util.Locale;
import java.util.function.BiFunction;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import static android.view.ViewGroup.LayoutParams.MATCH_PARENT;
import static android.view.ViewGroup.LayoutParams.WRAP_CONTENT;

/** Foreground-only UI. All user actions go through the application's guarded
 * dispatcher. No GATT handles, peer messages or key material enter these views. */
public final class NativeDashboard extends LinearLayout {
    private final Activity host;
    private final FlowControl control;
    private final BiFunction<String,String,String> actions;
    private static final String[] TABS={"home","flow","logs","settings"};
    private static final String[] TITLES={"Home","Flow","Logs","Settings"};
    private static final String[] FILTERS={"All","Bluetooth","Flow","Switching","Errors"};
    private static final int[] ICONS={R.drawable.ic_home,R.drawable.ic_flow,R.drawable.ic_logs,R.drawable.ic_settings};
    private static final int[] CHANNELS={R.drawable.ic_monitor,R.drawable.ic_laptop,R.drawable.ic_tablet};
    private static final Pattern ORDER=Pattern.compile("^(.*?) / PC position ([123]) / tablet position ([123])$");
    private static final Pattern TIMER=Pattern.compile(" +(\\d+) s$");
    private static final int WHITE=0xffffffff, MINT=0xff89efd1, STEEL=0xffb9d6de, NAVY=0xff103544;
    private final boolean rail,wide,compact;
    private int bg,surface,ink,muted,line,soft,accent,active,contrast,danger;
    private String tab="",filter="All",appearance="",draftTheme="",lastLines="",lastDiagram="";
    private String[] profile;
    private JSONObject state;
    private LinearLayout page;
    private ScrollView scroll,eventScroll;
    private NavigationBarView navigation;
    private MaterialButton arm,connect,listen,saved,save,forget,pause;
    private TextView badge,stage,hint,routeCaption,step,how,details,session,checkResult,logCount,events,profileHint,saveHint;
    private LinearLayout route;
    private MaterialSwitch linked,automatic;
    private MaterialButton otherApps;
    private final DeviceCard[] devices=new DeviceCard[2];
    private final MaterialButton[] filters=new MaterialButton[5], themes=new MaterialButton[3];
    private final TextInputEditText[] edits=new TextInputEditText[7];
    private boolean both,paused;
    private long deadline;
    private String lastTimer="";
    private final Runnable tick=this::countdown;

    public NativeDashboard(Activity activity,BiFunction<String,String,String> actions) {
        super(activity);
        this.host=activity;
        this.control=activity.getApplication() instanceof FlowControl.Port?
                ((FlowControl.Port)activity.getApplication()).flowControl():null;
        both=control!=null && control.both;
        this.actions=actions;
        Configuration c=getResources().getConfiguration();
        rail=c.screenWidthDp>=660 && c.screenHeightDp>=400;
        wide=c.screenWidthDp>=960 && c.fontScale<=1.3f;
        compact=c.screenWidthDp<420 || c.fontScale>1.3f;
        setOrientation(rail?HORIZONTAL:VERTICAL);
        setSaveFromParentEnabled(false);
    }
    private int dp(int value){return Math.round(value*getResources().getDisplayMetrics().density);}
    private void pad(View v,int h,int y){v.setPadding(dp(h),dp(y),dp(h),dp(y));}
    private LinearLayout box(boolean horizontal){
        LinearLayout l=new LinearLayout(host);
        l.setOrientation(horizontal?HORIZONTAL:VERTICAL);
        if(horizontal)l.setGravity(Gravity.CENTER_VERTICAL);
        return l;
    }
    private <T extends View> T add(LinearLayout p,T v,int w,int h,float weight,int gap){
        LayoutParams lp=new LayoutParams(w,h,weight);
        if(p.getOrientation()==HORIZONTAL)lp.setMarginStart(dp(gap));else lp.topMargin=dp(gap);
        p.addView(v,lp);
        return v;
    }
    private <T extends View> T stack(LinearLayout p,T v,int gap){
        return add(p,v,MATCH_PARENT,WRAP_CONTENT,0,gap);
    }
    private <T extends View> T cell(LinearLayout p,T v,int gap){
        return add(p,v,0,WRAP_CONTENT,1,gap);
    }
    private <T extends View> T fit(LinearLayout p,T v,int gap){
        return add(p,v,WRAP_CONTENT,WRAP_CONTENT,0,gap);
    }
    private TextView label(String title,int size,int color,boolean bold){
        TextView v=new TextView(host);
        v.setText(title);v.setTextColor(color);v.setTextSize(size);
        v.setTypeface(Typeface.create(bold?"sans-serif-medium":"sans-serif",Typeface.NORMAL));
        v.setIncludeFontPadding(false);
        v.setLineSpacing(dp(2),1);
        if(size>=20)v.setLetterSpacing(-.025f);
        return v;
    }
    private GradientDrawable shape(int color,int radius){
        GradientDrawable d=new GradientDrawable();
        d.setColor(color);d.setCornerRadius(dp(radius));return d;
    }
    private LinearLayout card(LinearLayout parent,int gap){
        MaterialCardView card=new MaterialCardView(host);
        card.setRadius(dp(22));card.setCardElevation(0);card.setCardBackgroundColor(surface);
        card.setStrokeColor(line);card.setStrokeWidth(dp(1));
        LinearLayout body=box(false);pad(body,compact?14:21,compact?12:21);
        card.addView(body,new FrameLayout.LayoutParams(MATCH_PARENT,WRAP_CONTENT));
        if(parent.getOrientation()==HORIZONTAL)cell(parent,card,gap);else stack(parent,card,gap);
        return body;
    }
    private void tint(MaterialButton b,int fill,int fg,int border){
        b.setBackgroundTintList(ColorStateList.valueOf(fill));b.setTextColor(fg);
        b.setIconTint(ColorStateList.valueOf(fg));
        b.setStrokeWidth(border==0?0:dp(1));b.setStrokeColor(ColorStateList.valueOf(border));
    }
    private MaterialButton button(String title,int icon,Runnable action){
        MaterialButton b=new MaterialButton(host);
        b.setAllCaps(false);b.setText(title);b.setTextSize(14);b.setLetterSpacing(0);
        b.setCornerRadius(dp(15));b.setMinimumHeight(dp(48));b.setMinHeight(dp(48));
        b.setMinimumWidth(dp(48));b.setMinWidth(dp(48));b.setInsetTop(0);b.setInsetBottom(0);
        b.setStateListAnimator(null);b.setElevation(0);b.setGravity(Gravity.CENTER);
        b.setMaxLines(4);b.setSingleLine(false);pad(b,compact?8:13,10);
        if(icon!=0){
            b.setIconResource(icon);b.setIconSize(dp(19));b.setIconPadding(dp(title.isEmpty()?0:7));
            b.setIconGravity(MaterialButton.ICON_GRAVITY_TEXT_START);
        }
        tint(b,surface,ink,line);
        b.setOnClickListener(v->action.run());
        return b;
    }
    private void enable(MaterialButton b,boolean ready){
        b.setEnabled(ready);b.setAlpha(ready?1f:.58f);
    }
    private int n(String key){return state.optInt(key,0);}
    private String str(String key){return state.optString(key,"");}
    private boolean busy(){return n("discoveryRunning")!=0||n("authBusy")!=0;}
    private int gate(){return n("mode")==2 && n("discoveryRunning")==1 && n("stopping")==0?n("gate"):0;}
    private String send(String cmd,String arg){
        String result;
        try {result=actions.apply(cmd,arg);}
        catch(RuntimeException problem){result="Action failed. Check permissions and reconnect.";}
        if(result!=null&&!result.isEmpty())Toast.makeText(host,result,Toast.LENGTH_SHORT).show();
        return result;
    }
    private void send(String cmd){send(cmd,"");}
    private void confirm(String title,String description,String action,String cmd){
        new MaterialAlertDialogBuilder(host).setTitle(title).setMessage(description)
                .setNegativeButton("Cancel",null).setPositiveButton(action,(d,id)->send(cmd)).show();
    }
    private void palette(String choice){
        appearance=choice;
        boolean dark=choice.equals("dark")||(choice.equals("system")&&
                (getResources().getConfiguration().uiMode&Configuration.UI_MODE_NIGHT_MASK)==Configuration.UI_MODE_NIGHT_YES);
        bg=dark?0xff0f191f:0xfff3f6f8;surface=dark?0xff19272f:WHITE;
        ink=dark?0xffedf5fa:0xff142e3c;muted=dark?0xffadc0ca:0xff526976;
        line=dark?0xff344952:0xffdae4e8;soft=dark?0xff22363e:0xffeef4f6;
        accent=dark?0xff80e6ce:0xff006c65;active=dark?0xff153f3c:0xffdaf4ed;
        contrast=dark?0xff05362e:WHITE;danger=dark?0xffffb5ad:0xffa33d38;
    }
    private void shell(){
        removeAllViews();setBackgroundColor(bg);
        navigation=rail?new NavigationRailView(host):new BottomNavigationView(host);
        navigation.setBackgroundColor(surface);
        navigation.setLabelVisibilityMode(NavigationBarView.LABEL_VISIBILITY_LABELED);
        ColorStateList colors=new ColorStateList(new int[][]{{android.R.attr.state_checked},{}},new int[]{accent,muted});
        navigation.setItemIconTintList(colors);navigation.setItemTextColor(colors);
        navigation.setItemActiveIndicatorColor(ColorStateList.valueOf(active));
        for(int i=0;i<TABS.length;i++) {
            navigation.getMenu().add(0,100+i,i,TITLES[i]).setIcon(ICONS[i]);
        }
        if(rail){
            NavigationRailView r=(NavigationRailView)navigation;
            ImageView mark=new ImageView(host);mark.setImageResource(R.drawable.ic_probe);
            pad(mark,0,14);r.addHeaderView(mark);
            add(this,r,dp(90),MATCH_PARENT,0,0);
        }
        scroll=new ScrollView(host);scroll.setFillViewport(true);scroll.setVerticalScrollBarEnabled(false);
        add(this,scroll,rail?0:MATCH_PARENT,rail?MATCH_PARENT:0,1,0);
        if(!rail)add(this,navigation,MATCH_PARENT,WRAP_CONTENT,0,0);
        int initial=0;
        for(int i=0;i<TABS.length;i++)if(TABS[i].equals(str("tab")))initial=i;
        navigation.setSelectedItemId(initial+100);
        navigation.setOnItemSelectedListener(item->{
            String next=TABS[item.getItemId()-100];
            if(!tab.equals(next)){send("tab"+next);open(next);paintState();}
            return true;
        });
        open(TABS[initial]);
    }
    private void open(String where){
        removeCallbacks(tick);arm=null;tab=where;lastDiagram="";lastLines="";
        scroll.removeAllViews();
        page=box(false);
        pad(page,wide?34:compact?14:22,wide?26:compact?11:16);
        scroll.addView(page,new FrameLayout.LayoutParams(MATCH_PARENT,WRAP_CONTENT));
        LinearLayout heading=stack(page,box(true),0);
        String title=tab.equals("home")?"Flow Probe":tab.equals("flow")?"Flow":tab.equals("logs")?"Diagnostics":"Settings";
        TextView h=cell(heading,label(title,compact?25:30,ink,true),0);h.setAccessibilityHeading(true);
        if(tab.equals("home")||tab.equals("flow")){
            fit(heading,button("Copy logs",R.drawable.ic_copy,()->send("copy")),10);
            buildFlowPanel();
            if(tab.equals("home"))buildDevices();else buildSession();
        }else if(tab.equals("logs"))buildJournal();else buildSettings();
        scroll.scrollTo(0,0);
    }
    public void render(JSONObject updated){
        state=updated;
        if(gate()!=2){deadline=0;lastTimer="";}
        String[] next=str("profile").split("\\|",-1);
        if(next.length!=8)return;
        profile=next;
        if(navigation==null||!appearance.equals(profile[7])){
            palette(profile[7]);filter=str("filter");if(filter.isEmpty())filter="All";
            shell();
        }
        paintState();
    }
    private void paintState(){
        if(tab.equals("home")||tab.equals("flow")){
            paintFlow();
            if(tab.equals("home"))paintDevices();else paintSession();
        } else if(tab.equals("logs"))paintJournal();else paintSettings();
    }

    private void buildFlowPanel(){
        LinearLayout panel=stack(page,box(wide),compact?12:18);
        GradientDrawable wash=new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{0xff0c2b3c,0xff125651});
        wash.setCornerRadius(dp(24));panel.setBackground(wash);
        pad(panel,wide?28:18,wide?26:compact?14:19);
        LinearLayout copy=wide?cell(panel,box(false),0):stack(panel,box(false),0);
        badge=stack(copy,label("",12,STEEL,true),0);badge.setLetterSpacing(.08f);
        stage=stack(copy,label("",compact?23:28,WHITE,true),9);
        hint=stack(copy,label("",15,0xffd1e3e7,false),7);
        LinearLayout controls=stack(copy,box(true),compact?13:18);
        arm=cell(controls,button("Arm switching",0,()->{
            if(control!=null && control.enabled)send(both?"both1":"mouse1");
            else send(gate()==2?"disarm":"arm");
        }),0);
        connect=cell(controls,button("Connect Flow",0,this::connection),9);
        arm.setTag("arm");connect.setTag("flow");
        LinearLayout options=stack(copy,box(true),9);
        automatic=cell(options,new MaterialSwitch(host),0);
        automatic.setText("Auto switch");automatic.setTextColor(WHITE);
        automatic.setTextSize(15);automatic.setSwitchPadding(dp(10));automatic.setMinHeight(dp(48));
        automatic.setTag("automatic");
        automatic.setOnClickListener(v->{
            if(control!=null)control.setEnabled(automatic.isChecked());
            paintState();
        });
        otherApps=fit(options,button("Other apps",0,this::otherApps),8);
        otherApps.setTag("overlay");
        if(wide||tab.equals("flow")){
            LinearLayout screens=wide?cell(panel,box(false),26):stack(panel,box(false),22);
            route=stack(screens,box(true),0);
            routeCaption=stack(screens,label("",13,STEEL,false),12);
            routeCaption.setGravity(Gravity.CENTER);
        }else route=null;
    }
    private void connection(){
        if(busy()){send("stop");return;}
        String result=send("connect","");
        if((result==null || result.isEmpty()) && android.os.Build.VERSION.SDK_INT>=33 &&
                host.checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)!=
                    android.content.pm.PackageManager.PERMISSION_GRANTED){
            host.requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS},18);
        }
    }
    private void otherApps(){
        if(control==null || !control.enabled)return;
        if(control.across){control.setAcross(false);paintFlow();return;}
        boolean allowed=Settings.canDrawOverlays(host);
        new MaterialAlertDialogBuilder(host).setTitle("Return from other apps?")
            .setMessage("Flow Probe shows a thin green strip in the middle of the shared edge. "+
                "Hover there for half a second to send "+(both?"both devices":"the mouse")+" to PC 1. The strip takes up 6 dp and can intercept touches there. "+
                (allowed?"This lasts until you turn it off or disconnect.":
                "Allow display over other apps for Flow Probe, then come back and tap Other apps again."))
            .setNegativeButton("Cancel",null)
            .setPositiveButton(allowed?"Show strip":"Open settings",(dialog,which)->{
                if(allowed){control.setAcross(true);paintFlow();return;}
                try{
                    host.startActivity(new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                        Uri.parse("package:"+host.getPackageName())));
                }catch(RuntimeException unavailable){
                    Toast.makeText(host,"Open Android Settings and find Display over other apps.",Toast.LENGTH_LONG).show();
                }
            }).show();
    }
    @Override public boolean dispatchHoverEvent(MotionEvent event){
        if(control!=null && control.enabled && !host.isInMultiWindowMode())control.edge().hover(this,event);
        return super.dispatchHoverEvent(event);
    }
    @Override public boolean dispatchTouchEvent(MotionEvent event){
        if(control!=null)control.edge().cancel(this);
        return super.dispatchTouchEvent(event);
    }
    @Override public void onWindowFocusChanged(boolean focused){
        super.onWindowFocusChanged(focused);
        if(!focused && control!=null)control.edge().cancel(this);
    }
    private void paintFlow(){
        int g=gate();
        boolean auto=control!=null && control.enabled;
        boolean strip=auto && control.across;
        String[] rows=str("snapshot").split("\n",-1);
        boolean activeSession=n("discoveryRunning")==1&&n("mode")==2;
        boolean report=rows.length>4&&rows[2].startsWith("Edge=");
        boolean confirmed=activeSession&&report&&rows[0].equals("PC layout includes this tablet");
        boolean ready=n("verified")==1&&n("mouse")==3&&n("mouseReady")==1;
        boolean pairedReady=ready && (!both || (n("keys")==3 && n("keysReady")==1));
        String heading="Connect your mouse",help="Wake the mouse on channel 3 and tap Connect on its card.";
        String status="FLOW OFFLINE";
        if(n("stopping")!=0){heading="Disconnecting";help="Closing this session.";}
        else if(n("authBusy")!=0){heading="Checking the mouse";help="Keep the mouse awake on channel 3.";}
        else if(activeSession){
            status=confirmed?"LAYOUT CONFIRMED":"FLOW SESSION";
            heading=confirmed?"Layout received":"Connecting to PC";
            help=confirmed?rows[1]:rows[0];
            if(auto && g==1){
                int side=control.route.get();
                heading=ready?(both&&pairedReady?"Both on tablet":"Mouse on tablet"):"Auto switch on";
                String modifier=(side&8)==0?"":"Hold Ctrl and ";
                if(ready && !pairedReady)help="Waiting for the keyboard. Wake it or press Easy-Switch 3. Turn off Switch both to return just the mouse.";
                else if(ready && side==0)help="For edge return, place PC 1 directly beside the tablet in a horizontal or vertical layout.";
                else if(ready)help=modifier+(modifier.isEmpty()?"Hover":"hover")+" at the middle of the "+ReturnEdge.name(side)+
                    " edge "+(strip?"on the green strip":"in Flow Probe")+" for half a second to return "+(both?"both devices":"the mouse")+" to PC 1.";
                else help=(report&&rows[4].startsWith("Hold Ctrl")?"Hold Ctrl and cross":"Cross")+
                    " the shared edge on PC 1. Bluetooth reconnects when the mouse returns.";
            }else if(g==1){
                heading="Ready to arm";
                help=report&&!rows[1].startsWith("Tap Arm")?rows[1]:
                    "Use Auto switch for both directions, or Arm for one crossing from PC 1.";
            }else if(g==2){
                heading="Switching armed";
                String side="shared";
                if(report){
                    Matcher order=ORDER.matcher(rows[3]);
                    if(order.matches()&&order.group(1).equals("Horizontal")){
                        int diff=Integer.parseInt(order.group(3))-Integer.parseInt(order.group(2));
                        if(diff==1)side="right";else if(diff==-1)side="left";
                    }
                }
                help=(report&&rows[4].startsWith("Hold Ctrl")?"Hold Ctrl and cross":"Cross")+" the "+side+
                        " edge of "+profile[2]+" towards "+profile[4]+".";
            }else if(g>2){
                heading=auto?"Reconnecting mouse":"Waiting for movement";
                help=auto?"Keep the mouse awake on channel 3.":"Move the MX Master 4 over this app to confirm arrival.";
            }else if(rows[0].startsWith("Listening")){
                heading="Listening for PC";
                help="Switch "+(both?"both devices":"the mouse")+" to channel 1 and open Flow in Options+.";
            }
        }else if(busy()){
            heading=n("mode")==1?"Listening only":"Checking samples";
            help="Arming is unavailable during a read-only check.";
        }else if(ready){
            heading="Connect to "+profile[2];
            help=both&&!pairedReady?"Connect the keyboard on channel 3 before starting Flow to link both devices.":
                "Start Flow here. Once listening, switch "+(both?"both devices":"the mouse")+" to channel 1 and open Flow in Options+.";
        }else if(str("status").startsWith("Away"))help="Return the mouse to channel 3 with Easy-Switch, then reconnect.";
        else if(!str("status").isEmpty())help=str("status");
        if(!busy()&&rows[0].matches("^(Interrupted|Connection paused|Search expired|Unable to).*"))help=rows[0];
        badge.setText("●   "+status);badge.setTextColor(g>0?MINT:STEEL);
        stage.setText(heading);hint.setText(help);
        automatic.setChecked(auto);
        automatic.setEnabled(auto||g==1);
        automatic.setAlpha(automatic.isEnabled()?1f:.55f);
        otherApps.setVisibility(auto?VISIBLE:GONE);
        otherApps.setText(strip?"Hide strip":"Other apps");
        tint(otherApps,strip?MINT:0x10ffffff,strip?NAVY:WHITE,strip?0:0x66ffffff);
        boolean canArm=auto?pairedReady&&g==1:g==1||g==2;
        arm.setEnabled(canArm);
        tint(arm,g==2?0xffffdb94:canArm?MINT:0x18ffffff,canArm?NAVY:STEEL,canArm?0:0x50ffffff);
        removeCallbacks(tick);
        if(g==2){
            long now=SystemClock.elapsedRealtime();
            if(deadline==0)deadline=now+60000;
            Matcher time=TIMER.matcher(report?rows[1]:"");
            if(time.find()&&!time.group(1).equals(lastTimer)){
                lastTimer=time.group(1);
                deadline=Math.min(deadline,now+1000L*Integer.parseInt(lastTimer));
            }
            countdown();
        }else{
            deadline=0;lastTimer="";arm.setText(auto?(both?"Both to PC 1":"Mouse to PC 1"):"Arm switching");
        }
        connect.setText(busy()?(n("mode")==2?"Disconnect":"Stop check"):n("remembered")>0?"Reconnect Flow":"Connect Flow");
        boolean start=!busy()&&ready;
        connect.setEnabled(n("stopping")==0&&(busy()||ready));
        tint(connect,start?MINT:0x10ffffff,start?NAVY:connect.isEnabled()?WHITE:STEEL,start?0:0x66ffffff);
        if(route!=null)diagram(confirmed?rows[3]:"");
    }
    private void countdown(){
        if(arm==null||gate()!=2)return;
        long seconds=Math.max(0,(deadline-SystemClock.elapsedRealtime()+999)/1000);
        arm.setText("Disarm · "+seconds+"s");
        if(seconds>0)postDelayed(tick,350);
    }
    @Override protected void onDetachedFromWindow(){
        removeCallbacks(tick);
        if(control!=null)control.edge().cancel(this);
        super.onDetachedFromWindow();
    }

    private void diagram(String layout){
        boolean auto=control!=null && control.enabled && control.route.get()!=0;
        String key=layout+str("profile")+auto;
        if(key.equals(lastDiagram))return;
        lastDiagram=key;route.removeAllViews();
        Matcher order=ORDER.matcher(layout);
        int[] slots={1,3};
        String caption="Flow route · Channels 1 and 3";
        if(order.matches()){
            slots=new int[]{2,2,2};
            slots[Integer.parseInt(order.group(2))-1]=1;
            slots[Integer.parseInt(order.group(3))-1]=3;
            caption=order.group(1)+(order.group(1).equals("Horizontal")?" layout":" · Options+ slot order");
        }
        routeCaption.setText(caption);
        for(int i=0;i<slots.length;i++){
            int channel=slots[i];
            if(i>0){
                boolean linkedPair=slots[i-1]+channel==4&&(slots.length==2||layout.startsWith("Horizontal"));
                TextView mark=fit(route,label(linkedPair?(auto?"↔":channel==3?"→":"←"):"··",19,linkedPair?MINT:STEEL,true),0);
                mark.setGravity(Gravity.CENTER);mark.setPadding(dp(2),0,dp(2),dp(20));
            }
            LinearLayout col=cell(route,box(false),0);
            TextView display=stack(col,label(""+channel,20,channel==3?MINT:WHITE,true),0);
            display.setGravity(Gravity.CENTER);display.setMinHeight(dp(compact?46:68));
            GradientDrawable border=shape(channel==3?0xff17595b:0xff153f50,10);
            border.setStroke(dp(2),channel==3?MINT:0xff8ab8c6);
            display.setBackground(border);
            TextView name=stack(col,label(profile[channel+1],13,channel==3?MINT:WHITE,true),8);
            name.setGravity(Gravity.CENTER);
        }
    }
    private void buildDevices(){
        LinearLayout heading=stack(page,box(true),compact?8:15);
        cell(heading,label("Easy-Switch",compact?18:21,ink,true),0);
        linked=fit(heading,new MaterialSwitch(host),6);
        linked.setText("Switch both");linked.setTextColor(ink);linked.setTextSize(14);
        linked.setSwitchPadding(dp(10));linked.setMinHeight(dp(48));linked.setChecked(both);
        linked.setTag("linked");
        linked.setOnCheckedChangeListener((v,checked)->{
            both=checked;
            if(control!=null)control.setBoth(checked);
            paintState();
        });
        LinearLayout cards=stack(page,box(wide),compact?5:9);
        devices[0]=new DeviceCard(cards,false);
        devices[1]=new DeviceCard(cards,true);
        how=stack(page,label("",14,muted,false),16);
    }
    private final class DeviceCard {
        final String role;
        final TextView name,status,history;
        final MaterialButton reconnect;
        final MaterialButton[] channels=new MaterialButton[3];
        DeviceCard(LinearLayout parent,boolean keyboard){
            role=keyboard?"keys":"mouse";
            LinearLayout main=card(parent,keyboard?(compact?10:15):0);
            LinearLayout heading=stack(main,box(true),0);
            ImageView model=new ImageView(host);
            model.setImageResource(keyboard?R.drawable.ic_keys:R.drawable.ic_mouse);
            model.setColorFilter(ink);model.setBackground(shape(soft,15));pad(model,9,9);
            add(heading,model,dp(compact?44:54),dp(compact?44:54),0,0);
            LinearLayout caption=cell(heading,box(false),12);
            name=stack(caption,label("",compact?17:19,ink,true),0);
            status=stack(caption,label("",14,muted,false),5);
            status.setTag(role+"Status");
            history=stack(caption,label("",13,muted,false),3);
            history.setTag(role+"History");
            reconnect=fit(heading,button("",R.drawable.ic_bluetooth,()->send(role)),7);
            LinearLayout row=stack(main,box(true),compact?11:17);
            row.setBaselineAligned(false);
            for(int i=0;i<3;i++){
                final int n=i+1;
                MaterialButton key=cell(row,button("",CHANNELS[i],()->send((both?"both":role)+n)),i==0?0:8);
                key.setIconGravity(MaterialButton.ICON_GRAVITY_TEXT_TOP);key.setIconSize(dp(23));key.setIconPadding(dp(compact?4:7));
                key.setMinHeight(dp(compact?90:106));key.setGravity(Gravity.CENTER);
                key.setTextSize(14);key.setMaxLines(5);pad(key,5,10);
                key.setTag(role+n);
                channels[i]=key;
            }
        }
        void paint(){
            boolean keys=role.equals("keys"),ready=n(role+"Ready")==1;
            int current=n(role);
            int last=n(keys?"keysLast":"mouseLast");
            int requested=n(keys?"keysRequested":"mouseRequested");
            name.setText(profile[keys?6:5]);
            String message=str(keys?"keyboardStatus":"status");
            boolean away=message.startsWith("Away")||message.startsWith("Switch requested");
            status.setText(current>0?(ready?"Live":"Checking")+" · Channel "+current:
                away||message.isEmpty()?"Away · Channel unknown":message);
            status.setTextColor(current>0?accent:muted);
            String detail=last>0?"Last seen on "+last:"";
            if(requested>0)detail="Requested "+requested+(detail.isEmpty()?"":" · "+detail);
            history.setText(detail);
            history.setVisibility(current==0&&!detail.isEmpty()?VISIBLE:GONE);
            String verb=current>0?"Refresh":"Connect";
            reconnect.setText(compact||getResources().getConfiguration().screenWidthDp<1080&&wide?"":verb);
            reconnect.setIconResource(current>0?R.drawable.ic_refresh:R.drawable.ic_bluetooth);
            reconnect.setIconPadding(reconnect.length()==0?0:dp(5));
            reconnect.setContentDescription(verb+(keys?" keyboard":" mouse"));
            enable(reconnect,n("authBusy")==0 && (current==0 || ready));
            for(int i=0;i<3;i++){
                MaterialButton key=channels[i];
                boolean here=current==i+1;
                boolean available=both?(n("keysReady")==1&&n("mouseReady")==1&&i<n("keysSlots")&&i<n("mouseSlots")&&
                        !(n("mouse")==i+1&&n("keys")==i+1)):ready&&i<n(role+"Slots")&&!here;
                String destination=profile[2+i];
                key.setText((here?"✓  ":"")+(i+1)+"\n"+destination);
                key.setContentDescription((both?"Both devices":name.getText())+", channel "+(i+1)+", "+destination+(here?", current":""));
                key.setSelected(here);
                tint(key,here?active:soft,here?accent:ink,here?accent:line);
                key.setEnabled(available&&n("authBusy")==0&&gate()<=2);
                key.setAlpha(here||key.isEnabled()?1f:.55f);
            }
        }
    }
    private void paintDevices(){
        for(DeviceCard card:devices)card.paint();
        String report=str("snapshot");
        boolean active=n("mode")==2 && n("discoveryRunning")!=0;
        String text;
        if(both && active && report.contains("Keyboard mapping conflict"))
            text="The keyboard channels conflict in Options+. Check Keyboard Link on PC 1.";
        else if(both && active && report.contains("Keyboard link off"))
            text="Enable Keyboard Link in Options+ on PC 1 so the keyboard can follow the mouse to the tablet.";
        else if(both && active && report.contains("Keyboard 3 mapped"))
            text="PC 1 lists keyboard channel 3 for this tablet. Switch both applies to the buttons and the return edge.";
        else if(both && active && report.contains("Keyboard 3 requested"))
            text="Asked PC 1 to use keyboard channel 3. Waiting for Windows to confirm the mapping.";
        else if(both && active && report.contains("Keyboard unmapped"))
            text="PC 1 has no keyboard channel for this tablet. Reconnect Flow with both devices on channel 3.";
        else if(both)
            text="Connect both devices on channel 3. Switch both applies to the buttons and the return edge.";
        else if(active)
            text="The return edge moves the mouse only. Windows controls Keyboard Link on the way here.";
        else text="Use Refresh to read the current channel. Press the device’s Easy-Switch 3 button to return to the tablet.";
        how.setText(text);
    }

    private void buildSession(){
        LinearLayout head=stack(page,box(true),14);
        cell(head,label("Connection",20,ink,true),0);
        fit(head,button("View logs",R.drawable.ic_logs,()->navigation.setSelectedItemId(102)),4);
        LinearLayout body=stack(page,box(wide),8);
        LinearLayout layout=card(body,0),health=card(body,14);
        stack(layout,label("PC layout",18,ink,true),0);
        details=stack(layout,label("",15,muted,false),11);details.setLineSpacing(dp(5),1);
        stack(health,label("Session",18,ink,true),0);
        session=stack(health,label("",15,muted,false),11);session.setLineSpacing(dp(5),1);
        stack(page,label("Flow stays active in the background until you disconnect. Allow notifications to see the Disconnect action.",14,muted,false),15);
        LinearLayout tests=card(page,16);
        stack(tests,label("Read-only checks",18,ink,true),0);
        step=stack(tests,label("",14,muted,false),7);
        LinearLayout row=stack(tests,box(true),12);
        listen=cell(row,button("Listen to PC",0,()->send("listen")),0);
        saved=cell(row,button("Check samples",0,()->send("saved")),8);
        checkResult=stack(tests,label("",14,muted,false),8);checkResult.setTextIsSelectable(true);
    }
    private String metric(String key){
        Matcher m=Pattern.compile(Pattern.quote(key)+"(\\d+)").matcher(str("snapshot"));
        return m.find()?m.group(1):"–";
    }
    private void paintSession(){
        String snap=str("snapshot");
        String[] rows=snap.split("\n",-1);
        boolean listed=n("mode")==2&&n("discoveryRunning")!=0&&rows.length>4&&rows[0].equals("PC layout includes this tablet");
        details.setText(listed?"Confirmed\n"+rows[3].replace(" / ","\n")+"\n"+rows[4].split(" / Enabled=")[0]:
            "Waiting for a confirmed layout\n"+(n("remembered")>0?"PC remembered":"No PC saved"));
        String received=metric("Heartbeat in=");
        session.setText("Current connection   "+metric("Current=")+" s\nLongest verified   "+
                (snap.contains("30 min confirmed")?"30 min or more":metric("Confirmed ")+" s")+
                "\nHeartbeats in / out   "+received+" / "+metric("Heartbeat in="+received+"  out=")+
                "\nEdge / reply / motion   "+metric("Edge=")+" / "+metric("Reply=")+" / "+metric("Motion="));
        boolean available=!busy()&&n("verified")==1&&n("mouseReady")==1&&n("mouse")==3;
        enable(listen,available);enable(saved,available);
        step.setText(available?"Listen without sending replies or verify the saved samples.":"Disconnect Flow and connect the mouse on channel 3 to run a check.");
        checkResult.setText(n("mode")==1?snap:str("saved"));
        checkResult.setVisibility(checkResult.length()==0?GONE:VISIBLE);
    }
    private void leave(String action){
        send(action);
    }
    private void buildJournal(){
        LinearLayout primary=stack(page,box(true),16);
        MaterialButton all=cell(primary,button("Copy all",R.drawable.ic_copy,()->send("copy")),0);
        tint(all,accent,contrast,0);all.setTag("copy");
        cell(primary,button("Copy summary",0,()->send("summary")),9);
        LinearLayout secondary=wide?primary:stack(page,box(true),9);
        cell(secondary,button("Share",compact?0:R.drawable.ic_share,()->leave("share")),wide?9:0);
        cell(secondary,button("Save .txt",compact?0:R.drawable.ic_save,()->leave("export")),8);
        MaterialButton clear=cell(secondary,button("Clear",compact?0:R.drawable.ic_trash,()->confirm("Clear event history?",
                "The current session and latest status stay available.","Clear","clear")),8);
        tint(clear,surface,danger,line);
        HorizontalScrollView band=new HorizontalScrollView(host);band.setHorizontalScrollBarEnabled(false);
        LinearLayout options=box(true);band.addView(options);stack(page,band,15);
        for(int i=0;i<FILTERS.length;i++){
            String name=FILTERS[i];
            filters[i]=fit(options,button(name,0,()->{
                filter=name;send("filter"+name);lastLines="";paintJournal();scroll.scrollTo(0,0);
            }),i==0?0:6);
        }
        LinearLayout section=stack(page,box(true),10);
        logCount=cell(section,label("",14,muted,false),0);
        pause=fit(section,button("Pause scroll",R.drawable.ic_pause,()->{
            paused=!paused;paintJournal();if(!paused)jumpToLatest();
        }),4);
        LinearLayout card=card(page,10);
        eventScroll=new ScrollView(host);
        int height=Math.max(175,getResources().getConfiguration().screenHeightDp-(wide?390:rail?445:510));
        add(card,eventScroll,MATCH_PARENT,dp(height),0,0);
        events=label("",13,ink,false);
        eventScroll.addView(events,new ScrollView.LayoutParams(MATCH_PARENT,WRAP_CONTENT));
        eventScroll.setOnTouchListener((v,event)->{
            if(event.getActionMasked()==MotionEvent.ACTION_DOWN){
                v.getParent().requestDisallowInterceptTouchEvent(true);
                if(!paused){paused=true;paintJournal();}
            }
            return false;
        });
        events.setTypeface(Typeface.MONOSPACE);events.setTextIsSelectable(true);events.setLineSpacing(dp(4),1);
        stack(page,button("Latest status",R.drawable.ic_logs,()->{
            TextView raw=label((str("saved")+"\n"+str("snapshot")).trim(),13,ink,false);
            if(raw.length()==0)raw.setText("No session data yet.");
            raw.setTextIsSelectable(true);raw.setTypeface(Typeface.MONOSPACE);pad(raw,21,16);
            raw.setBackgroundColor(surface);ScrollView inside=new ScrollView(host);inside.addView(raw);
            new MaterialAlertDialogBuilder(host).setTitle("Latest status").setView(inside).setPositiveButton("Close",null).show();
        }),14);
        stack(page,label("Local time · Copy all includes the full history and latest status, regardless of filter.",14,muted,false),12);
    }
    private void jumpToLatest(){
        if(events==null)return;
        events.post(()->{
            if(!tab.equals("logs")||paused)return;
            eventScroll.scrollTo(0,events.getHeight());
        });
    }
    private void paintJournal(){
        pause.setText(paused?"Resume scroll":"Pause scroll");
        pause.setIconResource(paused?R.drawable.ic_refresh:R.drawable.ic_pause);
        for(int i=0;i<FILTERS.length;i++){
            boolean on=FILTERS[i].equals(filter);
            filters[i].setSelected(on);tint(filters[i],on?active:surface,on?accent:ink,on?accent:line);
        }
        String lines=str("lines");
        if(lines.equals(lastLines)&&!lines.isEmpty())return;
        boolean follow=!paused&&events.getSelectionStart()==events.getSelectionEnd();
        lastLines=lines;
        SpannableStringBuilder out=new SpannableStringBuilder();
        int count=0;
        for(String row:lines.split("\n")){
            if(row.isEmpty())continue;
            boolean error=row.contains("[ERROR]");
            if(!filter.equals("All")&&!(filter.equals("Errors")?error:row.contains("["+filter+"]")))continue;
            if(count++>0)out.append("\n\n");
            int p=out.length(),end=row.indexOf("] ",row.indexOf("] ")+2);
            out.append(row);
            if(end>0)out.setSpan(new android.text.style.ForegroundColorSpan(error?danger:accent),
                      p,p+end+1,Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        }
        logCount.setText(count+(count==1?" event":" events"));
        events.setText(count==0?(lines.isEmpty()?"New events will appear here.":"No matching events."):out);
        if(follow)jumpToLatest();
    }
    private void input(LinearLayout parent,int index,String caption,int limit){
        TextInputLayout field=new TextInputLayout(host);
        field.setBoxBackgroundMode(TextInputLayout.BOX_BACKGROUND_OUTLINE);
        field.setBoxCornerRadii(dp(13),dp(13),dp(13),dp(13));
        field.setHint(caption);field.setDefaultHintTextColor(ColorStateList.valueOf(muted));
        field.setBoxStrokeColor(accent);
        TextInputEditText entry=new TextInputEditText(field.getContext());
        entry.setTextColor(ink);entry.setTextSize(16);entry.setSingleLine(true);
        entry.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        entry.setImportantForAutofill(IMPORTANT_FOR_AUTOFILL_NO);
        entry.setFilters(new InputFilter[]{new InputFilter.LengthFilter(limit)});
        entry.setText(profile[index]);entry.setTag("setting"+index);
        field.addView(entry,new LinearLayout.LayoutParams(MATCH_PARENT,WRAP_CONTENT));
        stack(parent,field,13);edits[index]=entry;
    }
    private void buildSettings(){
        LinearLayout row=stack(page,box(wide),16);
        row.setGravity(Gravity.TOP);
        LinearLayout left=card(row,0),right=card(row,14);
        stack(left,label("Flow profile",19,ink,true),0);
        input(left,0,"Tablet name",24);input(left,1,"PC address · Channel 1",15);
        profileHint=stack(left,label("",14,muted,false),12);
        forget=stack(left,button("Forget saved PC",0,()->confirm("Forget this PC?","This removes the local PC identity. Android Bluetooth pairings and Windows settings stay unchanged.","Forget","forget")),11);
        tint(forget,surface,danger,line);
        stack(left,label("Appearance",18,ink,true),21);
        LinearLayout choices=stack(left,box(true),12);
        draftTheme=profile[7];
        String[] labels={"System","Light","Dark"};
        for(int i=0;i<labels.length;i++){
            String choice=labels[i].toLowerCase(Locale.ROOT);
            themes[i]=cell(choices,button(labels[i],0,()->{draftTheme=choice;paintSettings();}),i==0?0:6);
        }
        stack(right,label("Channel names",19,ink,true),0);
        for(int i=1;i<=3;i++)input(right,i+1,"Channel "+i,20);
        stack(right,label("Paired devices",18,ink,true),20);
        stack(right,label("Use the exact names from Android Bluetooth settings.",14,muted,false),6);
        input(right,5,"Mouse",48);input(right,6,"Keyboard",48);
        saveHint=stack(page,label("",14,muted,false),12);
        save=stack(page,button("Save settings",R.drawable.ic_check,()->{
            StringBuilder config=new StringBuilder();
            for(TextInputEditText field:edits)config.append(field.getText().toString().trim()).append('|');
            saveHint.setText(send("save",config.append(draftTheme).toString()));
        }),10);
        tint(save,accent,contrast,0);
        stack(page,label("Flow Probe 0.19 · Independent Android test build",13,muted,false),14);
    }
    private void paintSettings(){
        boolean pinned=n("remembered")!=0;
        for(int i=0;i<edits.length;i++){
            boolean enabled=!busy()&&!(pinned&&i<2);
            edits[i].setEnabled(enabled);edits[i].setAlpha(enabled?1f:.74f);
        }
        for(MaterialButton theme:themes){
            boolean selected=theme.getText().toString().equalsIgnoreCase(draftTheme);
            tint(theme,selected?active:soft,selected?accent:ink,selected?accent:line);
            theme.setSelected(selected);enable(theme,!busy());
        }
        profileHint.setText(pinned?"PC remembered. Forget it here to edit the address or tablet name.":"Use the private IPv4 address of the PC on channel 1.");
        forget.setVisibility(pinned?VISIBLE:GONE);enable(forget,!busy());
        if(busy())saveHint.setText("Disconnect Flow before editing settings.");
        else if(saveHint.getText().toString().startsWith("Disconnect Flow"))saveHint.setText("");
        enable(save,!busy());
    }
}
