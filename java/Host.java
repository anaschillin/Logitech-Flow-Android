package org.flowprobe;

import java.io.*;
import java.net.*;
import java.nio.ByteBuffer;
import java.security.*;
import java.security.spec.X509EncodedKeySpec;
import java.util.Arrays;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import javax.crypto.*;
import javax.crypto.spec.*;

/** One opt-in window, one paired mouse, one configured PC.
 * No network destination or port is ever taken from a received packet.
 * The network worker owns this instance and all its temporary buffers.
 */
public class Host {
    static final String PC = "192.0.2.1";
    static final int MAIN = 59870, DIRECT = 59871, TUNNEL = 59869;
    static final String INIT = "InitiateDiscoveryPacket", BEACON = "BeaconPacket", PING = "PingPacket";
    static final int MAX = 8192;
    AuthWorker owner;
    byte[] key, selector, identity;
    String hostName;
    String targetPC=PC;
    AtomicBoolean stop;
    SecureRandom rng = new SecureRandom();

    InetAddress peer;
    DatagramSocket main, direct;
    ServerSocket listener;
    Socket stream;
    long start, lastInit, lastPing, lastReport;
    int udp, directed, valid, init, beacon, ping, wrongDevice, wrongChannel, rejected, other;
    int sentMain, sentDirect, sentPing, tcp, hello, reply, promote, session;
    int duplicate, throttled, issue, invalidLayout;
    String stage = "Opening ports", issueAt = "";
    byte[] peerName, sessionId, sessionKey, shared;
    // Only nonces from this opt-in run. No addresses, packets or credentials persisted.
    byte[] seen = new byte[12*256];
    int seenCount;

