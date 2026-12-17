PREF=cls('android.content.SharedPreferences')
EDITOR=cls('android.content.SharedPreferences$Editor')
x=m(PSTATE,'saveName',V,[STR],6);a=4;value=5
x.put(value,a,pf['hostName']).string(0,'tablet').const(1,0)
x.invoke(CTX,'getSharedPreferences',PREF,[STR,I],[a,0,1],dest=2)
x.invoke(PREF,'edit',EDITOR,[],[2],kind='i',dest=2).string(0,'name')
x.call('i',EDITOR,'putString',EDITOR,[STR,STR],[2,0,value]).call('i',EDITOR,'apply',V,[],[2]).ret()
# Persist a PC identity fingerprint separately from the display name.
# Only the application context accesses preferences. No key or raw PC name.
x=m(PSTATE,'readPeer',STR,[],5);a=4
x.string(0,'tablet').const(1,0).invoke(CTX,'getSharedPreferences',PREF,[STR,I],[a,0,1],dest=2)
x.string(0,'peerHash').string(1,'').invoke(PREF,'getString',STR,[STR,STR],[2,0,1],kind='i',dest=3).ret(3,True)
x=m(PSTATE,'writePeer',V,[STR],6);a=4;v=5
x.string(0,'tablet').const(1,0).invoke(CTX,'getSharedPreferences',PREF,[STR,I],[a,0,1],dest=2)
x.invoke(PREF,'edit',EDITOR,[],[2],kind='i',dest=2).string(0,'peerHash')
x.call('i',EDITOR,'putString',EDITOR,[STR,STR],[2,0,v]).call('i',EDITOR,'apply',V,[],[2]).ret()
# A single application-owned session survives changes to the input configuration.
# UI and Bluetooth callbacks use the main looper. History stays in process memory.
x=m(PSTATE,'<init>',V,[],1,0x10001)
x.call('d',APP,'<init>',V,[],[0]).ret()
x=m(PSTATE,'onCreate',V,[],5);a=4
x.call('super',APP,'onCreate',V,[],[a]).new(0,HAND)
x.invoke(LOOP,'getMainLooper',LOOP,[],[],kind='s',dest=1)
x.call('d',HAND,'<init>',V,[LOOP],[0,1]).put(0,a,pf['handler'])
x.new(0,GATE).call('d',GATE,'<init>',V,[],[0]).put(0,a,pf['handoff'])
x.new(1,CONTROL).call('d',CONTROL,'<init>',V,[APP,GATE],[1,a,0]).put(1,a,pf['control'])
for name,txt in [('keyboardStatus','Connect on the tablet channel.'), ('status','Waiting for the mouse…'),
                 ('saved',''), ('live','')]:
 x.string(0,txt).put(0,a,pf[name])
x.string(0,'tablet').const(1,0).invoke(CTX,'getSharedPreferences',PREF,[STR,I],[a,0,1],dest=2)
x.string(0,'name').invoke(PREF,'getString',STR,[STR,STR],[2,0,1],kind='i',dest=2)
x.zero('ne',2,'loaded').invoke(UUID,'randomUUID',UUID,[],[],kind='s',dest=2)
x.invoke(UUID,'toString',STR,[],[2],dest=2).const(3,8).invoke(STR,'substring',STR,[I,I],[2,1,3],dest=2)
x.string(0,'Tablet-').invoke(STR,'concat',STR,[STR],[0,2],dest=2)
x.call('v',PSTATE,'saveName',V,[STR],[a,2]).label('loaded').call('v',PSTATE,'loadProfile',V,[STR],[a,2]).ret()

x=m(PSTATE,'refresh',V,[],5);a=4
x.get(0,a,pf['control']).get(1,a,pf['authBusy']).get(2,a,pf['discoveryRunning'])
x.call('v',CONTROL,'sync',V,[I,I],[0,1,2])
x.get(0,a,pf['activity']).zero('eq',0,'end').call('v',A,'refresh',V,[],[0]).label('end').ret()

# Keep address, aliases, appearance and labels on this Android installation.
x=m(PSTATE,'loadProfile',V,[STR],8);a=6;name=7
x.new(0,DASH).call('d',DASH,'<init>',V,[],[0]).put(0,a,pf['dashboard'])
x.string(1,'tablet').const(2,0).invoke(CTX,'getSharedPreferences',PREF,[STR,I],[a,1,2],dest=3)
x.string(1,'profile17').string(2,'').invoke(PREF,'getString',STR,[STR,STR],[3,1,2],kind='i',dest=4)
x.string(1,PC_IP).call('v',DASH,'load',V,[STR,STR,STR],[0,name,1,4])
x.get(1,0,F(DASH,'host',STR)).put(1,a,pf['hostName']).get(1,0,F(DASH,'pc',STR)).put(1,a,pf['pc']).ret()

