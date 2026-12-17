package org.flowprobe;

import android.graphics.PixelFormat;
import android.graphics.drawable.GradientDrawable;
import android.view.*;
import static android.view.WindowManager.LayoutParams.*;

/** Short hover target on the edge shared with PC 1. Coordinates never leave this view. */
final class ReturnEdge {
    static final int DWELL_MS=420;
    private final FlowControl owner;
    private View strip,pending;
    private int stripSide,pendingSide;
    private WindowManager windows;
    private final Runnable fire=this::finish;

    ReturnEdge(FlowControl owner){this.owner=owner;}

    static String name(int side){
        switch(side&7){
            case 1:return "left";
            case 2:return "right";
            case 3:return "top";
            case 4:return "bottom";
            default:return "";
        }
    }
    static boolean accepts(int side,boolean mouse,String device,int buttons,boolean ctrl){
        return mouse && buttons==0 && ((side&8)==0 || ctrl)
                && ("MX Master 4".equalsIgnoreCase(device) || "MX Master 4 Mouse".equalsIgnoreCase(device));
    }
    static boolean inside(int side,float x,float y,int w,int h,float slop){
        if(!(x>=0 && y>=0 && x<w && y<h))return false;
        switch(side&7){
            case 1:return x<slop && y>=h*.2f && y<h*.8f;
            case 2:return x>=w-slop && y>=h*.2f && y<h*.8f;
            case 3:return y<slop && x>=w*.2f && x<w*.8f;
            case 4:return y>=h-slop && x>=w*.2f && x<w*.8f;
            default:return false;
        }
    }

    void hover(View source,MotionEvent event){
        if(strip!=null && source!=strip)return;
        int action=event.getActionMasked();
        int side=owner.route.get();
        if((action!=MotionEvent.ACTION_HOVER_ENTER && action!=MotionEvent.ACTION_HOVER_MOVE)
                || !owner.enabled || side==0){cancel(source);return;}
        if(source!=strip && (!source.hasWindowFocus() || !inside(side,event.getX(),event.getY(),
                source.getWidth(),source.getHeight(),8*source.getResources().getDisplayMetrics().density))){
            cancel(source);
            return;
        }
        InputDevice device=event.getDevice();
        if(!accepts(side,event.isFromSource(InputDevice.SOURCE_MOUSE),device==null?null:device.getName(),
                event.getButtonState(),(event.getMetaState()&KeyEvent.META_CTRL_ON)!=0) || !owner.canReturn(side)){
            cancel(source);
            return;
        }
        schedule(source,side);
    }
    void schedule(View source,int side){
        if(source==pending && side==pendingSide)return;
        cancel(pending);
        pendingSide=side;
        pending=source;
        source.postDelayed(fire,DWELL_MS);
    }
    private void finish(){
        View source=pending;
        pending=null;
        if(source==null || !source.isAttachedToWindow() || !source.isShown())return;
        if(source==strip?!owner.across:!source.hasWindowFocus())return;
        owner.requestReturn(pendingSide);
    }
    void cancel(View source){
        if(source!=null && source==pending){
            source.removeCallbacks(fire);
            pending=null;
        }
    }
    void hide(){
        cancel(pending);
        hideOverlay();
    }
    void hideOverlay(){
        if(strip==null)return;
        cancel(strip);
        try{windows.removeViewImmediate(strip);}catch(IllegalArgumentException ignored){}
        strip=null;
        windows=null;
    }
    void show(int side){
        if(strip!=null && side==stripSide)return;
        hide();
        try{
            android.content.Context window=owner.app.createDisplayContext(
                    owner.app.getSystemService(android.hardware.display.DisplayManager.class)
                            .getDisplay(Display.DEFAULT_DISPLAY))
                    .createWindowContext(TYPE_APPLICATION_OVERLAY,null);
            windows=window.getSystemService(WindowManager.class);
            int width=windows.getCurrentWindowMetrics().getBounds().width();
            int height=windows.getCurrentWindowMetrics().getBounds().height();
            boolean vertical=(side&7)<=2;
            float scale=window.getResources().getDisplayMetrics().density;
            int thickness=Math.max(3,Math.round(6*scale));
            int length=Math.min(Math.round(240*scale),(vertical?height:width)/2);
            WindowManager.LayoutParams params=new WindowManager.LayoutParams(
                    vertical?thickness:length,vertical?length:thickness,TYPE_APPLICATION_OVERLAY,
                    FLAG_NOT_FOCUSABLE|FLAG_NOT_TOUCH_MODAL,PixelFormat.TRANSLUCENT);
            params.gravity=((side&7)==1?Gravity.LEFT:(side&7)==2?Gravity.RIGHT:
                    (side&7)==3?Gravity.TOP:Gravity.BOTTOM)|Gravity.CENTER;
            params.setTitle("Flow Probe · Return to PC 1");
            View target=new View(window);
            GradientDrawable bar=new GradientDrawable();
            bar.setCornerRadius(thickness);
            bar.setColor(0xe827b999);
            target.setBackground(bar);
            target.setOnHoverListener((v,e)->{hover(v,e);return true;});
            target.setOnTouchListener((v,e)->{cancel(v);return false;});
            windows.addView(target,params);
            strip=target;
            stripSide=side;
        }catch(RuntimeException denied){
            owner.across=false;
            owner.port.note("Edge strip unavailable. Use the edge inside Flow Probe.");
        }
    }
}
