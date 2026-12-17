package org.flowprobe;

import java.net.InetAddress;
import java.util.Arrays;

public final class DashboardTest {
    public static void main(String[] args) throws Exception {
        Dashboard d=new Dashboard();
        String ip="192.168.42.23";
        d.load("Tablet",ip,"");
        String spec="Tablet|"+ip+"|Personal PC|Work PC|Tablet|MX Master 4|MX Keys B|system";
        assert spec.equals(d.profile());
        assert d.validate(spec,true).isEmpty();
        assert !d.validate(spec.replace("Tablet","Tablet2"),true).isEmpty();
        assert !d.validate(spec.replace(ip,"10.2.3.4"),true).isEmpty();
        assert d.validate(spec.replace(ip,"10.2.3.4"),false).isEmpty();
        assert !d.validate(spec.replace("Work PC","Invalid|field"),false).isEmpty();
        assert !d.validate(spec.replace("Work PC","<img>"),false).isEmpty();
        assert !d.validate(spec.replace("MX Keys B","mx master 4"),false).isEmpty();
        for(String invalid:new String[]{"","0.0.0.0","127.0.0.1","8.8.8.8","10.0.0.0","10.255.255.255","172.15.1.1",
            "172.32.1.1","192.168.1.999","192.168.1.01","example.org","10.0.2.1:80","192.168.255.255","10.0.0.1/24"}) {
            assert !d.local(invalid):invalid;
        }
        assert d.local("172.31.1.2") && d.local("172.16.0.3") && d.local("10.0.0.8");
        d.apply(spec.replace("Personal PC","Private label"));
        Host h=new Host();
        h.selector=new byte[32];
        h.start=System.nanoTime();
        byte[] pin=h.fingerprint(new byte[]{1,2});
        h.targetPC=ip;
        assert !h.allowed(InetAddress.getByName(Host.PC));
        assert h.allowed(InetAddress.getByName(ip));
        assert !Arrays.equals(pin,h.fingerprint(new byte[]{1,2}));
        assert h.diagnosticType("secret-wire-name".getBytes("US-ASCII")).equals("Unknown");
        assert h.diagnosticType("GlobalDataPacket".getBytes("US-ASCII")).equals("GlobalDataPacket");
        h.layout="Horizontal / PC position 2 / tablet position 3";
        h.edgeHint="Move to edge / Keyboard link off / Enabled=1,1,1";
        h.handoffInfo="Armed. Cross the shared edge from PC 1";
        h.handoff.set(2);
        h.armSince=h.elapsed();
        h.heartbeatRx=1; h.heartbeatTx=1;
        h.session=1; h.confirmed=1;
        String status=h.counts("PC layout includes this tablet");
        d.report(status,2);
        String once=d.lines;
        d.report(status.replace("60 s","55 s").replace("Current=0","Current=5"),2);
        assert once.equals(d.lines):d.lines;
        assert d.summary().contains("Heartbeat in/out=1/1"):d.summary();
        h.heartbeatRx++;h.heartbeatTx++;
        d.report(h.counts("PC layout includes this tablet"),2);
        assert d.lines.contains("received/sent 2/2");
        assert d.lines.contains("[Switching]") && d.lines.contains("[Flow]");
        d.append("Mouse: Bluetooth request failed.");
        d.append("Switch keyboard to channel 2");
        String syntheticMac=String.join(":","12","34","56","78","90","ab");
        d.append("Mouse: "+syntheticMac+" "+ip+" token=private_test");
        String output=d.exportText();
        assert output.contains("[ERROR] [Bluetooth]") && output.contains("Switch keyboard to channel 2");
        assert !output.contains("12:34:56:78:90") && !output.contains(ip) && !output.contains("private_test");
        assert !output.contains("Private label");
        assert output.indexOf("ClientDevice=")==output.lastIndexOf("ClientDevice=");
        for(int i=0;i<650;i++)d.append("Mouse: status event "+i);
        assert d.lines.length()<=24576 && d.lines.contains("event 649") && d.lines.charAt(2)==':';
        d.clear();
        assert d.lines.isEmpty() && d.exportText().contains("Latest status");
        System.out.println("PASS: profile validation, peer pin, log filtering, deduplication, summary, bounded history and redaction.");
    }
}
