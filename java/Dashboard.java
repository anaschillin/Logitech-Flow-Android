package org.flowprobe;

import java.text.SimpleDateFormat;
import java.util.Date;

/** Main-thread state retained across Activity recreation. Configuration is
 * separate from the journal. No packet, address or profile is a log source. */
public final class Dashboard {
    String host, pc, first="Personal PC", second="Work PC", third="Tablet";
    String mouse="MX Master 4", keyboard="MX Keys B", theme="system";
    String tab="home", filter="All", pending="";
    String lines="", snapshot="", saved="", last="", lastStage="", lastEdge="", lastLayout="";
    String lastCounters="", lastSwitch="", lastBeat="", lastIssue="", lastIgnored="";
    final SimpleDateFormat clock=new SimpleDateFormat("HH:mm:ss", java.util.Locale.forLanguageTag("en-GB"));

    // A single canonical unicast LAN address. Never accept DNS names or subnets.
    boolean local(String ip) {
        String octet="(0|[1-9][0-9]?|1[0-9][0-9]|2[0-4][0-9]|25[0-5])";
        if (!ip.matches(octet+"(\\."+octet+"){3}")) return false;
        if (ip.equals("10.0.0.0") || ip.equals("10.255.255.255") ||
            ip.equals("172.16.0.0") || ip.equals("172.31.255.255") ||
            ip.equals("192.168.0.0") || ip.equals("192.168.255.255")) return false;
        return ip.startsWith("10.") || ip.startsWith("192.168.") ||
            ip.matches("172\\.(1[6-9]|2[0-9]|3[01])\\..*");
    }