    void require(boolean ok) throws IOException {
        if (!ok) throw new IOException();
    }
    byte[] random(int n) {
        byte[] a = new byte[n];
        rng.nextBytes(a);
        return a;
    }
    void wipe(byte[] b) {
        if (b != null) Arrays.fill(b,(byte)0);
    }
    byte[] read(ByteBuffer in, int n) throws IOException {
        require(n>=0 && n<=in.remaining() && n<=MAX);
        byte[] a = new byte[n];
        in.get(a);
        return a;
    }
    int size(ByteBuffer in) throws IOException {
        int a = in.get() & 255;
        if ((a&1)==1) return a>>>1;
        require((a&3)==2);
        int n = (a>>>2) | ((in.get()&255)<<6);
        require(n>=128 && n<=MAX);
        return n;
    }
    void size(ByteArrayOutputStream out, int n) throws IOException {
        require(n>=0 && n<=MAX);
        if (n<128) out.write(n*2+1);
        else {
            out.write(n*4+2);
            out.write(n>>>6);
        }
    }
    byte[] blob(ByteBuffer in, int max) throws IOException {
        int n=size(in);
        require(n<=max);
        return read(in,n);
    }
    void blob(ByteArrayOutputStream out, byte[] bytes) throws IOException {
        size(out,bytes.length);
        out.write(bytes);
    }
    void text(ByteArrayOutputStream out, String name) throws IOException {
        blob(out,name.getBytes("UTF-8"));
    }
    boolean equalsText(byte[] value, String expected) throws IOException {
        return Arrays.equals(value,expected.getBytes("UTF-8"));
    }
    byte[] fars(String name, int version, byte[] data) throws IOException {
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        out.write("FARS".getBytes("US-ASCII"));
        text(out,name);
        out.write(version>>>8);
        out.write(version);
        blob(out,data);
        return out.toByteArray();
    }
    byte[] className(ByteBuffer in) throws IOException {
        require(in.getInt()==0x46415253);
        return blob(in,80);
    }
    ByteBuffer body(ByteBuffer in, int version) throws IOException {
        require(in.getShort()==version);
        return ByteBuffer.wrap(blob(in,MAX));
    }
    ByteBuffer object(ByteBuffer in, String type) throws IOException {
        require(equalsText(className(in),type));
        return body(in,1);
    }
    byte[] seal(byte[] msg, int pad) throws Exception {
        return encrypt(msg,pad,selector,key,0);
    }
    byte[] encrypt(byte[] msg,int pad,byte[] id,byte[] aes,int flags) throws Exception {
        require(pad>=0 && pad<=127 && msg.length+74+pad<MAX);
        byte[] plain=random(msg.length+2+pad);
        plain[0]=(byte)pad;
        plain[1]=(byte)flags;
        System.arraycopy(msg,0,plain,pad+2,msg.length);
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        byte[] iv=random(12);
        cipher.init(Cipher.ENCRYPT_MODE,new SecretKeySpec(aes,"AES"),new GCMParameterSpec(128,iv));
        byte[] enc=cipher.doFinal(plain);
        wipe(plain);
        ByteBuffer out=ByteBuffer.allocate(56+enc.length);
        out.put(id);
        out.putInt(20+enc.length);
        out.putShort((short)12);
        out.putInt(enc.length-16);
        out.putShort((short)16);
        out.put(iv);
        out.put(enc);
        return out.array();
    }
    byte[] open(byte[] wire, byte[] id, byte[] aes) throws Exception {
        require(wire.length>=74 && wire.length<MAX);
        ByteBuffer in=ByteBuffer.wrap(wire);
        require(MessageDigest.isEqual(read(in,32),id));
        require(in.getInt()==wire.length-36 && in.getShort()==12);
        require(in.getInt()==wire.length-72 && in.getShort()==16);
        byte[] iv=read(in,12);
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE,new SecretKeySpec(aes,"AES"),new GCMParameterSpec(128,iv));
        return cipher.doFinal(wire,56,wire.length-56);
    }
    ByteBuffer unwrap(byte[] plain) throws IOException {
        require(plain.length>=2 && plain[1]==0);
        int skip=2+(plain[0]&255);
        require(skip<plain.length);
        return ByteBuffer.wrap(plain,skip,plain.length-skip);
    }
    boolean distinct(byte[] wire) {
        if (seenCount>=256) {
            System.arraycopy(seen,12*128,seen,0,12*128);
            seenCount=128;
        }
        for(int n=0;n<seenCount;n++) {
            int off=n*12;
            int diff=0;
            for (int j=0;j<12;j++) diff=diff | (seen[off+j]^wire[44+j]);
            if (diff==0) return false;
        }
        System.arraycopy(wire,44,seen,seenCount*12,12);
        seenCount++;
        return true;
    }
    byte[] announcement(String type, int port, int flag) throws Exception {
        require(port==MAIN || port==DIRECT);
        require(type.equals(BEACON) || type.equals(PING));
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        out.write(identity);
        DataOutputStream fields=new DataOutputStream(out);
        fields.writeInt(2); // tablet button 3
        text(out,hostName);
        fields.writeByte(flag);
        fields.writeShort(type.equals(PING)?TUNNEL:port);
        int pad=type.equals(BEACON)?(port==MAIN?44:40):(port==MAIN?38:62);
        return seal(fars(type,2,out.toByteArray()),pad);
    }
    long elapsed() { return (System.nanoTime()-start)/1000000L; }
    boolean running() {
        return !stop.get() && (pin!=null || phase>0 || elapsed()-waitStart<180000L);
    }
    boolean allowed(InetAddress addr) {
        return addr!=null && targetPC.equals(addr.getHostAddress());
    }
    void sendToPC(byte[] wire, int port) throws Exception {
        require(allowed(peer) && (port==MAIN || port==DIRECT) && running() && (init>0 || pin!=null));
        DatagramPacket p=new DatagramPacket(wire,wire.length,peer,port);
        DatagramSocket socket=port==MAIN?main:direct;
        socket.send(p);
    }
    void announce(String kind,int port,int flag) throws Exception {
        byte[] frame=announcement(kind,port,flag);
        sendToPC(frame,port);
        if (port==MAIN) sentMain++;
        else sentDirect++;
        if (kind.equals(PING)) sentPing++;
    }
    void discovery(ByteBuffer in,int port) throws Exception {
        byte[] type=className(in);
        boolean search=equalsText(type,INIT);
        boolean isBeacon=equalsText(type,BEACON);
        if (!search && !isBeacon && !equalsText(type,PING)) { other++;return; }
        ByteBuffer data=body(in,search?1:2);
        require(!in.hasRemaining());
        if (!Arrays.equals(read(data,8),identity)) { wrongDevice++;return; }
        if (data.getInt()!=0) { wrongChannel++;return; }
        byte[] name=null;
        if (!search) {
            name=blob(data,96);
            require(name.length>0);
        }
        int flag=data.get()&255;
        require(flag<=1);
        if (!search) {
            int announced=data.getShort()&65535;
            require(isBeacon?(announced==MAIN || announced==DIRECT):announced==TUNNEL);
        }
        require(!data.hasRemaining());
        long now=elapsed();
        if (search) {
            init++;
            if (lastInit>=0 && now-lastInit<2500L) { throttled++;return; }
            lastInit=now;
            stage="Waiting for PC 1 to connect";
            if (listener==null) {
                stage="Binding TCP 59869";
                startListener();
                stage="Waiting for PC 1 to connect";
            }
            if (port==MAIN) announce(BEACON,MAIN,flag);
            announce(BEACON,DIRECT,flag);
            announce(PING,port,flag);
            lastPing=now;
        } else {
            if (isBeacon) beacon++;
            else ping++;
            if(!correctPC(name)) { rejected++;return; }
            if(isBeacon && pin!=null && (lastInit<0 || now-lastInit>15000L)) {
                if(listener==null) startListener();
                lastInit=now;
                stage="Reconnecting to remembered PC";
            }
            if (lastInit<0 || now-lastInit>15000L) return;
            if (peerName==null) peerName=name;
            require(Arrays.equals(name,peerName));
            if (isBeacon && (lastPing<0 || now-lastPing>=1000L)) {
                announce(PING,port,flag);
                lastPing=now;
            }
        }
    }
    void handleUDP(InetAddress source,byte[] packet,int port) throws Exception {
        if (!allowed(source) || (port!=MAIN && port!=DIRECT) || !running()) return;
        udp++;
        if (port==DIRECT) directed++;
        byte[] plain=open(packet,selector,key);
        try {
            if (distinct(packet)) {
                valid++;
                discovery(unwrap(plain),port);
            } else duplicate++;
        } catch(Exception bad) {
            wipe(plain);
            if (bad instanceof SocketException || bad instanceof GeneralSecurityException) throw bad;
            invalidLayout++;
            return;
        }
        wipe(plain);
    }
    void receive(DatagramSocket sock,int port) throws Exception {
        byte[] buf=new byte[MAX];
        DatagramPacket p=new DatagramPacket(buf,buf.length);
        try {
            sock.receive(p);
        } catch(Exception ex) {
            if (ex instanceof SocketTimeoutException) return;
            throw ex;
        }
        if (!allowed(p.getAddress())) return;
        receiveFrame(p.getAddress(),Arrays.copyOf(buf,p.getLength()),port);
    }
    void receiveFrame(InetAddress address,byte[] frame,int port) throws Exception {
        try {
            handleUDP(address,frame,port);
        } catch(Exception ex) {
            if (ex instanceof SocketException) throw ex;
            if (ex instanceof GeneralSecurityException && !(ex instanceof BadPaddingException)) throw ex;
            rejected++;
        }
    }
    void startListener() throws Exception {
        listener=new ServerSocket();
        listener.setReuseAddress(true);
        listener.bind(new InetSocketAddress(TUNNEL),2);
        listener.setSoTimeout(45);
    }

    // A first-session responder for the observed X25519 profile.
    // Only an authenticated bootstrap frame may reach this parser.
    byte[] publicObject(byte[] raw) throws Exception {
        require(raw.length==32);
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        out.write(random(32));
        text(out,"");
        text(out,"");
        out.write(0);
        out.write(raw);
        return fars("X25519AsymmetricKey",1,out.toByteArray());
    }
    byte[] exchange(byte[] remote) throws Exception {
        // RFC 8410 SubjectPublicKeyInfo for a *public* X25519 value.
        byte[] encoded=new byte[44];
        ByteBuffer hdr=ByteBuffer.wrap(encoded);
        hdr.putInt(0x302a3005);
        hdr.putInt(0x06032b65);
        hdr.putInt(0x6e032100);
        hdr.put(remote);
        PublicKey client=KeyFactory.getInstance("XDH").generatePublic(new X509EncodedKeySpec(encoded));
        KeyPair pair=KeyPairGenerator.getInstance("XDH").generateKeyPair();
        byte[] pub=pair.getPublic().getEncoded();
        require(pub.length==44 && Arrays.equals(Arrays.copyOf(pub,12),Arrays.copyOf(encoded,12)));
        KeyAgreement agreement=KeyAgreement.getInstance("XDH");
        agreement.init(pair.getPrivate());
        agreement.doPhase(client,true);
        shared=agreement.generateSecret();
        require(shared.length==32 && !MessageDigest.isEqual(shared,new byte[32]));
        return publicObject(Arrays.copyOfRange(pub,12,44));
    }
    byte[] respondParams(ByteBuffer params) throws Exception {
        stage="DHE header";
        read(params,32);
        blob(params,0); // This profile has no separate signature.
        read(params,32);
        blob(params,0);
        stage="X25519 parameters";
        ByteBuffer curve=object(params,"X25519Params");
        read(curve,32);
        blob(curve,128);
        blob(curve,256);
        require(!curve.hasRemaining());
        stage="Key parameters";
        byte[] salt=blob(params,128);
        require(size(params)==32);
        byte[] digest=blob(params,32);
        require(equalsText(digest,"SHA2-512") || equalsText(digest,"SHA512") || equalsText(digest,"SHA-512"));
        require(size(params)==1);
        sessionId=read(params,32);
        require(!MessageDigest.isEqual(sessionId,selector));
        blob(params,128);
        blob(params,256);
        stage="Public key object";
        int split=params.position();
        ByteBuffer pub=object(params,"X25519AsymmetricKey");
        require(!params.hasRemaining());
        read(pub,32);
        blob(pub,128);
        blob(pub,256);
        require(pub.get()==0);
        byte[] remote=read(pub,32);
        require(!pub.hasRemaining());
        stage="X25519 provider";
        byte[] response=exchange(remote);
        MessageDigest sha=MessageDigest.getInstance("SHA-512");
        sha.update(shared);
        wipe(shared);
        shared=null;
        ByteArrayOutputStream tmp=new ByteArrayOutputStream();
        blob(tmp,salt);
        sha.update(tmp.toByteArray());
        sha.update(params.array(),split,params.limit()-split);
        byte[] full=sha.digest(response);
        sessionKey=Arrays.copyOf(full,32);
        wipe(full);
        ByteArrayOutputStream answer=new ByteArrayOutputStream();
        answer.write(params.array(),0,split);
        answer.write(response);
        return fars("DHEKeyExchange::DHEParams",1,answer.toByteArray());
    }
    byte[] clientHello(byte[] plain) throws Exception {
        stage="ClientHello header";
        ByteBuffer in=unwrap(plain);
        ByteBuffer data=object(in,"ClientHelloPacket");
        require(!in.hasRemaining());
        hello++;
        stage="PC name";
        byte[] from=blob(data,96);
        require(from.length>0 && !equalsText(from,hostName));
        stage="Saved PC identity";
        require(correctPC(from));
        if (peerName!=null) require(Arrays.equals(from,peerName));
        peerName=from;
        stage="Cipher suite";
        byte[] suite=blob(data,96);
        require(equalsText(suite,"ECDHE_ECDSA_AES-256-GCM_SHA2-512")
             || equalsText(suite,"AECDHE_ECDSA_AES-256-GCM_SHA2-512")
             || equalsText(suite,"ECDHE_RSA_AES-256-GCM_SHA2-512"));
        stage="DHE object";
        ByteBuffer params=object(data,"DHEKeyExchange::DHEParams");
        require(!data.hasRemaining());
        byte[] response=respondParams(params);
        stage="ServerHello";
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        text(out,hostName);
        guid=random(16);
        nextRx=0; nextTx=0;
        out.write(guid);
        DataOutputStream seq=new DataOutputStream(out);
        seq.writeLong(0L);
        seq.writeLong(0L);
        blob(out,suite);
        out.write(response);
        return seal(fars("ServerHelloPacket",1,out.toByteArray()),71);
    }
    void checkPromote(byte[] plain) throws Exception {
        ByteBuffer in=unwrap(plain);
        ByteBuffer data=object(in,"PromoteConnectionPacket");
        require(!in.hasRemaining() && Arrays.equals(blob(data,96),peerName) && !data.hasRemaining());
        promote++;
    }
    void fill(InputStream in, byte[] buf, int offset, long deadline) throws Exception {
        int pos=offset;
        while (pos<buf.length) {
            require(running() && elapsed()<deadline);
            int n=in.read(buf,pos,buf.length-pos);
            require(n>0);
            pos+=n;
        }
    }
    byte[] nextFrame(InputStream in, byte[] id, byte[] aes) throws Exception {
        long end=elapsed()+3200L;
        byte[] prefix=new byte[36];
        fill(in,prefix,0,end);
        int len=ByteBuffer.wrap(prefix).getInt(32);
        require(len>=38 && len<MAX-36);
        byte[] wire=Arrays.copyOf(prefix,len+36);
        fill(in,wire,36,end);
        byte[] plain=open(wire,id,aes);
        if (!distinct(wire)) {
            wipe(plain);
            throw new IOException();
        }
        return plain;
    }
    // Post-promotion session. Every connection uses a new GUID and two sequence
    // numbers. The first transmitted number in either direction is zero.
    static final String DEVICE="DeviceDataPacket", BEAT="HeartbeatPacket";
    static final String CLIENT_CONNECT="ClientDeviceConnectPacket";
    static final String SERVER_CONNECT="ServerDeviceConnectPacket";
    static final String SETTINGS="SettingsPacket";
    byte[] guid, pin, lastLayout;
    long nextRx, nextTx, onlineSince=-1, bestSeconds, waitStart;
    long confirmedSince=-1, bestConfirmed, lastTraffic=-1;
    int retries, registeredOnce;
    long lastBeat=-1, lastSettings=-1, lastReply=-1;
    int clientDevice, serverDevice, settingsRx, settingsTx, heartbeatRx, heartbeatTx;
    int ignored, resumed, losses, confirmed, skipped, conflicts, attempts;
    int phase, row, wireFlags=-1, wireSize, firstPart, parts, capacity, used, innerKind;
    String layout="Waiting for PC layout", lastEvent="None";
    byte[] nested;

    byte[] fingerprint(byte[] name) throws Exception {
        MessageDigest d=MessageDigest.getInstance("SHA-256");
        d.update(selector);
        d.update(targetPC.getBytes("US-ASCII"));
        return d.digest(name);
    }
    boolean correctPC(byte[] name) throws Exception {
        return pin==null || MessageDigest.isEqual(pin,fingerprint(name));
    }
    void rememberPC() throws Exception {
        if (pin==null) {
            pin=fingerprint(peerName);
            owner.remember(pin);
        }
    }
    byte[] sessionFrame(byte[] msg,int pad) throws Exception {
        require(guid!=null && guid.length==16 && nextTx>=0 && nextTx<Long.MAX_VALUE);
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        out.write(guid);
        new DataOutputStream(out).writeLong(nextTx);
        out.write(msg);
        return encrypt(out.toByteArray(),pad,sessionId,sessionKey,1);
    }
    void transmit(OutputStream out,byte[] msg,int pad) throws Exception {
        byte[] frame=sessionFrame(msg,pad);
        require(running());
        out.write(frame);
        out.flush();
        nextTx=nextTx+1L;
    }
    ByteBuffer sessionBody(byte[] data) throws Exception {
        stage="Session header";
        require(data.length>=26);
        wireFlags=data[1]&255;
        require(wireFlags==1);
        ByteBuffer in=ByteBuffer.wrap(data);
        read(in,2+(data[0]&255));
        stage="Session ID";
        require(MessageDigest.isEqual(guid,read(in,16)));
        stage="Session sequence";
        long seq=in.getLong();
        require(seq==nextRx && nextRx>=0 && nextRx<Long.MAX_VALUE);
        nextRx=nextRx+1L;
        return in;
    }
    void writeIdentity(ByteArrayOutputStream out) throws Exception {
        out.write(identity);
        new DataOutputStream(out).writeInt(2);
    }
    void expectPC(ByteBuffer in) throws Exception {
        require(MessageDigest.isEqual(read(in,8),identity) && in.getInt()==0);
    }
    // The worker owns network state. Android shares only atomic controls.
    // 0 unavailable, 1 ready, 2 one-shot, 3 awaiting motion, 4 observed,
    // 5 sending a PC reply, 6 local return in progress, 7 Bluetooth arrival.
    static final String EDGE="InitiateFlowPacket";
    static final String CURRENT="SetCurrentHostPacket";
    AtomicInteger handoff=new AtomicInteger();
    AtomicInteger route=new AtomicInteger();
    AtomicBoolean automatic=new AtomicBoolean();
    AtomicBoolean offerKeyboard=new AtomicBoolean();
    int btArrivals;
    int edgeRx, edgeAck, edgeBlocked, edgeInvalid, arrived, noMotion;
    int flowOn, ctrl, linked, targetKeyboard=-1, pcPosition;
    int peerEnabled, tabletEnabled, globalIgnored, unknownDevice;
    long armSince=-1, ackAt=-1, lastSwitch=-1;
    String handoffInfo="Waiting for a confirmed layout";
    String edgeHint="", ignoredType="None";
    byte[] confirmedOrientation;
    // Label only recognised headers. Never turn arbitrary peer bytes into a string.
    String diagnosticType(byte[] type) throws Exception {
        if(equalsText(type,"GlobalDataPacket")) return "GlobalDataPacket";
        if(equalsText(type,CURRENT)) return "SetCurrentHostPacket";
        if(equalsText(type,"DeviceDisconnectPacket")) return "Device disconnect";
        if(equalsText(type,"HostStatusPacket")) return "Host status";
        if(equalsText(type,"HeartbeatPacket")) return "HeartbeatPacket";
        return "Unknown";
    }
    String orientationLabel(byte[] value) throws Exception {
        if(equalsText(value,"horizontal")) return "Horizontal";
        if(equalsText(value,"vertical")) return "Vertical";
        if(equalsText(value,"left-top")) return "Top left";
        if(equalsText(value,"right-top")) return "Top right";
        if(equalsText(value,"left-bottom")) return "Bottom left";
        if(equalsText(value,"right-bottom")) return "Bottom right";
        return "Custom";
    }
    boolean maySwitch() {
        return phase==3 && pin!=null && flowOn==1 && peerEnabled==1 && tabletEnabled==1
                && (linked==0 || targetKeyboard==-1 || targetKeyboard==2) && !stop.get();
    }
    void disarm(String reason) {
        route.set(0);
        handoff.set(0);
        armSince=-1;
        ackAt=-1;
        handoffInfo=reason;
    }
    void readyForEdge() {
        if(!maySwitch()) {
            if(phase!=3) disarm("Waiting for PC 1 to list this tablet");
            else if(flowOn==0) disarm("Flow is off in Options+");
            else if(peerEnabled!=1 || tabletEnabled!=1) disarm("Check that both screens are enabled in Options+");
            else disarm("Linked keyboard points to another channel. Check Link Keyboard.");
        } else {
            // Only adjacent, unambiguous screens have a local return edge.
            int side=0;
            if(confirmedOrientation!=null && (pcPosition==row-1 || pcPosition==row+1)) {
                if(Arrays.equals(confirmedOrientation,"horizontal".getBytes())) side=pcPosition<row?1:2;
                if(Arrays.equals(confirmedOrientation,"vertical".getBytes())) side=pcPosition<row?3:4;
            }
            route.set(side==0?0:side+ctrl*8);
            if(handoff.compareAndSet(0,1)) {
                handoffInfo=automatic.get()?"Automatic switching ready":"Tap Arm, then cross from PC 1 towards this tablet";
            }
        }
    }
    void edgeTick() {
        int value=handoff.get();
        if(value==0) return;
        long now=elapsed();
        if(stop.get()) {
            disarm("Disconnected");
            return;
        }
        if(value==1 && armSince>=0) {
            armSince=-1;
            handoffInfo="Handoff cancelled";
            update();
        } else if(value==2) {
            if(armSince<0) {
                armSince=now;
                handoffInfo=ctrl==1?"Armed. Hold Ctrl and cross the shared edge":"Armed. Cross the shared edge from PC 1";
                update();
            } else if(now-armSince>=60000L && handoff.compareAndSet(2,1)) {
                armSince=-1;
                handoffInfo="Arm expired. Tap Arm to retry.";
                update();
            }
        } else if(value==4 && handoff.compareAndSet(4,1)) {
            arrived++;
            ackAt=-1;
            handoffInfo="MX Master 4 motion detected in Flow Probe";
            update();
        } else if(value==7 && handoff.compareAndSet(7,1)) {
            btArrivals++;
            ackAt=-1;
            handoffInfo="Mouse verified on tablet channel 3";
            update();
        } else if(value==3 && now-ackAt>=20000L && handoff.compareAndSet(3,1)) {
            noMotion++;
            ackAt=-1;
            handoffInfo="Reply sent. Mouse movement in this app was not confirmed.";
            update();
        }
    }
    void edgePacket(ByteBuffer data,OutputStream out) throws Exception {
        edgeRx++;
        edgeTick();
        if(data.remaining()!=8) {
            edgeInvalid++;
            handoffInfo="Unexpected crossing size. No reply.";
            update();
            return;
        }
        int edge=data.getInt();
        int positionBits=data.getInt();
        // The second field is a big-endian IEEE 754 fraction. Accept only
        // positive, normal values inside the edge, never zero/control markers.
        if(edge<0 || edge>3 || positionBits<0x00800000 || positionBits>=0x3f800000) {
            edgeInvalid++;
            handoffInfo="Unsupported edge or corner. Try the middle of the edge.";
            update();
            return;
        }
        long now=elapsed();
        boolean auto=automatic.get() && handoff.get()==1;
        if(!maySwitch() || !running() || (!auto && (armSince<0 || now-armSince>=60000L)) ||
                (lastSwitch>=0 && now-lastSwitch<(auto?3000L:10000L)) || !handoff.compareAndSet(auto?1:2,5)) {
            edgeBlocked++;
            if(handoff.get()==1) handoffInfo=auto?"Recent crossing. Wait 3 seconds.":"Crossing seen. Tap Arm before crossing again.";
            if(handoff.get()==2) handoffInfo="Recent crossing. Wait 10 seconds and try again.";
            update();
            return;
        }
        armSince=-1;
        lastSwitch=now;
        stage="Replying to PC 1";
        // Fixed tablet channel 3 (wire index 2), never a channel from a packet.
        sendDevice(out,CURRENT,new byte[]{0,0,0,2});
        edgeAck++;
        ackAt=elapsed();
        handoff.compareAndSet(5,3);
        lastEvent="PC 1 crossing accepted";
        handoffInfo="Reply sent. Move the MX Master 4 over this app.";
        stage=status();
        update();
    }
    String edgeLine() {
        String timer="";
        if(handoff.get()==2 && armSince>=0) timer="  "+(60-(elapsed()-armSince)/1000L)+" s";
        return handoffInfo+timer+"\nEdge="+edgeRx+"  Reply="+edgeAck+"  Motion="+arrived
            +"  No motion="+noMotion+"  Blocked="+edgeBlocked+"  Invalid="+edgeInvalid+"  BLE arrival="+btArrivals;
    }

    void sendDevice(OutputStream out,String type,byte[] content) throws Exception {
        boolean connect=SERVER_CONNECT.equals(type);
        boolean switching=CURRENT.equals(type);
        require(connect || SETTINGS.equals(type) || switching);
        if(switching) {
            require(maySwitch() && handoff.get()==5 && content.length==4);
            require(ByteBuffer.wrap(content).getInt()==2);
        }
        byte[] interior=fars(type,1,content);
        byte[] wire=seal(interior,switching?5:(connect?81:84));
        wipe(interior);
        ByteArrayOutputStream payload=new ByteArrayOutputStream();
        writeIdentity(payload);
        size(payload,1);
        size(payload,1);
        payload.write(2); // network byte order
        size(payload,wire.length+84);
        size(payload,0);
        size(payload,wire.length);
        text(payload,"DefaultAllocator");
        payload.write(wire);
        // The buffer may have spare capacity. Never copy another host's unused bytes.
        payload.write(new byte[84]);
        transmit(out,fars(DEVICE,1,payload.toByteArray()),switching?2:(connect?9:26));
    }
    void deviceConnect(ByteBuffer data,OutputStream out) throws Exception {
        stage="PC device identity";
        require(phase==0);
        expectPC(data);
        byte[] name=blob(data,96);
        require(!data.hasRemaining() && Arrays.equals(name,peerName) && correctPC(name));
        clientDevice++;
        ByteArrayOutputStream replyBody=new ByteArrayOutputStream();
        writeIdentity(replyBody);
        text(replyBody,hostName);
        stage="Sending tablet registration";
        sendDevice(out,SERVER_CONNECT,replyBody.toByteArray());
        serverDevice++;
        phase=1;
        stage="Registration sent. Waiting for layout";
        lastEvent="Device connected";
        update();
    }
    // Only the tablet row may be completed. Never change PC rows, replace
    // an assigned keyboard channel, or enable Keyboard Link on the user's PC.
    byte[] followLayout(ByteBuffer data) throws Exception {
        stage="Layout sender";
        expectPC(data);
        stage="Layout header";
        int revision=data.getInt();
        byte[] orientation=blob(data,48);
        require(orientation.length>0);
        byte[] options=read(data,14);
        for(int j=0;j<6;j++) require(options[j]==0 || options[j]==1);
        ByteArrayOutputStream next=new ByteArrayOutputStream();
        writeIdentity(next);
        DataOutputStream fields=new DataOutputStream(next);
        // The PC advances its own revision independently. Never wrap the counter.
        fields.writeInt(revision);
        blob(next,orientation);
        next.write(options);
        int mask=0;
        int position=0;
        boolean matches=false;
        boolean occupied=false;
        boolean removed=false;
        boolean pcRow=false;
        int pcIndex=0, pcActive=0, tabletActive=0, keyboardTarget=-1;
        int keyOffset=-1;
        boolean compatibleKeys=true;
        for (int n=0;n<3;n++) {
            stage="Layout row "+(n+1);
            int channel=data.getInt();
            int keyboard=data.getInt();
            byte[] name=blob(data,128);
            int enabled=data.get()&255;
            require(channel>=0 && channel<=2 && (mask & (1<<channel))==0);
            require(enabled<=1);
            mask=mask | (1<<channel);
            if(equalsText(name,"--remove-from-flow")) removed=true;
            if(channel==0) {
                pcRow=Arrays.equals(name,peerName);
                pcIndex=n+1;
                pcActive=enabled;
            }
            if(channel!=2 && equalsText(name,hostName)) occupied=true;
            if(channel!=2 && keyboard!=-1 && keyboard!=channel) compatibleKeys=false;
            if(channel==2) {
                position=n+1;
                tabletActive=enabled;
                keyboardTarget=keyboard;
                matches=equalsText(name,hostName);
                if(!matches && name.length!=0) occupied=true;
                if(!matches && name.length==0) {
                    name=hostName.getBytes("UTF-8");
                    enabled=1;
                }
            }
            fields.writeInt(channel);
            if(channel==2) keyOffset=next.size();
            fields.writeInt(keyboard);
            blob(next,name);
            fields.writeByte(enabled);
        }
        require(mask==7 && !data.hasRemaining());
        settingsRx++;
        if (removed || occupied || !pcRow || revision==-1) {
            conflicts++;
            finishStreak();
            disarm("Layout conflict. Handoff disabled.");
            phase=1;
            if(removed) layout="Removal requested. No layout sent";
            else if(occupied) layout="Channel conflict. Check channel 3 in Options+";
            else if(!pcRow) layout="PC identity differs. No layout sent";
            else layout="Layout revision unavailable";
            return null;
        }
        if(revIsOld(revision)) {
            skipped++;
            return null;
        }
        if(handoff.get()==2 && (!Arrays.equals(confirmedOrientation,orientation) || row!=position || ctrl!=options[1] || flowOn!=options[0] || linked!=options[5] ||
                targetKeyboard!=keyboardTarget || pcPosition!=pcIndex || tabletEnabled!=tabletActive)) {
            disarm("Layout changed. Tap Arm again.");
        }
        confirmedOrientation=orientation;
        row=position;
        pcPosition=pcIndex;
        peerEnabled=pcActive;
        tabletEnabled=tabletActive;
        targetKeyboard=keyboardTarget;
        flowOn=options[0];ctrl=options[1];linked=options[5];
        layout=orientationLabel(orientation)+" / PC position "+pcPosition+" / tablet position "+row;
        edgeHint=(ctrl==1?"Hold Ctrl + edge":"Move to edge")
            +(linked==0?" / Keyboard link off":targetKeyboard==2?" / Keyboard 3 mapped":
                targetKeyboard!=-1 || !compatibleKeys?" / Keyboard mapping conflict":" / Keyboard unmapped");
        edgeHint=edgeHint+" / Enabled="+flowOn+","+peerEnabled+","+tabletEnabled;
        if(matches) {
            confirmed++;
            phase=3;
            if(confirmedSince<0) confirmedSince=elapsed();
        } else {
            if(phase==3) endConfirmation();
            phase=2;
            layout=layout+" (proposed)";
        }
        rememberPC();
        readyForEdge();
        long rev=Integer.toUnsignedLong(revision);
        byte[] proposed=next.toByteArray();
        // In this layout the tablet is slot 2 on the wire. The main thread
        // permits a proposal only after reading channel 3 from its keyboard.
        // Leave targetKeyboard untouched until Windows sends its own mapping.
        boolean offer=offerKeyboard.get() && linked==1 && keyboardTarget==-1 &&
                compatibleKeys && flowOn==1 && pcActive==1 && (!matches || tabletActive==1);
        if(offer) ByteBuffer.wrap(proposed).putInt(keyOffset,2);
        MessageDigest sha=MessageDigest.getInstance("SHA-256");
        sha.update(proposed,16,proposed.length-16);
        byte[] token=sha.digest();
        boolean alreadySeen=rev<=lastSettings || Arrays.equals(lastLayout,token);
        lastSettings=rev;
        if(offer && Arrays.equals(lastLayout,token))
            edgeHint=edgeHint+" / Keyboard 3 requested";
        if(alreadySeen || (lastReply>=0 && elapsed()-lastReply<600L)) {
            skipped++;
            wipe(proposed);
            return null;
        }
        // One acknowledgement per changed layout. Never re-ack a counter-only echo.
        lastLayout=token;
        lastReply=elapsed();
        if(offer) edgeHint=edgeHint+" / Keyboard 3 requested";
        ByteBuffer.wrap(proposed).putInt(12,revision+1);
        return proposed;
    }
    boolean revIsOld(int revision) {
        return Integer.toUnsignedLong(revision)<lastSettings;
    }
    void settings(ByteBuffer data,OutputStream out) throws Exception {
        stage="Settings";
        require(phase>=1);
        byte[] proposed=followLayout(data);
        if(proposed!=null) {
            stage="Sending layout reply";
            sendDevice(out,SETTINGS,proposed);
            wipe(proposed);
            settingsTx++;
        }
        if (phase>=2 && onlineSince<0) {
            onlineSince=elapsed();
            if(losses>0 && registeredOnce==0) resumed++;
            registeredOnce=1;
            attempts=0;
        }
        lastEvent="Settings received";
        stage=status();
        update();
    }
    void innerPacket(ByteBuffer envelope,OutputStream out) throws Exception {
        stage="Device header";
        expectPC(envelope);
        firstPart=size(envelope);
        parts=size(envelope);
        if(firstPart!=1 || parts!=1) {
            ignoredType="Multipart";
            ignored++;
            return; // External file and clipboard streams are never assembled.
        }
        stage="Device buffer";
        require((envelope.get()&255)==2);
        capacity=size(envelope);
        int offset=size(envelope);
        used=size(envelope);
        byte[] allocator=blob(envelope,48);
        require(equalsText(allocator,"DefaultAllocator"));
        require(offset==0 && used>=74 && used<=capacity && capacity==envelope.remaining());
        byte[] frame=read(envelope,used);
        stage="Device authentication";
        nested=open(frame,selector,key);
        stage="Device message";
        ByteBuffer in=unwrap(nested);
        byte[] name=className(in);
        if (equalsText(name,EDGE)) {
            innerKind=4;
            if(in.remaining()<3 || in.getShort()!=1) {
                edgeInvalid++;
                handoffInfo="Unsupported crossing version";
            } else {
                int declared=size(in);
                if(declared!=in.remaining()) {
                    edgeInvalid++;
                    handoffInfo="Unexpected crossing length";
                } else edgePacket(in,out);
            }
        } else if (equalsText(name,CLIENT_CONNECT) || equalsText(name,SETTINGS)) {
            ByteBuffer contents=body(in,1);
            require(!in.hasRemaining());
            if (equalsText(name,CLIENT_CONNECT)) {
                innerKind=1;
                deviceConnect(contents,out);
            } else {
                innerKind=2;
                settings(contents,out);
            }
            wipe(contents.array());
        } else {
            innerKind=3;
            ignoredType=diagnosticType(name);
            unknownDevice++;
            ignored++;
        }
        wipe(nested);
        nested=null;
    }
    void heartbeat(ByteBuffer data,OutputStream out) throws Exception {
        stage="Heartbeat";
        int n=data.remaining();
        require(n==16 || n==1);
        heartbeatRx++;
        long now=elapsed();
        if(lastBeat>=0 && now-lastBeat<800L) {
            skipped++;
            return;
        }
        ByteBuffer replyBody=ByteBuffer.allocate(n);
        if(n==16) {
            data.getLong();
            replyBody.putLong(data.getLong());
            replyBody.putLong(System.currentTimeMillis()/1000L);
        } else replyBody.put(data.get());
        transmit(out,fars(BEAT,1,replyBody.array()),33);
        heartbeatTx++;
        lastBeat=now;
        lastEvent="Heartbeat acknowledged";
    }
    void process(byte[] data,OutputStream out) throws Exception {
        wireSize=data.length;
        ByteBuffer in=sessionBody(data);
        stage="Session packet";
        lastTraffic=elapsed();
        byte[] type=className(in);
        if(equalsText(type,DEVICE) || equalsText(type,BEAT)) {
            ByteBuffer content=body(in,1);
            require(!in.hasRemaining());
            if(equalsText(type,BEAT)) heartbeat(content,out);
            else innerPacket(content,out);
            wipe(content.array());
        } else {
            // Never process global payloads or claim clipboard ownership.
            ignoredType=diagnosticType(type);
            if(equalsText(type,"GlobalDataPacket")) globalIgnored++;
            ignored++;
        }
        stage=status();
    }
    String status() {
        if(phase==3) return "PC layout includes this tablet";
        if(phase==2) return "Layout proposed. Waiting for PC confirmation";
        if(phase==1 && conflicts>0) return "Waiting for a compatible layout";
        if(phase==1) return "Registration sent. Waiting for PC settings";
        return "Waiting for PC registration";
    }
    long secondsOnline() {
        if(onlineSince<0) return 0L;
        return (elapsed()-onlineSince)/1000L;
    }
    long confirmedTime() {
        if(confirmedSince<0 || lastTraffic<confirmedSince) return 0L;
        // Count only through the latest verified peer frame. An idle connection
        // alone cannot pass the stability check.
        return (lastTraffic-confirmedSince)/1000L;
    }
    void endConfirmation() {
        long before=confirmedTime();
        if(before>bestConfirmed) bestConfirmed=before;
        confirmedSince=-1;
    }
    void finishStreak() {
        if(secondsOnline()>bestSeconds) bestSeconds=secondsOnline();
        onlineSince=-1;
        endConfirmation();
    }
    // A short poll interval allows disconnect while idle. A partial read keeps its
    // original deadline instead of starting a new frame on timeout.
    int poll(InputStream in,byte[] data,int pos) throws Exception {
        try {
            return in.read(data,pos,data.length-pos);
        } catch(Exception stalled) {
            if(stalled instanceof SocketTimeoutException) return 0;
            throw stalled;
        }
    }
    void maintain(InputStream in,OutputStream out) throws Exception {
        byte[] frame=new byte[36];
        int pos=0;
        long limit=elapsed()+65000L;
        long window=elapsed();
        int frames=0;
        while(running()) {
            edgeTick();
            if(elapsed()>limit) throw new SocketTimeoutException();
            if(elapsed()-lastReport>=5000L) update();
            int count=poll(in,frame,pos);
            if(count==0) continue;
            if(count<0) throw new EOFException();
            if(pos==0) limit=elapsed()+5500L;
            pos+=count;
            if(pos!=frame.length) continue;
            if(pos==36) {
                int n=ByteBuffer.wrap(frame).getInt(32);
                stage="Session frame length";
                require(n>=38 && n<MAX-36);
                frame=Arrays.copyOf(frame,n+36);
                continue;
            }
            if(elapsed()-window>1000L) {
                frames=0;
                window=elapsed();
            }
            frames++;
            require(frames<=96);
            stage="Session authentication";
            working=open(frame,sessionId,sessionKey);
            process(working,out);
            wipe(working);
            working=null;
            frame=new byte[36];
            pos=0;
            limit=elapsed()+65000L;
        }
    }

    byte[] working;
    void handshake(InputStream in, OutputStream out) throws Exception {
        stage="ClientHello frame";
        working=nextFrame(in,selector,key);
        byte[] response=clientHello(working);
        wipe(working);
        require(running());
        out.write(response);
        out.flush();
        reply++;
        stage="Awaiting Promote";
        update();
        working=nextFrame(in,selector,key);
        stage="Promote format";
        checkPromote(working);
        wipe(working);
        stage="First session frame";
        update();
        working=nextFrame(in,sessionId,sessionKey);
        session++;
        process(working,out);
        wipe(working);
        working=null;
        update();
    }
    void clearExchange() {
        disarm("Handoff paused until the PC confirms the layout.");
        lastSwitch=-1;
        edgeHint="";
        confirmedOrientation=null;
        wipe(working);
        wipe(nested);
        wipe(guid);
        wipe(lastLayout);
        nested=null;
        guid=null;
        lastLayout=null;
        nextRx=0;
        nextTx=0;
        lastReply=-1;
        lastBeat=-1;
        lastSettings=-1;
        phase=0;
        registeredOnce=0;
        lastTraffic=-1;
        onlineSince=-1;
        confirmedSince=-1;
        wipe(shared);
        wipe(sessionKey);
        wipe(sessionId);
        working=null;
        shared=null;
        sessionKey=null;
        sessionId=null;
    }
    void close(Closeable c) {
        try { if (c!=null) c.close(); } catch (Exception ignored) {}
    }
    Socket take() throws Exception {
        try { return listener.accept(); }
        catch (Exception e) {
            if (e instanceof SocketTimeoutException) return null;
            throw e;
        }
    }
    void lost(Exception problem) {
        if(stop.get()) return;
        issue++;
        if(phase>=2) losses++;
        issueAt=stage;
        if(problem instanceof SocketTimeoutException) issueAt=stage+" (timeout)";
        else if(problem instanceof EOFException) issueAt=stage+" (PC closed)";
        else if(problem instanceof BadPaddingException) issueAt=stage+" (tag)";
        else if(problem instanceof NoSuchAlgorithmException) issueAt=stage+" (unavailable)";
        else if(problem instanceof SocketException) issueAt=stage+" (connection lost)";
        lastEvent="Waiting to reconnect";
    }
    void accept() throws Exception {
        stream=take();
        if (stream==null) return;
        if (allowed(stream.getInetAddress()) && running()
                && (pin!=null || (lastInit>=0 && elapsed()-lastInit<20000L))) {
            tcp++;
            attempts++;
            try {
                stream.setSoTimeout(2800);
                stream.setTcpNoDelay(true);
                handshake(stream.getInputStream(),stream.getOutputStream());
                stream.setSoTimeout(500);
                maintain(stream.getInputStream(),stream.getOutputStream());
            } catch(Exception failure) {
                lost(failure);
            }
            finishStreak();
            if(phase>=1) waitStart=elapsed();
            clearExchange();
            if(!stop.get()) stage="Waiting for PC 1 to reconnect. Open Flow search if needed.";
        }
        close(stream);
        stream=null;
    }
    String counts(String description) {
        long best=bestSeconds;
        if(secondsOnline()>best) best=secondsOnline();
        long verifiedBest=bestConfirmed;
        if(confirmedTime()>verifiedBest) verifiedBest=confirmedTime();
        String goal="Confirmed "+verifiedBest+" / 1800 s";
        if(verifiedBest>=1800L) goal="30 min confirmed on one connection";
        return description+"\n"+edgeLine()+"\n"+layout+"\n"+edgeHint+"\n"+goal
            +"\nCurrent="+secondsOnline()+" s   Longest="+best+" s   Recovered="+resumed
            +"\nClientDevice="+clientDevice+"  ServerDevice="+serverDevice
            +"  Settings in="+settingsRx+"  out="+settingsTx+"  Listed="+confirmed
            +"\nHeartbeat in="+heartbeatRx+"  out="+heartbeatTx+"  Conflicts="+conflicts
            +"  Skipped="+skipped+"  Ignored="+ignored
            +"\nGlobal ignored="+globalIgnored+"  Other device="+unknownDevice
            +"\nIgnored type="+ignoredType
            +"\nTCP="+tcp+"  ClientHello="+hello+"  ServerHello="+reply
            +"  Promote="+promote+"  Session="+session
            +"\nUDP="+udp+"  verified="+valid+"  rejected="+rejected
            +"  Initiate="+init+"  Beacon="+beacon+"  Ping="+ping
            +"\nSent 59870="+sentMain+"  59871="+sentDirect
            +"  TCP issues="+issue+"  Drops="+losses+"  Rebinds="+retries
            +(issue==0?"":"\nLast issue = "+issueAt)
            +"\nFrame="+wireSize+"  flags="+wireFlags+"  part="+firstPart+"/"+parts
            +"  bytes="+used+"/"+capacity+"  kind="+innerKind
            +"\n"+lastEvent;
    }
    void update() {
        lastReport=elapsed();
        String title=stage;
        if(phase==0 && stream==null && pin==null) {
            long left=180-(elapsed()-waitStart)/1000L;
            if(left>0) title=title+"   "+left+" s left";
        }
        owner.report(counts(title),0);
    }
    void openPorts() throws Exception {
        lastInit=-1;
        lastPing=-1;
        require(hostName.matches("[a-zA-Z0-9][a-zA-Z0-9-]{0,23}"));
        require(key.length==32 && selector.length==32 && identity.length==8);
        peer=InetAddress.getByName(targetPC);
        require(allowed(peer));
        stage="Binding UDP 59870";
        main=new DatagramSocket(MAIN);
        main.setBroadcast(false);
        main.setSoTimeout(60);
        stage="Binding UDP 59871";
        direct=new DatagramSocket(DIRECT);
        direct.setBroadcast(false);
        direct.setSoTimeout(45);
        if(pin!=null) {
            stage="Binding TCP 59869";
            startListener();
        }
        stage="Listening. Switch to channel 1 and open Flow on PC 1.";
        if(retries>0) stage="Listening again. Reopen Flow search on PC 1 if needed.";
        update();
    }
    void releasePorts() {
        close(stream);
        close(listener);
        close(main);
        close(direct);
        stream=null;
        listener=null;
        main=null;
        direct=null;
    }
    // The remembered PC may have stopped searching while Android was away.
    // Advertise the existing tablet identity directly to that peer only.
    long nextOffer;
    void offer() throws Exception {
        if(pin==null || !running() || stream!=null || phase!=0 || elapsed()<nextOffer) return;
        nextOffer=elapsed()+30000L;
        if(lastInit>=0 && elapsed()-lastInit<10000L) return;
        announce(BEACON,MAIN,0);
        announce(PING,DIRECT,0);
    }
    void pause(int quarters) throws InterruptedException {
        for(int n=0;n<quarters && running();n++) Thread.sleep(250L);
    }
    void cycle() throws Exception {
        openPorts();
        while (running()) {
            if(attempts>=5) {
                if(pin==null) return;
                stage="Connection paused. Retrying saved PC in 30 seconds.";
                update();
                pause(120);
                attempts=0;
                stage="Waiting for the saved PC";
                continue;
            }
            offer();
            int before=sentMain+sentDirect+tcp;
            receive(main,MAIN);
            if (!running()) break;
            receive(direct,DIRECT);
            if (listener!=null && running()) accept();
            if (running() && (elapsed()-lastReport>5000L || before!=sentMain+sentDirect+tcp)) update();
        }
    }
    void loop() throws Exception {
        start=System.nanoTime();
        pin=owner.pin();
        require(pin==null || pin.length==32);
        while(running()) {
            try {
                cycle();
                return;
            } catch(Exception network) {
                if(!running()) return;
                if(!(network instanceof SocketException) || network instanceof BindException ||
                        pin==null) throw network;
                releasePorts();
                retries++;
                stage="Network interrupted. Reopening local ports";
                update();
                pause(retries<6?retries*6:120);
            }
        }
    }
    String probe() {
        String result="Disconnected";
        try {
            loop();
            if (stop.get()) result="Disconnected by tablet";
            else if (attempts>=5) result="Connection paused after 5 attempts";
            else result="Search expired. Return to channel 3 to retry.";
        } catch(Exception problem) {
            result="Interrupted at "+stage;
            if (problem instanceof BindException) result=result+". Close other Flow listeners.";
        }
        releasePorts();
        finishStreak();
        clearExchange();
        wipe(key);
        key=null;
        return counts(result);
    }
}
