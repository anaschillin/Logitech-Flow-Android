package org.flowprobe;

import java.net.*;
import java.io.*;
import java.nio.ByteBuffer;
import java.security.*;
import java.security.spec.X509EncodedKeySpec;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;
import javax.crypto.*;
import javax.crypto.spec.*;

/** Desktop tests with synthetic key material only. Never included in the APK. */
public class HostTest {
    static final byte[] UNIT=ascii("LABMOUSE");
    static final byte[] CLIENT=ascii("LAB-PC");
    static final int MAIN=59870,DIRECT=59871;
    static final InetAddress GOOD=address("192.0.2.1");
    static final InetAddress WRONG=address("192.0.2.17");
    static final SecureRandom RNG=new SecureRandom();
    static final byte[] KEY=bytes(32),ID=bytes(32),SID=bytes(32);
    static final String DH="DHEKeyExchange::DHEParams",PUB="X25519AsymmetricKey";
    static final String SUITE="ECDHE_ECDSA_AES-256-GCM_SHA2-512";
    static InetAddress address(String name) {
        try { return InetAddress.getByName(name); } catch(Exception e){throw new AssertionError(e);}
    }
    static byte[] ascii(String name) {return name.getBytes(java.nio.charset.StandardCharsets.US_ASCII);}
    static byte[] bytes(int n) {
        byte[] value=new byte[n]; RNG.nextBytes(value);return value;
    }
    static byte[] cat(byte[]... bufs) {
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        for(byte[] b:bufs)out.write(b,0,b.length);
        return out.toByteArray();
    }
    static byte[] size(int n){
        return n<128?new byte[]{(byte)(2*n+1)}:new byte[]{(byte)(4*n+2),(byte)(n/64)};
    }
    static byte[] str(byte[] b){return cat(size(b.length),b);}
    static byte[] str(String s){return str(ascii(s));}
    static byte[] fars(String name,int ver,byte[] body){
        return cat(ascii("FARS"),str(name),new byte[]{0,(byte)ver},str(body));
    }
    static byte[] take(ByteBuffer b,int n) {
        byte[] a=new byte[n];b.get(a);return a;
    }
    static byte[] blob(ByteBuffer b){
        int n=b.get()&255;
        if((n&1)==0){ assert (n&3)==2;n=(n|((b.get()&255)*256))>>>2; }
        else n=n>>>1;
        return take(b,n);
    }
    static ByteBuffer obj(ByteBuffer b,String name,int v){
        assert b.getInt()==0x46415253 && Arrays.equals(blob(b),ascii(name)) && b.getShort()==v;
        return ByteBuffer.wrap(blob(b));
    }
    static byte[] frame(byte[] content,byte[] key,byte[] id)throws Exception{
        byte[] iv=bytes(12),plain=cat(new byte[]{7,0},bytes(7),content);
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
        c.init(1,new SecretKeySpec(key,"AES"),new GCMParameterSpec(128,iv));
        return cat(id,ByteBuffer.allocate(12).putInt(36+plain.length).putShort((short)12)
            .putInt(plain.length).putShort((short)16).array(),iv,c.doFinal(plain));
    }
    static byte[] packet(byte[] content)throws Exception {return frame(content,KEY,ID);}
    static ByteBuffer decrypt(byte[] wire)throws Exception{
        ByteBuffer b=ByteBuffer.wrap(wire);
        assert Arrays.equals(take(b,32),ID) && b.getInt()==wire.length-36;
        assert b.getShort()==12 && b.getInt()==wire.length-72 && b.getShort()==16;
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
        c.init(2,new SecretKeySpec(KEY,"AES"),new GCMParameterSpec(128,take(b,12)));
        byte[] raw=c.doFinal(take(b,b.remaining()));
        assert raw[1]==0;
        return ByteBuffer.wrap(raw,2+(raw[0]&255),raw.length-2-(raw[0]&255));
    }
    static byte[] search(int ch,byte[] id,int flag)throws Exception{
        return packet(fars(Host.INIT,1,cat(id,ByteBuffer.allocate(4).putInt(ch).array(),new byte[]{(byte)flag})));
    }
    static byte[] beacon()throws Exception{
        return packet(fars(Host.BEACON,2,cat(UNIT,new byte[4],str(CLIENT),new byte[]{0,(byte)0xe9,(byte)0xde})));
    }
    static class Mock extends Host {
        List<Integer> ports=new ArrayList<>();
        List<byte[]> outputs=new ArrayList<>();
        int binds;
        Mock(){
            owner=new AuthWorker();selector=ID.clone();key=KEY.clone();identity=UNIT.clone();
            hostName="Tab-S8-lab";stop=new AtomicBoolean();peer=GOOD;
            start=System.nanoTime(); lastInit=-1;lastPing=-1;
        }
        void startListener(){binds++;}
        void sendToPC(byte[] frame,int port){ports.add(port);outputs.add(frame);}
    }
    static void discovery()throws Exception {
        Mock h=new Mock();
        byte[] init=search(0,UNIT,1);
        h.receiveFrame(WRONG,init,MAIN);
        h.receiveFrame(GOOD,init,55);
        assert h.udp==0 && h.binds==0;
        h.receiveFrame(GOOD,search(1,UNIT,0),MAIN);
        h.receiveFrame(GOOD,search(0,ascii("BADMOUSE"),0),MAIN);
        h.receiveFrame(GOOD,search(0,UNIT,3),MAIN);
        h.receiveFrame(GOOD,beacon(),MAIN);
        assert h.wrongDevice==1 && h.wrongChannel==1 && h.outputs.isEmpty() && h.binds==0;
        for (int i:new int[]{0,32,37,41,43,45,56,init.length-1}) {
            byte[] b=init.clone(); b[i]^=1;
            h.receiveFrame(GOOD,b,MAIN);
        }
        for(int i=0;i<init.length;i++)h.receiveFrame(GOOD,Arrays.copyOf(init,i),MAIN);
        assert h.rejected==8+init.length && h.invalidLayout==1 && h.binds==0 && h.ports.isEmpty();
        h.receiveFrame(GOOD,init,MAIN);
        assert h.ports.equals(Arrays.asList(MAIN,DIRECT,MAIN)) && h.binds==1;
        Set<String> ivs=new HashSet<>();
        for(int i=0;i<3;i++){
            byte[] reply=h.outputs.get(i);
            ivs.add(Arrays.toString(Arrays.copyOfRange(reply,44,56)));
            ByteBuffer wire=decrypt(reply);
            ByteBuffer body=obj(wire,i==2?Host.PING:Host.BEACON,2);
            assert !wire.hasRemaining() && Arrays.equals(take(body,8),UNIT);
            assert body.getInt()==2 && Arrays.equals(blob(body),ascii(h.hostName)) && body.get()==1;
            assert (body.getShort()&65535)==(i==2?59869:h.ports.get(i)) && !body.hasRemaining();
        }
        assert ivs.size()==3;
        h.receiveFrame(GOOD,init,MAIN);assert h.duplicate==1;
        h.receiveFrame(GOOD,search(0,UNIT,1),MAIN);assert h.throttled==1 && h.ports.size()==3;
        h.stop.set(true);h.receiveFrame(GOOD,search(0,UNIT,1),MAIN);assert h.ports.size()==3;
        h=new Mock();h.receiveFrame(GOOD,search(0,UNIT,0),DIRECT);
        assert h.ports.equals(Arrays.asList(DIRECT,DIRECT));
        h.start-=181000000000L;
        h.receiveFrame(GOOD,search(0,UNIT,0),DIRECT);
        assert h.ports.size()==2;
        System.out.println("PASS: authenticated PC-only UDP, both ports, v2 replies, channel mapping, truncation, bad tags, duplicate, stop and expiry.");
    }
    static class Client {
        KeyPair pair;
        byte[] pub,params,hello,skey,guid;
        Client()throws Exception {
            pair=KeyPairGenerator.getInstance("X25519").generateKeyPair();
            byte[] raw=Arrays.copyOfRange(pair.getPublic().getEncoded(),12,44);
            pub=fars(PUB,1,cat(bytes(32),str(""),str(""),new byte[]{0},raw));
            params=cat(bytes(32),str(""),new byte[32],str(""),
                fars("X25519Params",1,cat(bytes(32),str(""),str(""))),
                str(""),size(32),str("SHA2-512"),size(1),SID,str(""),str(""));
            hello=fars("ClientHelloPacket",1,cat(str(CLIENT),str(SUITE),fars(DH,1,cat(params,pub))));
        }
        void receive(byte[] wire)throws Exception{
            ByteBuffer main=decrypt(wire);
            ByteBuffer helloObj=obj(main,"ServerHelloPacket",1);
            assert Arrays.equals(blob(helloObj),ascii("Tab-S8-lab"));
            guid=take(helloObj,16);
            assert helloObj.getLong()==0 && helloObj.getLong()==0;
            assert Arrays.equals(blob(helloObj),ascii(SUITE));
            ByteBuffer d=obj(helloObj,DH,1);
            assert !helloObj.hasRemaining() && !main.hasRemaining();
            assert Arrays.equals(take(d,params.length),params);
            byte[] serverPub=take(d,d.remaining());
            ByteBuffer peer=obj(ByteBuffer.wrap(serverPub),PUB,1);
            take(peer,32);
            assert blob(peer).length==0 && blob(peer).length==0 && peer.get()==0;
            byte[] raw=take(peer,32);
            assert !peer.hasRemaining();
            byte[] der=cat(Arrays.copyOf(pair.getPublic().getEncoded(),12),raw);
            KeyAgreement agreement=KeyAgreement.getInstance("X25519");
            agreement.init(pair.getPrivate());
            agreement.doPhase(KeyFactory.getInstance("X25519").generatePublic(new X509EncodedKeySpec(der)),true);
            skey=Arrays.copyOf(MessageDigest.getInstance("SHA-512").digest(
                cat(agreement.generateSecret(),str(""),pub,serverPub)),32);
        }
    }
    static byte[] readFrame(InputStream in)throws IOException{
        DataInputStream d=new DataInputStream(in);
        byte[] raw=new byte[36];d.readFully(raw);
        int n=ByteBuffer.wrap(raw).getInt(32);
        assert n>36&&n<4096;byte[] body=new byte[n];d.readFully(body);return cat(raw,body);
    }
    static void exchange(boolean corrupt)throws Exception {
        Mock server=new Mock();
        Client client=new Client();
        try(ServerSocket listen=new ServerSocket(0,1,InetAddress.getLoopbackAddress());
            Socket pc=new Socket(listen.getInetAddress(),listen.getLocalPort());
            Socket tablet=listen.accept()) {
            tablet.setSoTimeout(3000);pc.setSoTimeout(3000);
            java.util.concurrent.FutureTask<Boolean> run=new java.util.concurrent.FutureTask<>(()->{
                try { server.handshake(tablet.getInputStream(),tablet.getOutputStream());return true; }
                catch(AEADBadTagException ex){return false;}
                finally {server.clearExchange();}
            });
            new Thread(run).start();
            OutputStream out=pc.getOutputStream();
            byte[] request=packet(client.hello);
            out.write(request,0,10);out.flush();out.write(request,10,request.length-10);out.flush();
            client.receive(readFrame(pc.getInputStream()));
            byte[] finalPacket=sessionPacket(client.skey,client.guid,0L,connect());
            if (corrupt) finalPacket[finalPacket.length-1]^=1;
            out.write(cat(packet(fars("PromoteConnectionPacket",1,str(CLIENT))),finalPacket));out.flush();
            if(!corrupt) {
                byte[] reply=readFrame(pc.getInputStream());
                assert Arrays.equals(decodeDevice(reply,client.skey,client.guid,0,"ServerDeviceConnectPacket"),
                    cat(UNIT,u32(2),str("Tab-S8-lab")));
            }
            assert run.get(4,java.util.concurrent.TimeUnit.SECONDS)!=corrupt;
            assert server.hello==1 && server.reply==1 && server.promote==1 && server.session==(corrupt?0:1);
            assert server.shared==null && server.sessionKey==null && server.working==null;
            assert !server.owner.last.contains("LAB-PC");
        }
        System.out.println(corrupt?"PASS: loopback exchange rejects changed session tag.":"PASS: fragmented loopback ClientHello, ServerHello, independent X25519 derivation, Promote and first session tag.");
    }
    static final String TABLET="Tab-S8-lab";
    static byte[] u32(int n){return ByteBuffer.allocate(4).putInt(n).array();}
    static byte[] u64(long n){return ByteBuffer.allocate(8).putLong(n).array();}
    static byte[] inner(String name,byte[] data)throws Exception{
        byte[] envelope=packet(fars(name,1,data));
        return deviceEnvelope(envelope);
    }
    static byte[] deviceEnvelope(byte[] wire) {
        // Use non-zero spare capacity to ensure the server doesn't reflect it.
        return fars("DeviceDataPacket",1,cat(UNIT,u32(0),new byte[]{3,3,2},size(wire.length+84),
            size(0),size(wire.length),str("DefaultAllocator"),wire,bytes(84)));
    }
    static byte[] row(int ch,int keyboard,String name,int flag) {
        return cat(u32(ch),u32(keyboard),str(name),new byte[]{(byte)flag});
    }
    static byte[] layout(int channel,int counter,String tab,boolean reverse){
        byte[] values={1,1,1,0,0,1,0,0,0,10,0,0,0,5};
        byte[] pc=row(0,0,"LAB-PC",1),other=row(1,1,"UNTOUCHED",1);
        byte[] tablet=row(2,-1,tab,tab.isEmpty()?0:1);
        return cat(UNIT,u32(channel),u32(counter),str(reverse?"vertical":"horizontal"),values,
                reverse?tablet:pc,other,reverse?pc:tablet);
    }
    static byte[] wrapper(byte[] guid,long seq,byte[] content){
        return cat(new byte[]{5,1},bytes(5),guid,u64(seq),content);
    }
    static byte[] sessionPacket(byte[] key,byte[] guid,long seq,byte[] msg)throws Exception {
        byte[] raw=wrapper(guid,seq,msg);
        byte[] iv=bytes(12);
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(1,new SecretKeySpec(key,"AES"),new GCMParameterSpec(128,iv));
        return cat(SID,ByteBuffer.allocate(12).putInt(raw.length+36).putShort((short)12).putInt(raw.length)
            .putShort((short)16).array(),iv,cipher.doFinal(raw));
    }
    static ByteBuffer decodeSession(byte[] packet,byte[] key,byte[] guid,long seq,String type)throws Exception {
        ByteBuffer in=ByteBuffer.wrap(packet);
        assert Arrays.equals(take(in,32),SID) && in.getInt()==packet.length-36 && in.getShort()==12;
        assert in.getInt()==packet.length-72 && in.getShort()==16;
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
        c.init(2,new SecretKeySpec(key,"AES"),new GCMParameterSpec(128,take(in,12)));
        ByteBuffer p=ByteBuffer.wrap(c.doFinal(take(in,in.remaining())));
        int pad=p.get()&255;
        assert p.get()==1;take(p,pad);
        assert Arrays.equals(take(p,16),guid) && p.getLong()==seq;
        ByteBuffer payload=obj(p,type,1);
        assert !p.hasRemaining();return payload;
    }
    static byte[] decodeDevice(byte[] packet,byte[] key,byte[] guid,long seq,String name)throws Exception{
        ByteBuffer p=decodeSession(packet,key,guid,seq,"DeviceDataPacket");
        assert Arrays.equals(take(p,8),UNIT) && p.getInt()==2;
        assert p.get()==3 && p.get()==3 && p.get()==2;
        int capacity=(p.get()&255) | ((p.get()&255)<<8);
        assert (capacity&3)==2;
        capacity>>>=2;
        assert p.get()==1;
        int used=p.get()&255;
        if ((used&1)==1) used>>>=1;
        else {
            assert (used&3)==2;
            used=(used|((p.get()&255)<<8))>>>2;
        }
        assert Arrays.equals(blob(p),ascii("DefaultAllocator")) && used+84==capacity && p.remaining()==capacity;
        ByteBuffer inner=decrypt(take(p,used));
        assert Arrays.equals(take(p,84),new byte[84]);
        ByteBuffer data=obj(inner,name,1);
        assert !inner.hasRemaining();
        return take(data,data.remaining());
    }
    static class Clock extends Mock {
        long now;
        long elapsed(){return now;}
    }
    static Clock ready(){
        Clock h=new Clock();
        h.guid=bytes(16);h.peerName=CLIENT.clone();h.sessionKey=bytes(32);h.sessionId=SID.clone();
        return h;
    }
    static byte[] connect()throws Exception {
        return inner("ClientDeviceConnectPacket",cat(UNIT,u32(0),str(CLIENT)));
    }
    static void emit(Clock h,ByteArrayOutputStream out,byte[] packet)throws Exception {
        h.process(wrapper(h.guid,h.nextRx,packet),out);
    }
    static void registration()throws Exception {
        Clock h=ready();
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        emit(h,out,connect());
        assert h.phase==1 && h.clientDevice==1 && h.serverDevice==1 && h.owner.pin()==null;
        assert Arrays.equals(decodeDevice(out.toByteArray(),h.sessionKey,h.guid,0,"ServerDeviceConnectPacket"),
                cat(UNIT,u32(2),str(TABLET)));
        out.reset();
        byte[] proposal=inner("SettingsPacket",layout(0,95,"",false));
        emit(h,out,proposal);
        assert h.phase==2 && h.row==3 && h.settingsTx==1 && h.confirmed==0 && h.owner.pin().length==32;
        assert Arrays.equals(decodeDevice(out.toByteArray(),h.sessionKey,h.guid,1,"SettingsPacket"),
            layout(2,96,TABLET,false));
        out.reset();
        h.now+=1000;
        emit(h,out,proposal);
        emit(h,out,inner("SettingsPacket",layout(0,96,TABLET,false)));
        assert h.phase==3 && h.confirmed==1 && h.settingsTx==1 && out.size()==0;
        h.now+=1000;
        emit(h,out,inner("SettingsPacket",layout(0,97,TABLET,true)));
        assert h.row==1 && h.settingsTx==2 && h.settingsRx==4;
        assert Arrays.equals(decodeDevice(out.toByteArray(),h.sessionKey,h.guid,2,"SettingsPacket"),
            layout(2,98,TABLET,true));
        assert !h.owner.last.contains("UNTOUCHED") && !h.owner.last.contains(TABLET);
        out.reset();
        h.now+=1000;
        emit(h,out,inner("SettingsPacket",layout(0,98,"EXISTING-HOST",false)));
        emit(h,out,inner("SettingsPacket",layout(0,99,"--remove-from-flow",false)));
        assert h.conflicts==2 && h.settingsTx==2 && out.size()==0;
        emit(h,out,inner("UnsupportedCommand",bytes(15)));
        emit(h,out,fars("GlobalDataPacket",1,bytes(25)));
        assert h.ignored==2 && out.size()==0;
        System.out.println("PASS: registration, layout round trip, preserved existing hosts and keyboard map, reorder, conflicts, no reply loops, ignored data.");
    }
    static void rejected()throws Exception{
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        for(int n=0;n<8;n++){
            Clock h=ready();
            byte[] message=connect();
            if(n==0)h.pin=h.fingerprint(ascii("OTHER-PC"));
            if(n==1)message=inner("ClientDeviceConnectPacket",cat(UNIT,u32(1),str(CLIENT)));
            if(n==2)message=inner("ClientDeviceConnectPacket",cat(UNIT,u32(0),str("WRONG")));
            if(n==3)message=inner("SettingsPacket",layout(0,10,"",false));
            if(n==4) {
                byte[] wire=packet(fars("ClientDeviceConnectPacket",1,cat(UNIT,u32(0),str(CLIENT))));
                wire[wire.length-1]^=1;message=deviceEnvelope(wire);
            }
            byte[] wrapped=wrapper(h.guid,n==5?1:0,message);
            if(n==6)wrapped[7]^=1;
            if(n==7)wrapped[1]=0;
            try{h.process(wrapped,out);throw new AssertionError(n);}
            catch(IOException|AEADBadTagException expected){}
            assert out.size()==0 && h.owner.pin()==null;
            h.clearExchange();
            assert h.nested==null && h.guid==null && h.sessionKey==null;
        }
        Clock h=ready();
        byte[] msg=wrapper(h.guid,0,connect());
        h.process(msg,out);out.reset();
        try {h.process(msg,out);throw new AssertionError("replay");}catch(IOException expected){}
        assert out.size()==0;
        System.out.println("PASS: incorrect PC, channel, name, order, nested tag, sequence, GUID, flags and replay all blocked.");
    }
    static void duration()throws Exception {
        Clock h=ready();
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        emit(h,out,connect());out.reset();
        emit(h,out,inner("SettingsPacket",layout(0,1,TABLET,false)));out.reset();
        for(int n=0;n<150;n++){
            h.now+=15000;
            long stamp=1780000000L+15*n;
            byte[] pulse=fars("HeartbeatPacket",1,cat(u64(stamp-15),u64(stamp)));
            emit(h,out,pulse);
            ByteBuffer reply=decodeSession(out.toByteArray(),h.sessionKey,h.guid,n+2,"HeartbeatPacket");
            assert reply.getLong()==stamp && reply.getLong()>0 && !reply.hasRemaining();
            out.reset();
            emit(h,out,pulse);
            assert out.size()==0 && h.running();
        }
        assert h.secondsOnline()==2250 && h.heartbeatRx==300 && h.heartbeatTx==150 && h.nextRx==302;
        h.now+=1000;
        emit(h,out,fars("HeartbeatPacket",1,new byte[]{19}));
        assert decodeSession(out.toByteArray(),h.sessionKey,h.guid,152,"HeartbeatPacket").get()==19;
        assert h.counts("ok").contains("Longest=2251 s");
        h.stop.set(true);
        assert !h.running();
        System.out.println("PASS: 37.5 simulated minutes, 302 inbound frames, 150 timed heartbeat replies, burst suppression and stop.");
    }
    static void resume()throws Exception{
        Clock h=ready(); ByteArrayOutputStream out=new ByteArrayOutputStream();
        emit(h,out,connect());out.reset();emit(h,out,inner("SettingsPacket",layout(0,1,TABLET,false)));out.reset();
        byte[] remembered=h.owner.pin();
        assert remembered!=null && !Arrays.equals(remembered,KEY) && h.correctPC(CLIENT);
        h.lost(new EOFException()); h.clearExchange();
        assert h.losses==1 && h.sessionKey==null && h.nextTx==0 && h.nextRx==0;
        h.guid=bytes(16);h.sessionKey=bytes(32);h.sessionId=bytes(32);
        emit(h,out,connect());out.reset();emit(h,out,inner("SettingsPacket",layout(0,1,TABLET,false)));out.reset();
        assert h.resumed==1;
        Clock after=ready();after.owner.stored=remembered;after.pin=after.owner.pin();
        assert after.correctPC(CLIENT) && !after.correctPC(ascii("UNRELATED"));
        after.receiveFrame(GOOD,beacon(),MAIN);
        assert after.ports.equals(Collections.singletonList(MAIN));
        assert !after.allowed(WRONG);
        after.owner.stored=null;
        assert after.owner.pin()==null;
        System.out.println("PASS: same-run reconnect, restart with saved PC fingerprint, fresh session state and remembered-PC discovery.");
    }

