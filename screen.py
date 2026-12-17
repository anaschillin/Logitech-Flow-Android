PREF=cls('android.content.SharedPreferences')
EDITOR=cls('android.content.SharedPreferences$Editor')
EDIT=cls('android.widget.EditText')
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
for name,txt in [('history',''), ('status','Waiting for the mouse on channel 3...'),
                 ('saved',''), ('live','')]:
 x.string(0,txt).put(0,a,pf[name])
x.string(0,'tablet').const(1,0).invoke(CTX,'getSharedPreferences',PREF,[STR,I],[a,0,1],dest=2)
x.string(0,'name').invoke(PREF,'getString',STR,[STR,STR],[2,0,1],kind='i',dest=2)
x.zero('ne',2,'loaded').invoke(UUID,'randomUUID',UUID,[],[],kind='s',dest=2)
x.invoke(UUID,'toString',STR,[],[2],dest=2).const(3,8).invoke(STR,'substring',STR,[I,I],[2,1,3],dest=2)
x.string(0,'Tab-S8-').invoke(STR,'concat',STR,[STR],[0,2],dest=2)
x.call('v',PSTATE,'saveName',V,[STR],[a,2]).label('loaded').put(2,a,pf['hostName']).ret()

x=m(PSTATE,'refresh',V,[],3);a=2
x.get(0,a,pf['activity']).zero('eq',0,'end').call('v',A,'refresh',V,[],[0]).label('end').ret()

x=m(PSTATE,'append',V,[STR],7);a=5;txt=6
x.get(0,a,pf['history']).invoke(STR,'concat',STR,[STR],[0,txt],dest=1).string(2,'\n')
x.invoke(STR,'concat',STR,[STR],[1,2],dest=1).invoke(STR,'length',I,[],[1],dest=2)
x.const(3,6000).cond('le',2,3,'small').emit('subint',2,2,3).invoke(STR,'substring',STR,[I],[1,2],dest=1)
x.label('small').put(1,a,pf['history']).get(0,a,pf['activity']).zero('eq',0,'end')
x.get(0,0,af['log']).zero('eq',0,'end').call('v',TV,'setText',V,[CS],[0,1]).label('end').ret()

x=m(PSTATE,'result',V,[STR],5);a=3;txt=4
x.get(0,a,pf['mode']).zero('ne',0,'live').put(txt,a,pf['saved']).go('show')
x.label('live').put(txt,a,pf['live']).label('show').call('v',PSTATE,'refresh',V,[],[a]).ret()

x=m(D,'status',V,[STR],4);a=2;txt=3
x.get(0,a,f['state']).put(txt,0,pf['status']).call('v',PSTATE,'refresh',V,[],[0]).ret()
x=m(D,'fail',V,[STR],4);a=2;txt=3
x.get(0,a,f['state']).call('v',PSTATE,'result',V,[STR],[0,txt]).call('v',D,'append',V,[STR],[a,txt]).ret()

# Use native Android text, pressed feedback and scroll behaviour.
TINT=cls('android.content.res.ColorStateList')
FACE=cls('android.graphics.Typeface')
x=m(A,'<init>',V,[],1,0x10001)
x.call('d',ACT,'<init>',V,[],[0]).ret()
x=m(A,'onCreate',V,[BUN],13,4);a=11;b=12
x.call('super',ACT,'onCreate',V,[BUN],[a,b])
x.const(0,1).call('v',ACT,'requestWindowFeature',Z,[I],[a,0])
x.invoke(ACT,'getApplication',APP,[],[a],dest=9).cast(9,PSTATE)
x.put(9,a,af['state']).put(a,9,pf['activity'])
x.new(0,SV).call('d',SV,'<init>',V,[CTX],[0,a]).const(2,1).call('v',SV,'setFillViewport',V,[Z],[0,2])
x.const(2,0xfff3f6fa).call('v',VIEW,'setBackgroundColor',V,[I],[0,2])
vertical(x,a,1,2)
x.const(2,36).call('v',VIEW,'setPadding',V,[I,I,I,I],[1,2,2,2,2])
x.call('v',VG,'addView',V,[VIEW],[0,1]).call('v',ACT,'setContentView',V,[VIEW],[a,0])

