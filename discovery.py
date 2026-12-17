# Modes 0 and 1 are passive. Mode 2 runs Host.java. Decrypted data is
# counted only after a successful GCM tag check. No plaintext is retained.
EVENT=cls('org.flowprobe.ResultEvent')
TIMEOUT_EX=cls('java.net.SocketTimeoutException')
clazz(EVENT,OBJ,(RUN,))
ef={n:F(EVENT,n,t) for n,t in [('state',PSTATE),('message',STR),('finished',I)]}
x=m(EVENT,'<init>',V,[PSTATE,STR,I],4,0x10001)
x.call('d',OBJ,'<init>',V,[],[0]).put(1,0,ef['state']).put(2,0,ef['message']).put(3,0,ef['finished']).ret()

# Worker messages are immutable snapshots. Only the main thread touches the UI.
x=m(EVENT,'run',V,[],5);a=4
x.get(0,a,ef['state']).get(1,a,ef['message']).get(2,a,ef['finished']).zero('eq',2,'post')
x.const(2,0).put(2,0,pf['discoveryRunning']).put(2,0,pf['stop'])
x.get(3,0,pf['handoff']).call('v',GATE,'set',V,[I],[3,2])
x.label('post').call('v',PSTATE,'result',V,[STR],[0,1]).ret()

x=m(AW,'pin',BYTE,[],5);a=4
x.get(0,a,awf['state']).invoke(PSTATE,'readPeer',STR,[],[0],dest=1)
x.invoke(STR,'length',I,[],[1],dest=2).zero('eq',2,'empty')
x.const(2,2).invoke(B64,'decode',BYTE,[STR,I],[1,2],kind='s',dest=3).ret(3,True)
x.label('empty').const(3,0).ret(3,True)
x=m(AW,'remember',V,[BYTE],5);a=3;v=4
x.get(0,a,awf['state']).const(1,2).invoke(B64,'encodeToString',STR,[BYTE,I],[v,1],kind='s',dest=2)
x.call('v',PSTATE,'writePeer',V,[STR],[0,2]).ret()

x=m(AW,'report',V,[STR,I],8);a=5;s=6;done=7
x.get(0,a,awf['state']).get(1,0,pf['handler']).new(2,EVENT)
x.call('d',EVENT,'<init>',V,[PSTATE,STR,I],[2,0,s,done]).call('v',HAND,'post',Z,[RUN],[1,2]).ret()

def increment(c,owner,field,r):
 return c.get(r,owner,awf[field]).add(r,r,1).put(r,owner,awf[field])

# Recognize only known class headers. Never convert arbitrary content to a
# String. An unsupported class/version does not invalidate a valid AES tag.
x=m(AW,'inspect',I,[BYTE],14);a=12;d=13
x.label('try').length(0,d).const(1,2).cond('lt',0,1,'unknown')
x.const(2,0).aget(3,d,2).mask(3,3,255).add(3,3,2)
x.const(2,1).aget(4,d,2).zero('eq',4,'prefix').cond('ne',4,2,'unknown').add(3,3,24)
x.label('prefix').add(4,3,5).cond('gt',4,0,'unknown')
x.invoke(BUFFER,'wrap',BUFFER,[BYTE],[d],kind='s',dest=5)
x.invoke(BUFFER,'getInt',I,[I],[5,3],dest=4).const(6,0x46415253).cond('ne',4,6,'unknown')
x.add(6,3,4).aget(7,d,6)
for name,field in [('InitiateDiscoveryPacket','initiate'),('BeaconPacket','beacon'),('PingPacket','ping')]:
 data=name.encode('ascii')
 x.const(8,len(data)*2+1).cond('ne',7,8,'next_'+field)
 # Class header (including FARS), version, size and at least 12 identity/channel bytes.
 x.add(8,3,len(data)+8+12).cond('gt',8,0,'unknown')
 for off in range(0,len(data),4):
  part=data[off:off+4]
  if len(part)==4:
   x.add(8,3,5+off).invoke(BUFFER,'getInt',I,[I],[5,8],dest=9)
   x.const(10,int.from_bytes(part,'big')).cond('ne',9,10,'unknown')
  else:
   for i,value in enumerate(part):
    x.add(8,3,5+off+i).aget(9,d,8).const(10,value).cond('ne',9,10,'unknown')
 x.add(8,3,5+len(data)).invoke(BUFFER,'getShort','S',[I],[5,8],dest=9).const(10,1 if field=='initiate' else 2).cond('ne',9,10,'unknown')
 x.add(8,8,2).aget(9,d,8).mask(9,9,255).add(8,8,1)
 x.emit('subint',10,0,8).emit('addint',10,10,10).add(10,10,1).cond('ne',9,10,'unknown')
 increment(x,a,field,9).go('details').label('next_'+field)
