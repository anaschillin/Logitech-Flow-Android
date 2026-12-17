# Local-only experimental authentication test. A paired device is the only source
# of device-bound input. No regeneration, advertisement, persistence or key logging.
AW=cls('org.flowprobe.AuthWorker')
TIMEOUT=cls('org.flowprobe.AuthTimeout')
MD=cls('java.security.MessageDigest')
SYS=cls('java.lang.System')
CIPHER=cls('javax.crypto.Cipher')
KEYSPEC=cls('javax.crypto.spec.SecretKeySpec')
GCM=cls('javax.crypto.spec.GCMParameterSpec')
KEY=cls('java.security.Key')
PARAM=cls('java.security.spec.AlgorithmParameterSpec')
BADTAG=cls('javax.crypto.AEADBadTagException')
clazz(AW,OBJ,(RUN,))
clazz(TIMEOUT,OBJ,(RUN,))
SOCK=cls('java.net.DatagramSocket')
PACKET=cls('java.net.DatagramPacket')
INET=cls('java.net.InetAddress')
THREAD=cls('java.lang.Thread')
B64=cls('android.util.Base64')
BUFFER=cls('java.nio.ByteBuffer')
CLOCK=cls('android.os.SystemClock')
awf={n:F(AW,n,t) for n,t in [
    ('pc',STR), ('key',BYTE), ('selector',BYTE), ('identity',BYTE), ('state',PSTATE), ('mode',I), ('stop',ATOMIC),
    ('datagrams',I), ('selected',I), ('authenticated',I), ('rejected',I), ('errors',I),
    ('initiate',I), ('beacon',I), ('ping',I), ('other',I), ('sameMouse',I), ('channel1',I)]}
f['authStage']=F(D,'authStage',I)
f['authFeature']=F(D,'authFeature',I)
f['authInput']=F(D,'authInput',BYTE)
f['authTimer']=F(D,'authTimer',TIMEOUT)
tf=F(TIMEOUT,'session',D)

def wipe(x,reg,tmp):
 return x.const(tmp,0).call('s',ARR,'fill',V,[BYTE,'B'],[reg,tmp])

# Store only the public identity for the verified MX Master 4 model.
x=m(D,'rememberIdentity',V,[BYTE],10);a=8;data=9
x.const(0,0).put(0,a,f['flowIdentity']).length(1,data).const(2,18).cond('ne',1,2,'bad').invoke(BUFFER,'wrap',BUFFER,[BYTE],[data],kind='s',dest=0).const(1,9).invoke(BUFFER,'getShort','S',[I],[0,1],dest=2).const(3,-20414).cond('ne',2,3,'other').const(1,3).invoke(BUFFER,'getInt',I,[I],[0,1],dest=2).const(1,8).invoke(BUFFER,'allocate',BUFFER,[I],[1],kind='s',dest=0).const(1,0x2b042).call('v',BUFFER,'putInt',BUFFER,[I],[0,1]).call('v',BUFFER,'putInt',BUFFER,[I],[0,2]).invoke(BUFFER,'array',BYTE,[],[0],dest=0).put(0,a,f['flowIdentity']).call('v',D,'validateMouse',V,[],[a]).ret().label('other').string(1,'This device does not report the MX Master 4 model ID.').call('v',D,'status',V,[STR],[a,1]).ret().label('bad').string(1,'Unexpected identity response. Tap Reconnect.').call('v',D,'status',V,[STR],[a,1]).ret()

# Public key identifier selection. This method does not handle secret input.
x=m(D,'makeSelector',BYTE,[],9);a=8
x.get(0,a,f['flowIdentity']).invoke(BUFFER,'wrap',BUFFER,[BYTE],[0],kind='s',dest=0).const(1,0).invoke(BUFFER,'getInt',I,[I],[0,1],dest=2).const(1,4).invoke(BUFFER,'getInt',I,[I],[0,1],dest=3).new(1,SB).call('d',SB,'<init>',V,[],[1]).string(4,'Master device key for: ').call('v',SB,'append',SB,[STR],[1,4]).call('v',SB,'append',SB,[I],[1,2]).string(4,':').call('v',SB,'append',SB,[STR],[1,4]).invoke(INT,'toUnsignedString',STR,[I],[3],kind='s',dest=4).call('v',SB,'append',SB,[STR],[1,4]).string(4,'.').call('v',SB,'append',SB,[STR],[1,4]).invoke(SB,'toString',STR,[],[1],dest=1).string(2,'US-ASCII').invoke(STR,'getBytes',BYTE,[STR],[1,2],dest=1).string(2,'SHA-256').invoke(MD,'getInstance',MD,[STR],[2],kind='s',dest=0).invoke(MD,'digest',BYTE,[BYTE],[0,1],dest=0).ret(0,True)