def label(text,sp=15,color=0xff394e64,field=None,above=6,below=8,bold=False,select=False):
 ui(x,a,1,text,3)
 x.const(4,sp).emit('float',4,4).call('v',TV,'setTextSize',V,['F'],[3,4])
 x.const(4,color).call('v',TV,'setTextColor',V,[I],[3,4])
 x.const(4,0).const(5,above).const(6,below).call('v',VIEW,'setPadding',V,[I,I,I,I],[3,4,5,4,6])
 if bold:
  x.const(4,0).const(5,1).call('v',TV,'setTypeface',V,[FACE,I],[3,4,5])
 if field: x.put(3,a,af[field])
 if select:
  x.const(4,1).call('v',TV,'setTextIsSelectable',V,[Z],[3,4])
  x.const(4,0).call('v',VIEW,'setSaveEnabled',V,[Z],[3,4])

def action(text,ident,field=None,primary=False):
 button(x,a,1,3,4,text,ident)
 x.const(4,0).call('v',TV,'setAllCaps',V,[Z],[3,4])
 x.const(4,0xff08665f if primary else 0xffdfe9ef)
 x.invoke(TINT,'valueOf',TINT,[I],[4],kind='s',dest=5).call('v',VIEW,'setBackgroundTintList',V,[TINT],[3,5])
 x.const(4,0xffffffff if primary else 0xff184154).call('v',TV,'setTextColor',V,[I],[3,4])
 if field:x.put(3,a,af[field])

label('Flow Probe   /   v0.16',25,0xff102d40,bold=True)
label('Personal PC   /   '+PC_IP+'     ·     Tablet   /   Channel 3',16,0xff34506a,above=8)
label('',15,0xff09655e,'profile',above=6,bold=True)
action('Arm PC 1 to tablet',77,'armBtn',True)
label('',15,0xff123d52,'live',select=True)
label('MX Master 4',17,0xff102d40,above=16,below=0,bold=True)
label('',16,0xff09655e,'status')
action('Reconnect mouse',10,'connectBtn')
label('Tablet name',18,0xff102d40,above=20,bold=True)
x.new(3,EDIT).call('d',EDIT,'<init>',V,[CTX],[3,a]).put(3,a,af['nameBox'])
x.const(4,1).call('v',TV,'setSingleLine',V,[Z],[3,4]).const(4,0x80001)
x.call('v',TV,'setInputType',V,[I],[3,4]).const(4,0xff102d40).call('v',TV,'setTextColor',V,[I],[3,4])
x.get(4,9,pf['hostName']).call('v',TV,'setText',V,[CS],[3,4])
x.const(4,83).call('v',VIEW,'setId',V,[I],[3,4]).call('v',VG,'addView',V,[VIEW],[1,3])
label('Connect on channel 3. Once listening, switch to channel 1 and open Flow on PC 1. Keep this screen open.')
label('For a mouse-only test, turn off Link Keyboard in Options+. After the tablet is listed, tap Arm and cross the shared edge within 60 seconds.',14,0xff476278)
action('Connect to PC 1',75,'hostBtn',True)
action('Disconnect',74,'stopBtn')
action('Forget PC 1 on this tablet',76,'forgetBtn')
label('Read-only checks',18,0xff102d40,above=20,bold=True)
label('Listen without replying, or verify the 18 saved PC packets offline. Start either check on channel 3.')
action('Listen to PC 1',73,'liveBtn')
action('Check saved packets',72,'savedBtn')
label('',15,0xff123d52,'saved',select=True)
action('Show or hide diagnostics',22)
label('',14,0xff354e61,'log',select=True)
x.const(4,8).call('v',VIEW,'setVisibility',V,[I],[3,4])
x.get(4,9,pf['history']).call('v',TV,'setText',V,[CS],[3,4])
x.call('v',A,'refresh',V,[],[a]).get(0,9,pf['session']).zero('ne',0,'end')
x.get(0,9,pf['discoveryRunning']).zero('ne',0,'end').call('v',A,'find',V,[],[a]).label('end').ret()

# All job buttons remain disabled until the model, selector and channel match.
x=m(A,'refresh',V,[],11);a=10
x.get(0,a,af['state'])
for name in ('status','saved','live'):
 x.get(1,a,af[name]).get(2,0,pf[name]).call('v',TV,'setText',V,[CS],[1,2])