    // Drive the production accept and idle-read loops with a local socket only.
    static class LoopHost extends Mock {
        boolean allowed(InetAddress value) {return value.isLoopbackAddress();}
    }
    static byte[] round(LoopHost h,boolean stop,boolean partial)throws Exception{
        Client pc=new Client();
        try(Socket s=new Socket(h.listener.getInetAddress(),h.listener.getLocalPort())) {
            s.setSoTimeout(4000);
            h.lastInit=h.elapsed();
            java.util.concurrent.FutureTask<Boolean> task=new java.util.concurrent.FutureTask<>(()->{
                h.accept();return true;
            });
            new Thread(task).start();
            OutputStream writer=s.getOutputStream();
            InputStream reader=s.getInputStream();
            writer.write(packet(pc.hello));writer.flush();
            pc.receive(readFrame(reader));
            writer.write(cat(packet(fars("PromoteConnectionPacket",1,str(CLIENT))),
                sessionPacket(pc.skey,pc.guid,0,connect())));writer.flush();
            assert Arrays.equals(decodeDevice(readFrame(reader),pc.skey,pc.guid,0,"ServerDeviceConnectPacket"),
                    cat(UNIT,u32(2),str(TABLET)));
            byte[] config=sessionPacket(pc.skey,pc.guid,1,inner("SettingsPacket",layout(0,24,TABLET,true)));
            writer.write(config,0,12);writer.flush();
            if(partial)Thread.sleep(620); // one short timeout after a partial header
            writer.write(config,12,config.length-12);writer.flush();
            assert Arrays.equals(decodeDevice(readFrame(reader),pc.skey,pc.guid,1,"SettingsPacket"),
                    layout(2,25,TABLET,true));
            byte[] pulse=fars("HeartbeatPacket",1,cat(u64(0),u64(1780123456L)));
            writer.write(cat(sessionPacket(pc.skey,pc.guid,2,fars("GlobalDataPacket",1,bytes(14))),
                sessionPacket(pc.skey,pc.guid,3,pulse)));writer.flush();
            ByteBuffer ack=decodeSession(readFrame(reader),pc.skey,pc.guid,2,"HeartbeatPacket");
            assert ack.getLong()==1780123456L;
            assert h.handoff.compareAndSet(1,2);
            writer.write(sessionPacket(pc.skey,pc.guid,4,crossing(0,0x3f000000)));writer.flush();
            assert Arrays.equals(decodeDevice(readFrame(reader),pc.skey,pc.guid,3,"SetCurrentHostPacket"),u32(2));
            for(int n=0;n<50 && h.handoff.get()!=3;n++)Thread.sleep(2);
            assert h.handoff.compareAndSet(3,4);
            writer.write(sessionPacket(pc.skey,pc.guid,5,crossing(0,0x3f000000)));writer.flush();
            if(stop)h.stop.set(true);else s.shutdownOutput();
            assert task.get(3,java.util.concurrent.TimeUnit.SECONDS);
            assert h.handoff.get()==0 && h.edgeAck==h.tcp;
            assert h.stream==null && h.nested==null && h.sessionKey==null && h.guid==null;
            return pc.guid;
        }
    }
    static void loopbackRegistration()throws Exception {
        LoopHost host=new LoopHost();
        try (ServerSocket ss=new ServerSocket(0,2,InetAddress.getLoopbackAddress())) {
            host.listener=ss;
            byte[] first=round(host,false,true);
            assert host.losses==1 && host.issue==1 && host.pin.length==32 && host.running();
            byte[] second=round(host,true,false);
            assert !Arrays.equals(first,second) && host.resumed==1 && host.tcp==2;
            assert host.heartbeatTx==2 && host.confirmed==2 && host.settingsTx==2;
            assert host.issue==1 && !host.running();
            LoopHost restart=new LoopHost();
            restart.listener=ss;restart.owner.stored=host.owner.pin().clone();restart.pin=restart.owner.pin();
            round(restart,true,false);
            assert restart.confirmed==1 && restart.issue==0 && !restart.running();
        }
        System.out.println("PASS: real loopback sockets, mid-header timeout, settings and heartbeat, peer disconnect, fresh handshake, manual stop and new worker.");
    }