x=m(PSTATE,'saveProfile',V,[],7);a=6
x.get(0,a,pf['dashboard']).get(1,0,F(DASH,'host',STR)).put(1,a,pf['hostName'])
x.get(2,0,F(DASH,'pc',STR)).put(2,a,pf['pc']).invoke(DASH,'profile',STR,[],[0],dest=3)
x.string(0,'tablet').const(2,0).invoke(CTX,'getSharedPreferences',PREF,[STR,I],[a,0,2],dest=4)
x.invoke(PREF,'edit',EDITOR,[],[4],kind='i',dest=4).string(0,'profile17')
x.call('i',EDITOR,'putString',EDITOR,[STR,STR],[4,0,3]).string(0,'name')
x.call('i',EDITOR,'putString',EDITOR,[STR,STR],[4,0,1]).call('i',EDITOR,'apply',V,[],[4]).ret()

x=m(PSTATE,'append',V,[STR],4);a=2;txt=3
x.get(0,a,pf['dashboard']).call('v',DASH,'append',V,[STR],[0,txt]).call('v',PSTATE,'refresh',V,[],[a]).ret()

x=m(PSTATE,'result',V,[STR],5);a=3;txt=4
x.get(0,a,pf['mode']).get(1,a,pf['dashboard']).call('v',DASH,'report',V,[STR,I],[1,txt,0])
x.zero('ne',0,'live').put(txt,a,pf['saved']).go('show')
x.label('live').put(txt,a,pf['live']).label('show').call('v',PSTATE,'refresh',V,[],[a]).ret()

x=m(D,'status',V,[STR],5);a=3;txt=4
x.get(0,a,f['state']).get(1,a,f['isKeys']).zero('ne',1,'keys').put(txt,0,pf['status']).go('show')
x.label('keys').put(txt,0,pf['keyboardStatus']).label('show').call('v',PSTATE,'refresh',V,[],[0]).ret()
x=m(D,'fail',V,[STR],4);a=2;txt=3
x.get(0,a,f['state']).call('v',PSTATE,'result',V,[STR],[0,txt]).call('v',D,'append',V,[STR],[a,txt]).ret()

# The Material 3 view renders a typed state snapshot and calls back into
# this Activity through a BiFunction. No exposed intents or web bridge.
JSON=cls('org.json.JSONObject')
x=m(A,'apply',OBJ,[OBJ,OBJ],7);a=4;cmd=5;arg=6
x.get(0,a,af['state']).get(0,0,pf['activity']).cond('ne',0,a,'inactive')
x.cast(cmd,STR).cast(arg,STR).invoke(A,'command',STR,[STR,STR],[a,cmd,arg],dest=0)
x.call('v',A,'refresh',V,[],[a]).ret(0,True)
x.label('inactive').string(0,'Reopen the current screen.').ret(0,True)

x=m(A,'<init>',V,[],1,0x10001)
x.call('d',ACT,'<init>',V,[],[0]).ret()
x=m(A,'onCreate',V,[BUN],14,4);a=12;b=13
x.call('super',ACT,'onCreate',V,[BUN],[a,b]).const(0,1).call('v',ACT,'requestWindowFeature',Z,[I],[a,0])
x.invoke(ACT,'getApplication',APP,[],[a],dest=9).cast(9,PSTATE).put(9,a,af['state']).put(a,9,pf['activity'])
x.new(0,PANEL).call('d',PANEL,'<init>',V,[ACT,ACTIONS],[0,a,a]).put(0,a,af['panel'])
x.call('v',ACT,'setContentView',V,[VIEW],[a,0]).call('v',A,'refresh',V,[],[a])
x.get(0,9,pf['session']).zero('ne',0,'end').get(0,9,pf['discoveryRunning']).zero('ne',0,'end')
x.const(0,2).call('v',A,'find',V,[I],[a,0]).label('end').ret()