x.const(3,0).const(4,0).const(5,8)
x.get(1,0,pf['discoveryRunning']).zero('eq',1,'reading')
x.get(1,0,pf['mode']).zero('eq',1,'paint').const(5,0).go('paint')
x.label('reading').get(1,0,pf['authBusy']).zero('ne',1,'paint')
x.const(4,1).get(1,0,pf['session']).zero('eq',1,'paint')
x.get(2,1,f['flowIdentity']).zero('eq',2,'paint')
x.get(2,1,f['identityPending']).zero('ne',2,'paint')
x.get(2,1,f['current']).const(6,2).cond('ne',2,6,'paint').const(3,1)
x.label('paint')
x.invoke(PSTATE,'readPeer',STR,[],[0],dest=6).invoke(STR,'length',I,[],[6],dest=6)
x.move(8,4).const(9,0).zero('ne',6,'knownPeer')
x.string(6,'No PC saved yet').string(7,'Connect to PC 1').go('profileText')
x.label('knownPeer').const(8,0).move(9,4).string(6,'PC 1 remembered on this tablet').string(7,'Reconnect to PC 1')
x.label('profileText').get(1,a,af['profile']).call('v',TV,'setText',V,[CS],[1,6])
x.get(1,a,af['hostBtn']).call('v',TV,'setText',V,[CS],[1,7])
x.get(1,a,af['forgetBtn']).const(2,8).zero('eq',9,'forgetVisibility').const(2,0)
x.label('forgetVisibility').call('v',VIEW,'setVisibility',V,[I],[1,2])
for name,reg in (('savedBtn',3),('liveBtn',3),('hostBtn',3),('nameBox',8),('connectBtn',4)):
 x.get(1,a,af[name]).call('v',VIEW,'setEnabled',V,[Z],[1,reg])
 x.const(2,0x3f800000).zero('ne',reg,name).const(2,0x3f000000).label(name)
 x.call('v',VIEW,'setAlpha',V,['F'],[1,2])
x.get(1,a,af['stopBtn']).call('v',VIEW,'setVisibility',V,[I],[1,5])
# Only the worker may make a confirmed layout eligible for one crossing.
x.get(1,a,af['armBtn']).get(2,0,pf['handoff']).invoke(GATE,'get',I,[],[2],dest=6)
x.const(7,8).const(8,0).string(9,'Arm PC 1 to tablet')
x.zero('eq',6,'armPaint').const(7,0).const(2,2).cond('gt',6,2,'awaitMouse')
x.const(8,1).cond('lt',6,2,'armPaint').string(9,'Cancel armed crossing').go('armPaint')
x.label('awaitMouse').string(9,'Waiting for MX Master 4 movement')
x.label('armPaint').call('v',VIEW,'setVisibility',V,[I],[1,7]).call('v',VIEW,'setEnabled',V,[Z],[1,8])
x.call('v',TV,'setText',V,[CS],[1,9])
x.invoke(ACT,'getWindow',WINDOW,[],[a],dest=1).const(2,128).get(3,0,pf['discoveryRunning'])
x.zero('eq',3,'idle').call('v',WINDOW,'addFlags',V,[I],[1,2]).ret()
x.label('idle').call('v',WINDOW,'clearFlags',V,[I],[1,2]).ret()