# Windows v0.12 control: the fallback label is 16 bytes long. Both tagged lengths are 33.
# The total preimage size is 8 + (5+16+64) + (5+16+0) = 114 bytes.
# A 32 byte input is represented as 64 lowercase hex bytes, not a Java String.
# The buffer serialization includes its endianness tag, positions, allocator name.
# No raw identifier or resulting AES key is ever written to logs/prefs/files.
x=m(D,'candidateKey',BYTE,[BYTE],13);a=11;secret=12
x.const(0,0).label('try').const(1,114).array(0,1,BYTE).invoke(BUFFER,'wrap',BUFFER,[BYTE],[0],kind='s',dest=2).get(1,a,f['flowIdentity']).call('v',BUFFER,'put',BUFFER,[BYTE],[2,1]).string(1,'DefaultAllocator').string(3,'US-ASCII').invoke(STR,'getBytes',BYTE,[STR],[1,3],dest=3)
for b in (1,-127,1,-127,33):
 x.const(1,b).call('v',BUFFER,'put',BUFFER,['B'],[2,1])
x.call('v',BUFFER,'put',BUFFER,[BYTE],[2,3]).const(4,0).string(5,'0123456789abcdef').string(6,'US-ASCII').invoke(STR,'getBytes',BYTE,[STR],[5,6],dest=5)
x.label('hexloop').const(6,32).cond('ge',4,6,'hexend').aget(6,secret,4).mask(6,6,255).emit('lit',0xe2,7,6,4).aget(7,5,7).call('v',BUFFER,'put',BUFFER,['B'],[2,7]).mask(7,6,15).aget(7,5,7).call('v',BUFFER,'put',BUFFER,['B'],[2,7]).add(4,4,1).go('hexloop').label('hexend')
for b in (1,1,1,1,33):
 x.const(1,b).call('v',BUFFER,'put',BUFFER,['B'],[2,1])
x.call('v',BUFFER,'put',BUFFER,[BYTE],[2,3]).string(1,'SHA-256').invoke(MD,'getInstance',MD,[STR],[1],kind='s',dest=1).invoke(MD,'digest',BYTE,[BYTE],[1,0],dest=2)
wipe(x,0,1).ret(2,True).label('tryend').label('catch').emit('exception',1).zero('eq',0,'null')
wipe(x,0,1).label('null').const(0,0).ret(0,True)
x.tries=[('try','tryend','catch')]

# All incomplete reads are wiped on timeout or disconnect. The worker owns the
# derived key after success and retains it only for its bounded passive scan.
x=m(TIMEOUT,'<init>',V,[D],2,0x10001);x.call('d',OBJ,'<init>',V,[],[0]).put(1,0,tf).ret()
x=m(TIMEOUT,'run',V,[],4);a=3
x.get(0,a,tf).get(1,0,f['authStage']).zero('eq',1,'end').call('v',D,'clearAuth',V,[],[0]).call('v',D,'disconnect',V,[],[0]).string(1,'Mouse read timed out. Wake it and tap Reconnect.').call('v',D,'fail',V,[STR],[0,1]).label('end').ret()
x=m(D,'clearAuth',V,[],7);a=6
x.get(0,a,f['authInput']).zero('eq',0,'cleared')
wipe(x,0,1)
x.label('cleared').const(0,0).put(0,a,f['authInput']).put(0,a,f['authFeature']).get(1,a,f['authStage']).zero('eq',1,'timer').get(2,a,f['state']).zero('eq',2,'timer').put(0,2,pf['authBusy']).label('timer').put(0,a,f['authStage']).get(1,a,f['authTimer']).zero('eq',1,'done').get(2,a,f['state']).get(2,2,pf['handler']).call('v',HAND,'removeCallbacks',V,[RUN],[2,1]).put(0,a,f['authTimer']).label('done').ret()

x=m(D,'checkCrypto',V,[],11);a=10
x.get(0,a,f['ready']).zero('eq',0,'no').get(0,a,f['hosts']).zero('eq',0,'no').get(0,a,f['flowIdentity']).zero('eq',0,'noidentity').get(0,a,f['identityPending']).zero('ne',0,'busy').get(0,a,f['state']).get(1,0,pf['authBusy']).zero('ne',1,'busy').get(1,0,pf['discoveryRunning']).zero('ne',1,'busy').const(1,1).put(1,0,pf['authBusy']).put(1,a,f['authStage']).const(2,32).array(2,2,BYTE).put(2,a,f['authInput']).new(2,TIMEOUT).call('d',TIMEOUT,'<init>',V,[D],[2,a]).put(2,a,f['authTimer']).get(0,0,pf['handler']).emit('wide',3,15000).call('v',HAND,'postDelayed',Z,[RUN,'J'],[0,2,3,4]).const(0,0).const(1,14).const(2,0x21).call('v',D,'send',V,[I,I,I,I],[a,0,1,0,2]).ret().label('busy').msg(a,0,'Another query or test is active; wait for it to finish.').ret().label('noidentity').msg(a,0,'Read peripheral identities first (MX Master 4 only).').ret().label('no').msg(a,0,'Mouse must be connected and ready.').ret()