    static class NetworkRetry extends Mock {
        int calls;
        void cycle() throws Exception {
            calls++;
            if(calls==1) throw new SocketException("temporary test outage");
            stop.set(true);
        }
    }
    static void auditClock() throws Exception {
        Clock h=ready();ByteArrayOutputStream out=new ByteArrayOutputStream();
        emit(h,out,connect());out.reset();
        emit(h,out,inner("SettingsPacket",layout(0,1,"",false)));out.reset();
        h.now=1800000L;
        assert h.running() && h.confirmedTime()==0 && !h.counts("test").contains("30 min confirmed");
        emit(h,out,inner("SettingsPacket",layout(0,2,TABLET,false)));
        h.now+=1800000L;
        assert h.confirmedTime()==0; // no new verified frame
        emit(h,out,fars("HeartbeatPacket",1,cat(u64(5),u64(9))));
        assert h.confirmedTime()==1800 && h.counts("test").contains("30 min confirmed");
        h.finishStreak();h.clearExchange();
        assert h.bestConfirmed==1800 && h.confirmedTime()==0;
        Clock conflict=ready();out.reset();
        emit(conflict,out,connect());out.reset();
        emit(conflict,out,inner("SettingsPacket",layout(0,1,TABLET,false)));out.reset();
        conflict.now=1000L;
        emit(conflict,out,inner("SettingsPacket",layout(0,2,"OLD-HOST",false)));
        assert conflict.phase==1 && conflict.confirmedTime()==0 && conflict.secondsOnline()==0 && out.size()==0;
        NetworkRetry r=new NetworkRetry();
        r.owner.stored=r.fingerprint(CLIENT);
        r.loop();
        assert r.calls==2 && r.retries==1;
        NetworkRetry unpaired=new NetworkRetry();
        try {unpaired.loop();throw new AssertionError();}
        catch(SocketException expected){}
        assert unpaired.calls==1 && unpaired.retries==0;
        System.out.println("PASS: timer excludes unconfirmed and idle intervals, conflict resets streak, transient network retry only for a saved PC.");
    }