# Foregrounding is also the safe point to reattach Bluetooth handles that
# were invalidated while the mouse was manually moved to another channel.
# The verified Flow TCP session is left untouched.
x=m(A,'onStart',V,[],5,4);a=4
x.call('super',ACT,'onStart',V,[],[a]).call('v',A,'refresh',V,[],[a])
x.invoke(A,'allowed',Z,[],[a],dest=1).zero('eq',1,'end').get(0,a,af['state'])
x.get(1,0,pf['discoveryRunning']).zero('ne',1,'end').get(1,0,pf['session']).zero('eq',1,'keys')
x.call('v',D,'reconnect',V,[],[1]).label('keys').get(1,0,pf['keyboard']).zero('eq',1,'end')
x.call('v',D,'reconnect',V,[],[1]).label('end').ret()

x=m(A,'refresh',V,[],4);a=3
x.get(0,a,af['posted']).zero('ne',0,'end').const(0,1).put(0,a,af['posted'])
x.get(0,a,af['state']).get(0,0,pf['handler']).call('v',HAND,'post',Z,[RUN],[0,a]).label('end').ret()

# Only typed settings, public status counters and the bounded journal are rendered.
x=m(A,'run',V,[],14);a=13
x.const(0,0).put(0,a,af['posted']).get(0,a,af['state']).get(1,0,pf['activity']).cond('ne',1,a,'end')
x.get(1,0,pf['dashboard']).get(2,a,af['panel']).zero('eq',2,'end').new(3,JSON).call('d',JSON,'<init>',V,[],[3])
def push(field,kind=I):
 x.string(5,field).call('v',JSON,'put',JSON,[STR,kind],[3,5,4])
x.invoke(DASH,'profile',STR,[],[1],dest=4)
push('profile',OBJ)
for key in ('lines','snapshot','saved','tab','filter'):
 x.get(4,1,F(DASH,key,STR))
 push(key,OBJ)
for key in ('status','keyboardStatus','mode','authBusy','discoveryRunning'):
 x.get(4,0,pf[key])
 push(key,OBJ if pf[key][2]==STR else I)
x.invoke(PSTATE,'readPeer',STR,[],[0],dest=4).invoke(STR,'length',I,[],[4],dest=4)
push('remembered')
x.const(4,0).get(6,0,pf['stop']).zero('eq',6,'stopped').invoke(ATOMIC,'get',Z,[],[6],dest=4)
x.label('stopped')
push('stopping')
x.get(6,0,pf['handoff']).invoke(GATE,'get',I,[],[6],dest=4)
push('gate')
for device,field in [('mouse','session'),('keys','keyboard')]:
 x.get(6,0,pf[field]).const(4,0).zero('eq',6,device).invoke(D,'channel',I,[],[6],dest=4).label(device)
 push(device)
 x.const(4,0).zero('eq',6,device+'Ready').const(7,0).invoke(D,'canSwitch',Z,[I],[6,7],dest=4).label(device+'Ready')
 push(device+'Ready')
 x.const(4,0).zero('eq',6,device+'Slots').get(4,6,f['hosts']).label(device+'Slots')
 push(device+'Slots')
 for key,source in (('Last','lastChannel'),('Requested','requested')):
  x.const(4,0).zero('eq',6,device+key).get(4,6,f[source]).label(device+key)
  push(device+key)
 if device=='mouse':
  x.const(4,0).zero('eq',6,'validated').get(7,6,f['flowIdentity']).zero('eq',7,'validated')
  x.get(7,6,f['hold']).zero('ne',7,'validated').const(4,1).label('validated')
  push('verified')
x.invoke(ACT,'getWindow',WINDOW,[],[a],dest=6).const(7,128).get(8,0,pf['discoveryRunning'])
x.zero('eq',8,'idle').call('v',WINDOW,'addFlags',V,[I],[6,7]).go('render')
x.label('idle').call('v',WINDOW,'clearFlags',V,[I],[6,7])
x.label('render').call('v',PANEL,'render',V,[JSON],[2,3]).label('end').ret()

# Use explicit desired states. A stale Disarm tap can never arm a new session.
x=m(A,'command',STR,[STR,STR],15);a=12;cmd=13;arg=14
x.get(0,a,af['state']).get(1,0,pf['dashboard']).string(11,'')
def when(value):
 x.string(2,value).invoke(STR,'equals',Z,[OBJ],[2,cmd],dest=3).zero('eq',3,'after'+value)
def endwhen(value):
 x.label('after'+value)
def reply(value):
 x.string(3,value).ret(3,True)

for field,values in [('tab',('home','flow','logs','settings')),('filter',('All','Flow','Bluetooth','Switching','Errors'))]:
 for value in values:
  key=field+value
  when(key)
  x.string(2,value).put(2,1,F(DASH,field,STR)).ret(11,True)
  endwhen(key)