x.go('unknown')
x.label('details').get(6,a,awf['identity']).invoke(BUFFER,'wrap',BUFFER,[BYTE],[6],kind='s',dest=6)
for offset in (0,4):
 x.add(9,8,offset).invoke(BUFFER,'getInt',I,[I],[5,9],dest=10)
 x.const(9,offset).invoke(BUFFER,'getInt',I,[I],[6,9],dest=11).cond('ne',10,11,'known')
increment(x,a,'sameMouse',9)
x.add(9,8,8).invoke(BUFFER,'getInt',I,[I],[5,9],dest=10).const(11,0).cond('ne',10,11,'known')
increment(x,a,'channel1',9)
x.label('known').const(0,1).ret(0).label('tryend').label('catch').emit('exception',1)
x.label('unknown').const(0,0).ret(0)
x.tries=[('try','tryend','catch')]

# The envelope passed to this method begins just after the public selector.
# Its 12-byte length header is followed by 12 bytes of IV, ciphertext and tag.
x=m(AW,'authenticate',I,[BYTE],12);a=10;d=11
x.const(7,0).label('try').const(0,12).const(1,24).length(8,d)
x.invoke(ARR,'copyOfRange',BYTE,[BYTE,I,I],[d,0,1],kind='s',dest=2)
x.invoke(ARR,'copyOfRange',BYTE,[BYTE,I,I],[d,1,8],kind='s',dest=3).new(4,GCM)
x.const(0,128).call('d',GCM,'<init>',V,[I,BYTE],[4,0,2]).new(5,KEYSPEC)
x.get(0,a,awf['key']).string(1,'AES').call('d',KEYSPEC,'<init>',V,[BYTE,STR],[5,0,1])
x.string(0,'AES/GCM/NoPadding').invoke(CIPHER,'getInstance',CIPHER,[STR],[0],kind='s',dest=6)
x.const(0,2).call('v',CIPHER,'init',V,[I,KEY,PARAM],[6,0,5,4])
x.invoke(CIPHER,'doFinal',BYTE,[BYTE],[6,3],dest=7)
x.invoke(AW,'inspect',I,[BYTE],[a,7],dest=1).zero('ne',1,'clear')
increment(x,a,'other',1)
x.label('clear')
wipe(x,7,0).const(0,1).ret(0).label('tryend').label('catch').emit('exception',0)
x.zero('eq',7,'reason')
wipe(x,7,1)
x.label('reason').instance(1,0,BADTAG).zero('eq',1,'provider').const(0,0).ret(0)
x.label('provider').const(0,2).ret(0)
x.tries=[('try','tryend','catch')]

# Shared bounds check for both mode inputs. selector matching happens before
# processing the envelope in either mode.
x=m(AW,'checkEnvelope',V,[BYTE],10);a=8;d=9
x.length(0,d).const(1,41).cond('lt',0,1,'done').const(1,4064).cond('ge',0,1,'done')
x.invoke(BUFFER,'wrap',BUFFER,[BYTE],[d],kind='s',dest=2)
for off,kind,expected in ((0,'int',-4),(4,'short',12),(6,'int',-40),(10,'short',16)):
 x.const(3,off)
 if kind=='int':
  x.invoke(BUFFER,'getInt',I,[I],[2,3],dest=4).add(5,0,expected)
 else:
  x.invoke(BUFFER,'getShort','S',[I],[2,3],dest=4).const(5,expected)
 x.cond('ne',4,5,'done')