    static byte[] crossing(int code,int positionBits)throws Exception{
        return inner("InitiateFlowPacket",cat(u32(code),u32(positionBits)));
    }
    static Clock listed()throws Exception {
        Clock h=ready();
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        emit(h,out,connect());
        emit(h,out,inner("SettingsPacket",layout(0,90,TABLET,false)));
        assert h.handoff.get()==1 && h.ctrl==1 && h.pcPosition==1 && h.row==3;
        return h;
    }
    static void arm(Clock h){
        assert h.handoff.compareAndSet(1,2);
        h.edgeTick();
    }
    static void edgeTest()throws Exception {
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        Clock h=listed();
        byte[] move=crossing(1,Float.floatToIntBits(0.51f));
        emit(h,out,move);
        assert h.edgeRx==1 && h.edgeBlocked==1 && h.edgeAck==0 && out.size()==0;
        arm(h);
        emit(h,out,move);
        assert h.handoff.get()==3 && h.edgeAck==1 && h.arrived==0;
        byte[] response=decodeDevice(out.toByteArray(),h.sessionKey,h.guid,2,"SetCurrentHostPacket");
        assert Arrays.equals(response,u32(2));
        out.reset();
        emit(h,out,move);assert out.size()==0;
        assert h.handoff.compareAndSet(3,4);
        h.edgeTick();assert h.arrived==1 && h.handoff.get()==1;
        arm(h);emit(h,out,move);assert out.size()==0;
        h.now+=10001;
        emit(h,out,move);assert h.edgeAck==2 && out.size()>0;
        out.reset();
        h.now+=20001;
        h.edgeTick();
        assert h.noMotion==1 && h.arrived==1 && h.handoff.get()==1;
        arm(h);h.now+=60001;emit(h,out,move);
        assert h.handoff.get()==1 && h.edgeAck==2 && out.size()==0;
        arm(h);h.handoff.set(1);h.edgeTick();
        emit(h,out,move);assert out.size()==0;
        arm(h);h.clearExchange();assert h.handoff.get()==0;
        System.out.println("PASS: explicit one-shot edge response for channel 3, movement signal, cooldown, missing motion, expiry, cancel and disconnect.");
    }
    static void edgeSafety()throws Exception {
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        for(int d=0;d<4;d++) {
            Clock h=listed();arm(h);
            emit(h,out,crossing(d,0x3f000000));
            assert Arrays.equals(decodeDevice(out.toByteArray(),h.sessionKey,h.guid,2,"SetCurrentHostPacket"),u32(2));
            out.reset();
        }
        Clock h=listed();arm(h);
        for(int pos:new int[]{0,3,-1,0x80000000,0x3f800000,0x40000000,0x7fc00000,0x7f800000,0xbf000000}) {
            emit(h,out,crossing(0,pos));
        }
        for(int code:new int[]{-1,4,5,Integer.MAX_VALUE})emit(h,out,crossing(code,0x3f000000));
        emit(h,out,inner("InitiateFlowPacket",new byte[4]));
        emit(h,out,inner("SetCurrentHostPacket",u32(1)));
        emit(h,out,fars("GlobalDataPacket",1,bytes(10)));
        assert h.edgeInvalid==14 && h.globalIgnored==1 && h.unknownDevice==1 && out.size()==0;
        byte[] conflict=layout(0,91,"OtherTablet",false);
        emit(h,out,inner("SettingsPacket",conflict));emit(h,out,crossing(0,0x3f000000));
        assert h.handoff.get()==0 && h.edgeAck==0 && out.size()==0;
        Clock turned=listed();
        arm(turned);
        emit(turned,out,inner("SettingsPacket",layout(0,91,TABLET,false)));
        assert turned.handoff.get()==2;
        byte[] before=layout(0,92,TABLET,false);
        byte[] updated=cat(Arrays.copyOfRange(before,0,16),str("vertical"),
                Arrays.copyOfRange(before,16+str("horizontal").length,before.length));
        emit(turned,out,inner("SettingsPacket",updated));out.reset();
        assert turned.handoff.get()==1 && turned.armSince==-1;
        emit(turned,out,crossing(1,0x3f000000));
        assert turned.edgeAck==0 && out.size()==0;
        Clock fresh=ready();
        emit(fresh,out,connect());out.reset();
        emit(fresh,out,inner("SettingsPacket",layout(0,91,"",false)));out.reset();
        assert fresh.phase==2 && fresh.handoff.get()==0;
        emit(fresh,out,crossing(1,0x3f000000));assert out.size()==0;
        for(int i=0;i<3;i++) {
            Clock guard=listed();arm(guard);
            byte[] change=layout(0,91,TABLET,false);
            if (i==0) change[16+str("horizontal").length]=0;
            if (i==1) change[change.length-1]=0;
            if (i==2) ByteBuffer.wrap(change).putInt(change.length-str(TABLET).length-1-4,1);
            emit(guard,out,inner("SettingsPacket",change));out.reset();
            emit(guard,out,crossing(1,0x3f000000));
            assert guard.handoff.get()==0 && guard.edgeAck==0 && out.size()==0;
        }
        Clock wrong=listed();arm(wrong);
        byte[] wrongFrame=wrapper(wrong.guid,wrong.nextRx,crossing(1,0x3f000000));
        wrongFrame[7]^=1;
        try { wrong.process(wrongFrame,out);throw new AssertionError("bad connection"); }
        catch(IOException expected){}
        assert out.size()==0;
        System.out.println("PASS: four edges, blocked control markers, invalid positions, wrong session, settings conflict, unlisted tablet and keyboard channel mismatch.");
    }

