"""Connect the process-owned FlowControl to the Android state on the main looper."""
x=m(PSTATE,'flowControl',CONTROL,[],2);a=1
x.get(0,a,pf['control']).ret(0,True)

x=m(PSTATE,'note',V,[STR],5);a=3;s=4
x.get(0,a,pf['dashboard']).string(1,'Switching').call('v',DASH,'event',V,[STR,STR],[0,1,s])
x.call('v',PSTATE,'refresh',V,[],[a]).ret()

# A stale channel read or a Bluetooth write in progress must never be enough.
x=m(PSTATE,'mouseReady',Z,[],6);a=5
x.get(0,a,pf['session']).zero('eq',0,'no').get(1,0,f['flowIdentity']).zero('eq',1,'no')
x.get(1,0,f['current']).const(2,2).cond('ne',1,2,'no').const(2,0)
x.invoke(D,'canSwitch',Z,[I],[0,2],dest=1).ret(1).label('no').const(0,0).ret(0)

# Only a fresh channel read on the selected keyboard allows a local write.
# The last confirmed channel survives its expected disconnect for the layout
# offer. It cannot authorise a Bluetooth write or a live check mark.
x=m(PSTATE,'keyboardReady',Z,[],6);a=5
x.get(0,a,pf['keyboard']).zero('eq',0,'no').get(1,0,f['isKeys']).zero('eq',1,'no')
x.invoke(D,'channel',I,[],[0],dest=1).const(2,3).cond('ne',1,2,'no').const(2,0)
x.invoke(D,'canSwitch',Z,[I],[0,2],dest=1).ret(1).label('no').const(0,0).ret(0)

x=m(PSTATE,'keyboardLast',I,[],4);a=3
x.get(0,a,pf['keyboard']).zero('eq',0,'no').get(1,0,f['isKeys']).zero('eq',1,'no')
x.get(1,0,f['lastChannel']).ret(1).label('no').const(0,0).ret(0)

# Called only at the end of a matching local hover. No destination is accepted
# from the network, notification, overlay or preferences. Wire index 0 = PC 1.
x=m(PSTATE,'returnDevices',Z,[I],8);a=6;expected=7
x.zero('eq',expected,'no').get(0,a,pf['mode']).const(1,2).cond('ne',0,1,'no')
x.get(0,a,pf['discoveryRunning']).zero('eq',0,'no').get(0,a,pf['authBusy']).zero('ne',0,'no')
x.get(0,a,pf['stop']).zero('eq',0,'no').invoke(ATOMIC,'get',Z,[],[0],dest=1).zero('ne',1,'no')
x.invoke(PSTATE,'mouseReady',Z,[],[a],dest=1).zero('eq',1,'no')
x.get(0,a,pf['control']).get(1,0,F(CONTROL,'automatic',ATOMIC))
x.invoke(ATOMIC,'get',Z,[],[1],dest=2).zero('eq',2,'no')
x.get(1,0,F(CONTROL,'route',GATE)).invoke(GATE,'get',I,[],[1],dest=2).cond('ne',2,expected,'no')
x.get(1,a,pf['handoff']).invoke(GATE,'get',I,[],[1],dest=2).const(3,6).cond('ne',2,3,'no')
x.get(2,0,F(CONTROL,'both',Z)).zero('eq',2,'mouse')
x.invoke(PSTATE,'keyboardReady',Z,[],[a],dest=2).zero('eq',2,'no')
x.get(0,a,pf['keyboard']).const(1,0).invoke(D,'switchHost',Z,[I],[0,1],dest=2).zero('eq',2,'no')
x.label('mouse')
x.get(0,a,pf['session']).const(1,0).invoke(D,'switchHost',Z,[I],[0,1],dest=2).ret(2)
x.label('no').const(0,0).ret(0)

# Wait for exactly the devices previously selected. No address search or pairing.
for method in ('keepDevices','releaseWaiting'):
 x=m(PSTATE,method,V,[],6);a=5
 for slot in ('session','keyboard'):
  x.get(0,a,pf[slot]).zero('eq',0,slot)
  if method=='keepDevices':
   x.call('v',D,'maintainGatt',V,[],[0])
  else:
   x.get(1,0,f['waiting']).zero('eq',1,slot).get(1,0,f['hosts']).zero('ne',1,slot)
   x.call('v',D,'disconnect',V,[],[0])
  x.label(slot)
 x.ret()

# Auto-connect holds a pending Android GATT registration while the device is
# away. Only time out setup after a link exists, or once a switch was requested.
x=m(D,'maintainGatt',V,[],7);a=6
x.get(0,a,f['device']).zero('eq',0,'end').get(1,a,f['gatt']).zero('eq',1,'wait')
x.get(1,a,f['hold']).zero('ne',1,'watch')
x.get(1,a,f['attached']).zero('eq',1,'end')
x.get(1,a,f['hosts']).zero('eq',1,'watch').get(1,a,f['identityPending']).zero('ne',1,'watch')
x.get(1,a,f['writing']).zero('eq',1,'end')
x.label('watch').get(1,a,f['ticks']).add(1,1,1).put(1,a,f['ticks']).const(2,6).cond('lt',1,2,'end')
x.msg(a,2,'Bluetooth setup stalled. Retrying the selected device.')
x.call('v',D,'disconnect',V,[],[a])
x.label('wait').call('v',D,'waitForDevice',V,[BD],[a,0]).label('end').ret()