# Only the two read methods of the resolved feature are used. No write or regeneration.
# All responses are consumed before other handlers and never printed.
x=m(D,'authReply',V,[BYTE],12);a=10;data=11
x.get(0,a,f['authStage']).zero('eq',0,'end').length(1,data).const(2,18).cond('ne',1,2,'end').const(1,0).aget(2,data,1).mask(2,2,255).const(1,1).aget(3,data,1).mask(3,3,255).const(1,1).cond('ne',0,1,'half').zero('ne',2,'end').const(1,14).cond('ne',3,1,'end').const(1,2).aget(4,data,1).mask(4,4,255).zero('eq',4,'unsupported').put(4,a,f['authFeature']).const(1,2).put(1,a,f['authStage']).const(1,14).const(0,0).call('v',D,'send',V,[I,I,I,I],[a,4,1,0,0]).ret().label('half').get(4,a,f['authFeature']).cond('ne',2,4,'end').get(5,a,f['authInput']).zero('eq',5,'end').const(1,2).cond('ne',0,1,'second').const(1,14).cond('ne',3,1,'end').const(1,2).const(2,0).const(3,16).call('s',SYS,'arraycopy',V,[OBJ,I,OBJ,I,I],[data,1,5,2,3]).const(1,3).put(1,a,f['authStage']).const(1,30).const(0,0).call('v',D,'send',V,[I,I,I,I],[a,4,1,0,0]).ret().label('second').const(1,3).cond('ne',0,1,'end').const(1,30).cond('ne',3,1,'end').const(1,2).const(2,16).call('s',SYS,'arraycopy',V,[OBJ,I,OBJ,I,I],[data,1,5,2,2]).call('v',D,'beginAuthScan',V,[BYTE],[a,5]).ret().label('unsupported').call('v',D,'clearAuth',V,[],[a]).string(0,'This mouse did not offer the authentication feature.').call('v',D,'fail',V,[STR],[a,0]).label('end').ret()


# Check the public selector against the capture before enabling either test.
x=m(D,'validateMouse',V,[],7);a=6
x.invoke(D,'makeSelector',BYTE,[],[a],dest=0).string(1,'SHA-256')
x.invoke(MD,'getInstance',MD,[STR],[1],kind='s',dest=2).invoke(MD,'digest',BYTE,[BYTE],[2,0],dest=0)
x.string(1,SAMPLE_ID).const(3,2).invoke(B64,'decode',BYTE,[STR,I],[1,3],kind='s',dest=1)
x.invoke(MD,'isEqual',Z,[BYTE,BYTE],[0,1],kind='s',dest=0).zero('eq',0,'wrong')
x.get(0,a,f['current']).const(1,2).cond('ne',0,1,'channel')
x.string(1,'Ready on channel 3').call('v',D,'status',V,[STR],[a,1]).msg(a,1,'Mouse identity matches the saved samples.').ret()
x.label('channel').string(1,'Put the mouse on tablet channel 3, then tap Reconnect.').go('fail')
x.label('wrong').string(1,'This mouse does not match the saved PC samples.')
x.label('fail').const(0,0).put(0,a,f['flowIdentity']).call('v',D,'status',V,[STR],[a,1]).ret()

# Transfer key ownership to one worker. The raw read is erased before the
# new thread starts. This worker never receives a Bluetooth session handle.
x=m(D,'beginAuthScan',V,[BYTE],12);a=10;secret=11
x.const(0,0).get(2,a,f['state']).label('try')
x.invoke(D,'candidateKey',BYTE,[BYTE],[a,secret],dest=0).zero('eq',0,'failure')
x.invoke(D,'makeSelector',BYTE,[],[a],dest=1).get(3,2,pf['discoveryRunning']).zero('ne',3,'failure')
x.new(3,ATOMIC).call('d',ATOMIC,'<init>',V,[],[3]).put(3,2,pf['stop'])
x.new(4,AW).get(5,a,f['flowIdentity']).call('d',AW,'<init>',V,[PSTATE,BYTE,BYTE,BYTE],[4,2,0,1,5])
x.new(6,THREAD).call('d',THREAD,'<init>',V,[RUN],[6,4]).const(7,1).put(7,2,pf['discoveryRunning'])
x.call('v',D,'clearAuth',V,[],[a]).call('v',PSTATE,'refresh',V,[],[2])
x.call('v',THREAD,'start',V,[],[6]).ret().label('tryend').label('catch').emit('exception',1)
x.label('failure').zero('eq',0,'clear')
wipe(x,0,1)
x.label('clear').const(1,0).put(1,2,pf['discoveryRunning']).put(1,2,pf['stop'])
x.call('v',D,'clearAuth',V,[],[a]).string(1,'Unable to start the check. Please reconnect the mouse.')
x.call('v',D,'fail',V,[STR],[a,1]).ret()
x.tries=[('try','tryend','catch')]

x=m(AW,'<init>',V,[PSTATE,BYTE,BYTE,BYTE],6,0x10001);a=1
x.call('d',OBJ,'<init>',V,[],[a]).put(2,a,awf['state']).put(3,a,awf['key'])
x.put(4,a,awf['selector']).put(5,a,awf['identity']).get(0,2,pf['mode']).put(0,a,awf['mode'])
x.get(0,2,pf['stop']).put(0,a,awf['stop']).get(0,2,pf['pc']).put(0,a,awf['pc']).ret()