    static void keyboardMapping()throws Exception{
        // Put the tablet first to catch an accidental claim of a later PC's slot.
        for(int n=0;n<9;n++){
            Clock h=ready();
            ByteArrayOutputStream out=new ByteArrayOutputStream();
            h.offerKeyboard.set(n!=1);
            emit(h,out,connect());out.reset();
            byte[] options={1,0,1,0,0,1,0,0,0,10,0,0,0,5};
            if(n==2) options[5]=0;
            if(n==6) options[0]=0;
            byte[] pc=row(0,0,"LAB-PC",1), other=row(1,n==3?2:1,"OTHER",1);
            int original=n==4?1:n==5?2:-1;
            int enabled=n==7?0:1;
            byte[] tab=row(2,original,n==8?"":TABLET,n==8?0:enabled);
            byte[] body=cat(str("horizontal"),options,tab,pc,other);
            emit(h,out,inner("SettingsPacket",cat(UNIT,u32(0),u32(20),body)));
            boolean offer=n==0 || n==8;
            byte[] returned=decodeDevice(out.toByteArray(),h.sessionKey,h.guid,1,"SettingsPacket");
            assert Arrays.equals(returned,cat(UNIT,u32(2),u32(21),str("horizontal"),options,
                    row(2,offer?2:original,TABLET,enabled),pc,other));
            assert h.targetKeyboard==original;
            assert h.edgeHint.contains("Keyboard 3 requested")==offer;
            assert h.edgeHint.contains("Keyboard 3 mapped")==(n==5);
            assert h.edgeHint.contains("mapping conflict")==(n==3 || n==4);
            if(!offer)continue;
            out.reset();h.now+=1000L;
            emit(h,out,inner("SettingsPacket",cat(UNIT,u32(0),u32(21),body)));
            assert out.size()==0 && h.targetKeyboard==-1;
            h.now+=1000L;
            emit(h,out,inner("SettingsPacket",cat(UNIT,u32(0),u32(22),str("horizontal"),options,
                    row(2,2,TABLET,1),pc,other)));
            assert out.size()==0 && h.targetKeyboard==2 && h.edgeHint.contains("Keyboard 3 mapped");
            assert h.handoff.get()==1;
        }
        System.out.println("PASS: linked tablet keyboard proposal, PC confirmation, conflict handling and echo suppression.");
    }
    static void persistentFlow()throws Exception{
        Clock h=ready();
        h.now=6*60*60*1000L;
        h.offer();
        assert !h.running() && h.ports.isEmpty();
        h.pin=h.fingerprint(CLIENT);
        h.offer();
        h.offer();
        assert h.running() && h.ports.equals(Arrays.asList(MAIN,DIRECT));
        assert obj(decrypt(h.outputs.get(0)),Host.BEACON,2).remaining()>12;
        assert obj(decrypt(h.outputs.get(1)),Host.PING,2).remaining()>12;
        h.update();
        assert !h.owner.last.contains("s left");
        h.now+=30000L;
        h.offer();
        assert h.ports.size()==4;
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        emit(h,out,connect());
        byte[] pc=row(0,0,"LAB-PC",1),tablet=row(2,-1,TABLET,1),other=row(1,1,"OTHER",1);
        byte[] options={1,0,1,0,0,1,0,0,0,10,0,0,0,5};
        for(int i=1;i<=4;i++){
            options[1]=(byte)(i==4?1:0);
            byte[] arranged=cat(UNIT,u32(0),u32(i),str(i<3?"horizontal":"vertical"),options,
                    other,i%2==1?pc:tablet,i%2==1?tablet:pc);
            emit(h,out,inner("SettingsPacket",arranged));
            assert h.route.get()==(i==4?12:i);
            h.now+=30000L;
            h.offer();
            assert h.ports.size()==4;
        }
        out.reset();
        h.automatic.set(true);
        byte[] move=crossing(1,0x3f000000);
        for(int n=0;n<6;n++){
            emit(h,out,move);
            assert h.handoff.get()==3 && h.edgeAck==n+1;
            assert h.handoff.compareAndSet(3,n%2==0?4:7);
            h.edgeTick();
            assert h.handoff.get()==1;
            out.reset();
            emit(h,out,move);
            assert out.size()==0;
            h.now+=60000L;
        }
        assert h.btArrivals==3 && h.arrived==3 && h.edgeBlocked==6;
        h.clearExchange();
        assert h.route.get()==0 && h.automatic.get() && h.handoff.get()==0;
        h.now+=8*60*60*1000L;
        assert h.running();
        h.guid=bytes(16);h.sessionKey=bytes(32);h.sessionId=bytes(32);
        emit(h,out,connect());
        out.reset();emit(h,out,move);
        assert out.size()==0 && h.handoff.get()==0;
        emit(h,out,inner("SettingsPacket",layout(0,1,TABLET,false)));
        assert h.route.get()==0; // Third screen intervenes.
        out.reset();emit(h,out,move);
        assert h.edgeAck==7;
        h.automatic.set(false);
        h.handoff.set(1);out.reset();h.now+=60000L;
        emit(h,out,move);
        assert out.size()==0;
        h.clearExchange();h.stop.set(true);h.offer();
        assert !h.running() && h.ports.size()==4;
        System.out.println("PASS: saved PC after hours offline, directed offers, adjacent edges, automatic crossings and explicit stop.");
    }
    static void failures()throws Exception{
        Mock h=new Mock();
        for(int i:new int[]{0,1,127,128,255,256,4095,4096,8192}) {
            ByteArrayOutputStream out=new ByteArrayOutputStream();
            h.size(out,i);
            assert Arrays.equals(size(i),out.toByteArray());
            assert h.size(ByteBuffer.wrap(out.toByteArray()))==i;
        }
        for (int n:new int[]{-1,0,37,4060,Integer.MAX_VALUE}) {
            byte[] prefix=new byte[36];ByteBuffer.wrap(prefix).putInt(32,n);
            try {h.nextFrame(new ByteArrayInputStream(prefix),ID,KEY);throw new AssertionError();}
            catch(IOException expected){}
        }
        byte[] truncated=packet(new Client().hello);
        ByteArrayOutputStream result=new ByteArrayOutputStream();
        try {h.handshake(new ByteArrayInputStream(Arrays.copyOf(truncated,truncated.length-1)),result);throw new AssertionError();}
        catch(IOException expected){}
        assert result.size()==0 && h.reply==0;
        h.peerName=ascii("SOMEONE-ELSE");
        try{h.handshake(new ByteArrayInputStream(truncated),result);throw new AssertionError();}
        catch(IOException expected){}
        assert result.size()==0 && h.reply==0;
        h.clearExchange();
        h.hostName="invalid name with spaces";
        byte[] old=h.key;
        assert h.probe().startsWith("Interrupted") && Arrays.equals(old,new byte[32]);
        assert h.key==null;
        System.out.println("PASS: length boundaries, partial TCP reads, PC name conflict, invalid tablet name and key cleanup.");
    }
    public static void main(String[] args)throws Exception {
        if(!HostTest.class.desiredAssertionStatus())throw new AssertionError("Use -ea");
        discovery();exchange(false);exchange(true);failures();registration();rejected();duration();resume();loopbackRegistration();auditClock();edgeTest();edgeSafety();persistentFlow();keyboardMapping();
    }
}