increment(x,a,'selected',3)
x.invoke(AW,'authenticate',I,[BYTE],[a,d],dest=3).zero('eq',3,'rejected').const(4,1).cond('ne',3,4,'provider')
increment(x,a,'authenticated',3).ret()
x.label('rejected')
increment(x,a,'rejected',3).ret()
x.label('provider')
increment(x,a,'errors',3).label('done').ret()

x=m(AW,'checkSaved',V,[],5);a=4
for sample in SAMPLES:
 x.string(0,sample).const(1,2).invoke(B64,'decode',BYTE,[STR,I],[0,1],kind='s',dest=2)
 x.call('v',AW,'checkEnvelope',V,[BYTE],[a,2])
x.ret()

# Live checks are opt-in, restricted to PC 1, with no DNS lookups.
x=m(AW,'acceptLive',V,[STR,BYTE,I],12);a=8;ip=9;d=10;n=11
x.get(0,a,awf['pc']).zero('ne',0,'configured').string(0,PC_IP).label('configured').invoke(STR,'equals',Z,[OBJ],[0,ip],dest=1).zero('eq',1,'end')
increment(x,a,'datagrams',1)
x.const(1,73).cond('lt',n,1,'end').const(1,4096).cond('ge',n,1,'end')
x.length(1,d).cond('gt',n,1,'end').const(2,32)
x.invoke(ARR,'copyOf',BYTE,[BYTE,I],[d,2],kind='s',dest=3).get(4,a,awf['selector'])
x.invoke(MD,'isEqual',Z,[BYTE,BYTE],[3,4],kind='s',dest=5).zero('eq',5,'end')
x.invoke(ARR,'copyOfRange',BYTE,[BYTE,I,I],[d,2,n],kind='s',dest=6)
x.call('v',AW,'checkEnvelope',V,[BYTE],[a,6]).label('end').ret()

x=m(AW,'receiveOne',Z,[SOCK],10);a=8;s=9
x.label('try').const(2,4096).array(0,2,BYTE).new(1,PACKET).call('d',PACKET,'<init>',V,[BYTE,I],[1,0,2])
x.call('v',SOCK,'receive',V,[PACKET],[s,1]).invoke(PACKET,'getAddress',INET,[],[1],dest=3)
x.invoke(INET,'getHostAddress',STR,[],[3],dest=3).invoke(PACKET,'getLength',I,[],[1],dest=2)
x.call('v',AW,'acceptLive',V,[STR,BYTE,I],[a,3,0,2]).const(0,1).ret(0)
x.label('done').label('catch').emit('exception',0).instance(1,0,TIMEOUT_EX).ret(1)
x.tries=[('try','done','catch')]

# Selectable aggregate results. No address, key, hostname or plaintext is
# copied from a packet to the UI, even when its tag has been verified.
x=m(AW,'counts',STR,[STR],7);a=5;prefix=6
x.new(0,SB).call('d',SB,'<init>',V,[],[0]).call('v',SB,'append',SB,[STR],[0,prefix])
def count(c,label,field):
 c.string(1,label).call('v',SB,'append',SB,[STR],[0,1]).get(2,a,awf[field]).call('v',SB,'append',SB,[I],[0,2])
x.get(3,a,awf['mode']).zero('eq',3,'both')
count(x,'  UDP=', 'datagrams')
x.label('both')
for key,name in [('  matched=', 'selected'),('  authenticated=', 'authenticated'),('  rejected=', 'rejected'),
                 ('  errors=', 'errors'), ('\nInitiate=', 'initiate'),('  Beacon=', 'beacon'),('  Ping=', 'ping'),
                 ('  other=', 'other'), ('\nMouse matches=', 'sameMouse'),('  channel 1=', 'channel1')]:
 count(x,key,name)
x.invoke(SB,'toString',STR,[],[0],dest=0).ret(0,True)

x=m(AW,'progress',V,[],4);a=3
x.string(0,'Live').invoke(AW,'counts',STR,[STR],[a,0],dest=0).const(1,0)
x.call('v',AW,'report',V,[STR,I],[a,0,1]).ret()