for value in ('copy','summary','share','export'):
 when(value)
 x.invoke(A,'output',STR,[STR],[a,cmd],dest=4).ret(4,True)
 endwhen(value)
when('clear')
x.call('v',DASH,'clear',V,[],[1])
reply('Event history cleared.')
endwhen('clear')
when('stop')
x.call('v',A,'stopFlow',V,[],[a]).ret(11,True)
endwhen('stop')
for key,src,dst in [('arm',1,2),('disarm',2,1)]:
 when(key)
 x.get(2,0,pf['mode']).const(3,2).cond('ne',2,3,'stale').get(2,0,pf['discoveryRunning']).zero('eq',2,'stale')
 x.get(2,0,pf['stop']).zero('eq',2,'stale').invoke(ATOMIC,'get',Z,[],[2],dest=3).zero('ne',3,'stale')
 x.get(2,0,pf['handoff']).const(3,src).const(4,dst).invoke(GATE,'compareAndSet',Z,[I,I],[2,3,4],dest=5).zero('eq',5,'stale')
 x.string(3,'Switching').string(4,'Armed for one crossing' if dst==2 else 'Disarmed by user').call('v',DASH,'event',V,[STR,STR],[1,3,4]).ret(11,True)
 endwhen(key)
x.get(2,0,pf['authBusy']).zero('ne',2,'busy')
for role,ident in enumerate(('mouse','keys','both'),1):
 if role!=3:
  when(ident)
  x.const(3,role-1).call('v',A,'find',V,[I],[a,3]).ret(11,True)
  endwhen(ident)
 for idx in range(3):
  key=ident+str(idx+1)
  when(key)
  x.const(3,role).const(4,idx).invoke(A,'manual',STR,[I,I],[a,3,4],dest=5).ret(5,True)
  endwhen(key)
x.get(2,0,pf['discoveryRunning']).zero('ne',2,'busy')
when('forget')
x.call('v',PSTATE,'writePeer',V,[STR],[0,11]).string(3,'Flow').string(4,'Saved PC forgotten locally.').call('v',DASH,'event',V,[STR,STR],[1,3,4])
reply('PC forgotten locally. Bluetooth pairings are unchanged.')
endwhen('forget')
when('save')
x.invoke(PSTATE,'readPeer',STR,[],[0],dest=2).invoke(STR,'length',I,[],[2],dest=2).zero('eq',2,'newProfile').const(2,1).label('newProfile')
x.invoke(DASH,'validate',STR,[STR,Z],[1,arg,2],dest=2).invoke(STR,'length',I,[],[2],dest=3).zero('eq',3,'validated')
x.ret(2,True).label('validated')
for field,slot,status in (('mouse','session','status'),('keyboard','keyboard','keyboardStatus')):
 x.get(2,1,F(DASH,field,STR)).const(3,5 if field=='mouse' else 6).invoke(DASH,'field',STR,[STR,I],[1,arg,3],dest=4)
 x.invoke(STR,'equals',Z,[OBJ],[2,4],dest=3).zero('ne',3,slot).get(4,0,pf[slot]).zero('eq',4,slot)
 x.call('v',D,'disconnect',V,[],[4]).const(4,0).put(4,0,pf[slot]).string(4,'Name changed. Tap Connect.').put(4,0,pf[status]).label(slot)
x.call('v',DASH,'apply',V,[STR],[1,arg]).call('v',PSTATE,'saveProfile',V,[],[0])
reply('Settings saved.')
endwhen('save')
for value,idx in (('saved',0),('listen',1),('connect',2)):
 when(value)
 x.const(3,idx).go('start')
 endwhen(value)
reply('Unknown action.')
x.label('start').get(2,0,pf['session']).zero('eq',2,'noMouse')
x.get(4,2,f['flowIdentity']).zero('eq',4,'noMouse').get(4,2,f['current']).const(5,2).cond('ne',4,5,'noMouse')
x.invoke(D,'canSwitch',Z,[I],[2,5],dest=4).zero('eq',4,'noMouse')
x.const(4,2).cond('ne',3,4,'localCheck')
x.get(4,0,pf['control']).invoke(CONTROL,'start',Z,[],[4],dest=5).zero('ne',5,'localCheck')
reply('Could not start background Flow. Check Nearby devices and try again.')
x.label('localCheck')
x.put(3,0,pf['mode']).call('v',D,'checkCrypto',V,[],[2]).get(3,0,pf['authBusy']).zero('eq',3,'noMouse')
x.string(4,'Reading the paired mouse…').call('v',PSTATE,'result',V,[STR],[0,4]).ret(11,True)
x.label('noMouse')
reply('Connect the paired mouse on tablet channel 3.')
x.label('busy')
reply('Disconnect Flow or wait for the current check to finish.')
x.label('stale')
reply('Flow state changed. Check the current layout.')