    String field(String s, int index) {
        int at=0;
        for(int i=0;i<index;i++) {
            at=s.indexOf('|',at)+1;
            if(at==0) return "";
        }
        int end=s.indexOf('|',at);
        return s.substring(at,end<0?s.length():end).trim();
    }
    boolean label(String name,int length) {
        return name.length()>0 && name.length()<=length && name.matches("[\\p{L}\\p{N} ._+()'-]+");
    }
    String validate(String spec, boolean pinned) {
        if(spec==null || spec.length()>240 || spec.length()-spec.replace("|","").length()!=7)
            return "Check all profile fields.";
        if(!field(spec,0).matches("[A-Za-z0-9][A-Za-z0-9-]{0,23}"))
            return "Use 1–24 letters, digits or hyphens for the tablet name.";
        if(!local(field(spec,1))) return "Enter one private IPv4 address for the PC.";
        if(pinned && (!field(spec,0).equals(host) || !field(spec,1).equals(pc)))
            return "Forget the saved PC first to change its address or the tablet name.";
        for(int i=2;i<=4;i++) if(!label(field(spec,i),20)) return "Use 1–20 characters for each channel.";
        if(!label(field(spec,5),48) || !label(field(spec,6),48) ||
                field(spec,5).equalsIgnoreCase(field(spec,6))) return "Use two different paired device names.";
        if(!field(spec,7).matches("light|dark|system")) return "Choose an appearance.";
        return "";
    }
    void apply(String spec) {
        host=field(spec,0);
        pc=field(spec,1);
        first=field(spec,2);
        second=field(spec,3);
        third=field(spec,4);
        mouse=field(spec,5);
        keyboard=field(spec,6);
        theme=field(spec,7);
    }
    String profile() {
        return host+"|"+pc+"|"+first+"|"+second+"|"+third+"|"+mouse+"|"+keyboard+"|"+theme;
    }
    void load(String name, String address, String config) {
        host=name;
        pc=address;
        if(config!=null && !config.isEmpty() && validate(config,false).isEmpty()) apply(config);
    }
    String clean(String text) {
        if(text==null) return "";
        return text.replaceAll("(?i)(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}|(?:[0-9]{1,3}\\.){3}[0-9]{1,3}|[a-z0-9+/=_-]{30,}|\\b[0-9a-f]{8,}\\b", "[redacted]")
            .replaceAll("(?i)\\b(?:pin|key|token|secret|hostname|address|peerHash|selector)\\s*[:=]\\s*[^\\n]*","[redacted]")
            .replaceAll("[\\r\\t]"," ").trim();
    }
    String line(String text,int index) {
        int start=0;
        for(int i=0;i<index;i++) {
            start=text.indexOf('\n',start)+1;
            if(start==0) return "";
        }
        int end=text.indexOf('\n',start);
        return text.substring(start,end<0?text.length():end).trim();
    }
    String metric(String text,String key) {
        int i=text.indexOf(key);
        if(i<0) return "-";
        int start=i+key.length(), end=start;
        while(end<text.length() && Character.isDigit(text.charAt(end))) end++;
        return end==start?"-":text.substring(start,end);
    }
    void event(String category,String content) {
        String message=clean(content).replace('\n',' ').trim();
        if(message.isEmpty() || message.equals(last)) return;
        last=message;
        String level=message.matches("(?i).*(fail|error|timed out|could not|unavailable|interrupted|unsupported|invalid |conflict\\.|blocked |mismatch|rejected |status: [1-9]).*")?"ERROR":"INFO";
        if(message.endsWith("Connection status: 19"))level="INFO";
        lines=lines+clock.format(new Date())+" ["+level+"] ["+category+"] "+message+"\n";
        if(lines.length()>24576) lines=lines.substring(lines.indexOf('\n',lines.length()-23552)+1);
    }
    void append(String text) {
        if(text.startsWith("Switch ")) event("Switching",text);
        else event("Bluetooth",text);
    }
    void report(String text,int mode) {
        String safe=clean(text);
        if(mode==0) {
            saved=safe;
            event("Flow",safe);
            return;
        }
        snapshot=safe;
        String stage=line(safe,0).replaceAll("\\s+[0-9]+ s left$","");
        if(!stage.equals(lastStage)) {
            event("Flow",stage);
            lastStage=stage;
        }
        if(!safe.contains("\nEdge=")) return;
        String arm=line(safe,1).replaceAll("\\s+[0-9]+ s$","");
        String edge=line(safe,2);
        String layout=(line(safe,3)+" "+line(safe,4)).trim();
        String beat=metric(safe,"Heartbeat in=")+"/"+metric(safe,"Heartbeat in="+metric(safe,"Heartbeat in=")+"  out=");
        String counts="TCP="+metric(safe,"TCP=")+"  Sessions="+metric(safe,"Session=")+"  Layouts="+metric(safe,"Listed=")+"  Drops="+metric(safe,"Drops=")+"  Recovered="+metric(safe,"Recovered=");
        String ignored="Global="+metric(safe,"Global ignored=")+"  Other device="+metric(safe,"Other device=")+"  Ignored="+metric(safe,"Ignored=")+"  Class="+lineAfter(safe,"Ignored type=");
        String issue=lineAfter(safe,"Last issue = ");
        if(!layout.equals(lastLayout)) event("Flow",layout);
        if(!arm.equals(lastSwitch)) event("Switching",arm);
        if(!edge.equals(lastEdge)) event("Switching",edge);
        if(!counts.equals(lastCounters)) event("Flow",counts);
        if(!beat.equals(lastBeat) && !beat.equals("0/0")) event("Flow","Heartbeats received/sent "+beat);
        if(!ignored.equals(lastIgnored) && !metric(safe,"Ignored=").equals("0")) event("Flow",ignored);
        if(!issue.isEmpty() && !issue.equals(lastIssue)) event("Flow","Connection error · "+issue);
        lastSwitch=arm;
        lastEdge=edge;
        lastLayout=layout;
        lastCounters=counts;
        lastBeat=beat;
        lastIssue=issue;
        lastIgnored=ignored;
    }
    String lineAfter(String text,String key) {
        int pos=text.indexOf(key);
        if(pos<0) return "";
        return line(text.substring(pos+key.length()),0);
    }
    void clear() {
        lines=""; last=""; saved="";
    }
    String summary() {
        String out="Flow Probe 0.19\n";
        if(snapshot.isEmpty()) return out+(saved.isEmpty()?"No Flow session yet.":saved);
        if(!snapshot.contains("\nEdge=")) return out+snapshot;
        return out+line(snapshot,0)+"\n"+line(snapshot,1)+"\n"+line(snapshot,2)+"\n"+lastLayout+
            "\n"+lastCounters+"  Heartbeat in/out="+lastBeat+"\n"+lastIgnored+
            "\nCurrent="+metric(snapshot,"Current=")+" s  Longest="+metric(snapshot,"Longest=")+" s"+
            (lastIssue.isEmpty()?"":"\nLast issue = "+lastIssue);
    }
    String exportText() {
        return "Flow Probe 0.19 · Diagnostics\n"+lines+
            (saved.isEmpty()?"":"\nSaved check\n"+saved+"\n")+
            (snapshot.isEmpty()?"":"\nLatest status\n"+snapshot+"\n");
    }
}