# Live mode stops on 18 authenticated frames, an explicit Stop, socket
# failure, or 180 seconds of monotonic time. A one-second timeout bounds
# idle stop latency. Show the first result immediately and periodic totals.
x=m(AW,'listen',STR,[],16);a=15
x.const(0,0).label('try').new(1,SOCK).const(2,59870).call('d',SOCK,'<init>',V,[I],[1,2])
x.move(0,1,True).const(1,1000).call('v',SOCK,'setSoTimeout',V,[I],[0,1])
x.string(1,'Listening on UDP 59870. Switch the mouse to channel 1 and open Flow on PC 1.').const(2,0)
x.call('v',AW,'report',V,[STR,I],[a,1,2])
x.call('s',CLOCK,'elapsedRealtime','J',[],[]).emit('resultwide',4)
x.emit('wide32',6,180000).emit('addlong',4,4,6).emit('wide',10,10000)
x.call('s',CLOCK,'elapsedRealtime','J',[],[]).emit('resultwide',8).emit('addlong',8,8,10)
x.const(12,0).label('loop').get(1,a,awf['stop']).invoke(ATOMIC,'get',Z,[],[1],dest=1).zero('ne',1,'stop')
x.call('s',CLOCK,'elapsedRealtime','J',[],[]).emit('resultwide',6).emit('cmplong',1,6,4).zero('ge',1,'done')
x.emit('cmplong',1,6,8).zero('lt',1,'receive').call('v',AW,'progress',V,[],[a]).emit('addlong',8,6,10)
x.label('receive').invoke(AW,'receiveOne',Z,[SOCK],[a,0],dest=1).zero('eq',1,'ioerror')
x.get(1,a,awf['authenticated']).const(2,18).cond('ge',1,2,'done')
x.zero('ne',12,'loop').get(2,a,awf['selected']).zero('eq',2,'loop')
x.const(12,1).call('v',AW,'progress',V,[],[a]).go('loop')
x.label('stop').string(3,'Live stopped').go('close')
x.label('ioerror').string(3,'Live interrupted by a socket error.').go('close')
x.label('done').string(3,'Live complete')
x.label('close').call('v',SOCK,'close',V,[],[0]).ret(3,True)
x.label('tryend').label('catch').emit('exception',3).zero('eq',0,'failed')
x.call('v',SOCK,'close',V,[],[0]).label('failed').string(0,'Live listener unavailable. Check Wi-Fi and close other UDP 59870 listeners.')
x.ret(0,True)
x.tries=[('try','tryend','catch')]

x=m(AW,'run',V,[],7);a=6
x.label('try').get(0,a,awf['mode']).zero('ne',0,'live')
x.call('v',AW,'checkSaved',V,[],[a]).string(3,'Saved').go('cleanup')
x.label('live').const(1,2).cond('eq',0,1,'host').invoke(AW,'listen',STR,[],[a],dest=3).go('cleanup')
x.label('host').new(1,HOST).call('d',HOST,'<init>',V,[],[1]).put(a,1,F(HOST,'owner',AW))
for field in ('key','identity','selector','stop'):
 x.get(2,a,awf[field]).put(2,1,F(HOST,field,awf[field][2]))
x.get(2,a,awf['state']).get(3,2,pf['handoff']).put(3,1,F(HOST,'handoff',GATE))
for field,typ in [('automatic',ATOMIC),('route',GATE),('offerKeyboard',ATOMIC)]:
 x.get(3,2,pf['control']).get(3,3,F(CONTROL,field,typ)).put(3,1,F(HOST,field,typ))
x.get(3,a,awf['pc']).put(3,1,F(HOST,'targetPC',STR))
x.get(2,2,pf['hostName']).put(2,1,F(HOST,'hostName',STR))
x.invoke(HOST,'probe',STR,[],[1],dest=3).go('cleanup')
x.label('tryend').label('catch').emit('exception',0).string(3,'Check interrupted.')
x.label('cleanup').get(0,a,awf['key']).zero('eq',0,'summary')
wipe(x,0,1)
x.const(1,0).put(1,a,awf['key']).label('summary')
x.get(0,a,awf['mode']).const(1,2).cond('eq',0,1,'present')
x.invoke(AW,'counts',STR,[STR],[a,3],dest=3)
x.label('present').const(1,1).call('v',AW,'report',V,[STR,I],[a,3,1]).ret()
x.tries=[('try','tryend','catch')]