x=m(A,'stopFlow',V,[],3);a=2
x.get(0,a,af['state']).call('v',PSTATE,'shutdown',V,[],[0]).ret()

x=m(PSTATE,'shutdown',V,[],5);a=4
x.move(0,a,True).get(1,0,pf['stop']).zero('eq',1,'pending')
x.const(2,1).call('v',ATOMIC,'set',V,[Z],[1,2]).get(1,0,pf['handoff']).const(2,0).call('v',GATE,'set',V,[I],[1,2]).go('end')
x.label('pending').get(1,0,pf['authBusy']).zero('eq',1,'end').get(1,0,pf['session']).zero('eq',1,'end')
x.call('v',D,'disconnect',V,[],[1]).label('end').get(1,0,pf['control']).call('v',CONTROL,'end',V,[],[1])
x.call('v',PSTATE,'refresh',V,[],[0]).ret()

# The Activity only detaches its view during a service-owned session.
x=m(A,'onDestroy',V,[],6,4);a=5
x.get(0,a,af['state']).get(1,0,pf['activity']).cond('ne',1,a,'end')
x.const(1,0).put(1,0,pf['activity']).invoke(ACT,'isChangingConfigurations',Z,[],[a],dest=2)
x.zero('ne',2,'end').get(2,0,pf['control']).invoke(CONTROL,'isActive',Z,[],[2],dest=2)
x.zero('ne',2,'end').call('v',A,'stopFlow',V,[],[a])
for slot in ('session','keyboard'):
 x.get(2,0,pf[slot]).zero('eq',2,slot).call('v',D,'disconnect',V,[],[2]).put(1,0,pf[slot]).label(slot)
x.label('end').get(1,0,pf['handler']).call('v',HAND,'removeCallbacks',V,[RUN],[1,a])
x.const(1,0).put(1,a,af['panel']).call('super',ACT,'onDestroy',V,[],[a]).ret()

# Observe mouse motion inside this Activity only, after the reply. Forward
# every event to Android. No location, button data or device names are logged.
MOTION=cls('android.view.MotionEvent')
INPUT=cls('android.view.InputEvent')
INPUT_DEVICE=cls('android.view.InputDevice')
x=m(A,'dispatchGenericMotionEvent',Z,[MOTION],9);a=7;v=8
x.get(0,a,af['state']).zero('eq',0,'forward').get(1,0,pf['handoff'])
x.invoke(GATE,'get',I,[],[1],dest=2).const(3,3).cond('ne',2,3,'forward')
x.const(2,8194).invoke(INPUT,'isFromSource',Z,[I],[v,2],dest=2).zero('eq',2,'forward')
x.invoke(MOTION,'getActionMasked',I,[],[v],dest=2).const(4,7).cond('eq',2,4,'device')
x.const(4,2).cond('ne',2,4,'forward')
x.label('device').invoke(INPUT,'getDevice',INPUT_DEVICE,[],[v],dest=4).zero('eq',4,'forward')
x.invoke(INPUT_DEVICE,'getName',STR,[],[4],dest=4).zero('eq',4,'forward')
x.string(5,'MX Master 4').invoke(STR,'equalsIgnoreCase',Z,[STR],[5,4],dest=6).zero('ne',6,'seen')
x.string(5,'MX Master 4 Mouse').invoke(STR,'equalsIgnoreCase',Z,[STR],[5,4],dest=6).zero('eq',6,'forward')
x.label('seen').const(5,4).call('v',GATE,'compareAndSet',Z,[I,I],[1,3,5])
x.label('forward').invoke(ACT,'dispatchGenericMotionEvent',Z,[MOTION],[a,v],kind='super',dest=0).ret(0)

x=m(A,'allowed',Z,[],4);a=3
x.string(0,'android.permission.BLUETOOTH_CONNECT').invoke(CTX,'checkSelfPermission',I,[STR],[a,0],dest=1)
x.zero('ne',1,'no').const(0,1).ret(0).label('no').const(0,0).ret(0)