x=m(A,'onClick',V,[VIEW],9);a=7;v=8
x.invoke(VIEW,'getId',I,[],[v],dest=0).get(1,a,af['state'])
x.const(2,22).cond('ne',0,2,'stop').get(3,a,af['log']).invoke(VIEW,'getVisibility',I,[],[3],dest=4)
x.zero('eq',4,'hide').const(4,0).go('log').label('hide').const(4,8).label('log')
x.call('v',VIEW,'setVisibility',V,[I],[3,4]).ret()
x.label('stop').const(2,77).cond('ne',0,2,'disconnect')
x.get(3,1,pf['discoveryRunning']).zero('eq',3,'end').get(3,1,pf['mode']).const(4,2).cond('ne',3,4,'end')
x.get(3,1,pf['handoff']).invoke(GATE,'get',I,[],[3],dest=4).const(5,1).const(6,2)
x.cond('ne',4,5,'cancelArm').call('v',GATE,'compareAndSet',Z,[I,I],[3,5,6]).go('refreshArm')
x.label('cancelArm').cond('ne',4,6,'end').call('v',GATE,'compareAndSet',Z,[I,I],[3,6,5])
x.label('refreshArm').call('v',A,'refresh',V,[],[a]).ret()
x.label('disconnect').const(2,74).cond('ne',0,2,'actions').get(2,1,pf['stop']).zero('eq',2,'end')
x.const(3,1).call('v',ATOMIC,'set',V,[Z],[2,3]).ret()
x.label('actions').get(2,1,pf['discoveryRunning']).zero('ne',2,'end')
x.get(2,1,pf['authBusy']).zero('ne',2,'end')
x.const(2,76).cond('ne',0,2,'otherAction')
x.get(3,a,af['forgetArmed']).zero('ne',3,'forgetNow')
x.const(3,1).put(3,a,af['forgetArmed']).get(3,a,af['forgetBtn'])
x.string(4,'Tap again to forget locally').call('v',TV,'setText',V,[CS],[3,4]).ret()
x.label('forgetNow').string(3,'').call('v',PSTATE,'writePeer',V,[STR],[1,3])
x.const(3,0).put(3,a,af['forgetArmed']).get(3,a,af['forgetBtn'])
x.string(4,'Forget PC 1 on this tablet').call('v',TV,'setText',V,[CS],[3,4])
x.string(3,'PC 1 forgotten locally. Windows and Bluetooth pairings are unchanged.').put(3,1,pf['live'])
x.call('v',PSTATE,'refresh',V,[],[1]).ret()
x.label('otherAction').const(3,0).put(3,a,af['forgetArmed']).get(3,a,af['forgetBtn'])
x.string(4,'Forget PC 1 on this tablet').call('v',TV,'setText',V,[CS],[3,4])
x.const(2,10).cond('ne',0,2,'test').call('v',A,'find',V,[],[a]).ret()
x.label('test').get(2,1,pf['session']).zero('eq',2,'end')
x.get(3,2,f['flowIdentity']).zero('eq',3,'end')
x.get(3,2,f['current']).const(4,2).cond('ne',3,4,'end')
x.const(3,72).cond('lt',0,3,'end').const(3,75).cond('gt',0,3,'end')
x.cond('ne',0,3,'passive').get(4,a,af['nameBox'])
x.invoke(TV,'getText',CS,[],[4],dest=4).invoke(OBJ,'toString',STR,[],[4],dest=4)
x.invoke(STR,'trim',STR,[],[4],dest=4).string(5,'[A-Za-z0-9][A-Za-z0-9-]{0,23}')
x.invoke(STR,'matches',Z,[STR],[4,5],dest=6).zero('ne',6,'valid')
x.string(4,'Use 1 to 24 letters, digits or hyphens. Start with a letter or digit.').put(4,1,pf['live'])
x.call('v',PSTATE,'refresh',V,[],[1]).ret()
x.label('valid').call('v',PSTATE,'saveName',V,[STR],[1,4]).const(3,2).go('start')
x.label('passive').add(3,0,-72)
x.label('start').put(3,1,pf['mode']).call('v',D,'checkCrypto',V,[],[2])
x.get(3,1,pf['authBusy']).zero('eq',3,'end').string(4,'Reading the paired mouse...')
x.call('v',PSTATE,'result',V,[STR],[1,4]).label('end').ret()

# Leaving the app cancels active mode. A hardware keyboard change can
# recreate the screen, so retain the same worker during configuration changes.
x=m(A,'onStop',V,[],6,4);a=5
x.call('super',ACT,'onStop',V,[],[a]).invoke(ACT,'isChangingConfigurations',Z,[],[a],dest=1).zero('ne',1,'end')
x.get(0,a,af['state']).get(1,0,pf['activity']).cond('ne',1,a,'end')
x.get(1,0,pf['mode']).const(2,2).cond('ne',1,2,'end')
x.get(2,0,pf['stop']).zero('eq',2,'pending').const(3,1).call('v',ATOMIC,'set',V,[Z],[2,3]).ret()
x.label('pending').get(1,0,pf['authBusy']).zero('eq',1,'end').get(1,0,pf['session']).zero('eq',1,'end')
x.call('v',D,'disconnect',V,[],[1]).label('end').ret()

x=m(A,'onDestroy',V,[],6,4);a=5
x.get(0,a,af['state']).get(1,0,pf['activity']).cond('ne',1,a,'end')
x.const(1,0).put(1,0,pf['activity']).invoke(ACT,'isChangingConfigurations',Z,[],[a],dest=2)
x.zero('ne',2,'end').get(2,0,pf['stop']).zero('eq',2,'ble').const(3,1)
x.call('v',ATOMIC,'set',V,[Z],[2,3]).label('ble').get(2,0,pf['session']).zero('eq',2,'end')
x.call('v',D,'disconnect',V,[],[2]).put(1,0,pf['session']).label('end')
x.call('super',ACT,'onDestroy',V,[],[a]).ret()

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
x=m(A,'find',V,[],7);a=6
x.invoke(A,'allowed',Z,[],[a],dest=1).zero('ne',1,'yes').get(0,a,af['state'])
x.string(1,'Allow Nearby devices, then tap Reconnect.').put(1,0,pf['status']).call('v',A,'refresh',V,[],[a])
x.string(0,'android.permission.BLUETOOTH_CONNECT').const(1,1).array(2,1,'[Ljava/lang/String;')
x.const(3,0).aput(0,2,3,True).call('v',ACT,'requestPermissions',V,['[Ljava/lang/String;',I],[a,2,1])
x.ret().label('yes').call('v',A,'scan',V,[],[a]).ret()
x=m(A,'onRequestPermissionsResult',V,[I,'[Ljava/lang/String;','[I'],7);a=3
x.call('super',ACT,'onRequestPermissionsResult',V,[I,'[Ljava/lang/String;','[I'],[3,4,5,6])
x.invoke(A,'allowed',Z,[],[a],dest=0).zero('eq',0,'end').call('v',A,'scan',V,[],[a]).label('end').ret()

# Only the user's named bonded mouse can start a GATT session. Product and
# public selector checks are required before the authentication feature read.
x=m(A,'scan',V,[],11);a=10
x.get(0,a,af['state']).get(1,0,pf['discoveryRunning']).zero('ne',1,'end')
x.get(1,0,pf['authBusy']).zero('ne',1,'end')
x.get(1,0,pf['session']).zero('eq',1,'new').call('v',D,'disconnect',V,[],[1])
x.const(1,0).put(1,0,pf['session'])
x.label('new').invoke(BA,'getDefaultAdapter',BA,[],[],kind='s',dest=1).zero('eq',1,'off')
x.invoke(BA,'isEnabled',Z,[],[1],dest=2).zero('eq',2,'off')
x.invoke(BA,'getBondedDevices',SET,[],[1],dest=1).invoke(SET,'iterator',IT,[],[1],kind='i',dest=1)
x.const(6,0).string(4,'MX Master 4')
x.label('loop').invoke(IT,'hasNext',Z,[],[1],kind='i',dest=2).zero('eq',2,'found')
x.invoke(IT,'next',OBJ,[],[1],kind='i',dest=2).cast(2,BD)
x.invoke(BD,'getName',STR,[],[2],dest=3).invoke(STR,'equalsIgnoreCase',Z,[STR],[4,3],dest=5)
x.zero('eq',5,'loop').zero('ne',6,'ambiguous').move(6,2,True).go('loop')
x.label('found').zero('eq',6,'none').new(7,D).call('d',D,'<init>',V,[PSTATE,STR],[7,0,4]).put(7,0,pf['session'])
x.call('v',D,'connect',V,[BD],[7,6]).ret()
x.label('off').string(1,'Turn on Bluetooth and tap Reconnect.').go('message')
x.label('ambiguous').string(1,'More than one mouse is named MX Master 4. Check the paired device names.').go('message')
x.label('none').string(1,'No paired device named MX Master 4. Check Bluetooth and tap Reconnect.')
x.label('message').put(1,0,pf['status']).call('v',A,'refresh',V,[],[a]).label('end').ret()
