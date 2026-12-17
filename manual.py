"""Local Easy-Switch for dashboard actions and guarded mouse edge return.
Targets use wire indexes 0..2. Nothing here opens sockets or reads key material.
"""
# A channel status of zero in the UI means unknown, never channel 1.
x=m(D,'channel',I,[],4);a=3
for member in ('gatt','ch','ready','feature','hosts'):
 x.get(0,a,f[member]).zero('eq',0,'no')
x.get(1,a,f['current']).const(2,0).cond('lt',1,2,'no').cond('ge',1,0,'no')
x.const(2,3).cond('gt',0,2,'no').get(2,a,f['hold']).zero('ne',2,'no')
x.add(1,1,1).ret(1).label('no').const(0,0).ret(0)

x=m(D,'canSwitch',Z,[I],6);a=4;t=5
x.invoke(D,'channel',I,[],[a],dest=0).zero('eq',0,'no')
x.const(2,0).cond('lt',t,2,'no').get(0,a,f['hosts']).cond('ge',t,0,'no')
for member in ('writing','nextRead','identityPending','authStage'):
 x.get(0,a,f[member]).zero('ne',0,'no')
x.const(0,1).ret(0).label('no').const(0,0).ret(0)

x=m(D,'switchHost',Z,[I],8);a=6;t=7
x.invoke(D,'canSwitch',Z,[I],[a,t],dest=0).zero('eq',0,'no')
x.get(0,a,f['current']).cond('eq',0,t,'ok')
# Invalidate the previous channel until a new host query confirms it.
x.get(0,a,f['feature']).const(1,0x1b).const(2,0).const(3,1).put(3,a,f['hold'])
x.put(2,a,f['hosts']).put(2,a,f['flowIdentity'])
x.call('v',D,'send',V,[I,I,I,I],[a,0,1,t,2])
x.get(1,a,f['writing']).zero('eq',1,'no')
x.add(1,t,1).put(1,a,f['requested']).string(2,'Requested channel: ').call('v',D,'number',V,[STR,I],[a,2,1])
x.string(2,'Switch requested · Awaiting confirmation').call('v',D,'status',V,[STR],[a,2])
x.label('ok').const(0,1).ret(0).label('no').const(0,0).ret(0)

# Both handles must be ready before sending a linked request. Each GATT write
# is independent and a dropped device is never silently counted as success.
x=m(A,'manual',STR,[I,I],13);a=10;role=11;t=12
x.get(0,a,af['state']).get(1,0,pf['session']).get(2,0,pf['keyboard']).get(3,0,pf['dashboard'])
x.invoke(A,'allowed',Z,[],[a],dest=4).zero('eq',4,'unavailable')
x.get(4,0,pf['authBusy']).zero('ne',4,'unavailable').const(5,1).const(6,2).const(7,3)
x.cond('lt',role,5,'unavailable').cond('gt',role,7,'unavailable')
x.cond('eq',role,6,'checkKeys').zero('eq',1,'unavailable')
x.invoke(D,'canSwitch',Z,[I],[1,t],dest=4).zero('eq',4,'unavailable')
x.label('checkKeys').cond('eq',role,5,'preflight').zero('eq',2,'unavailable')
x.invoke(D,'canSwitch',Z,[I],[2,t],dest=4).zero('eq',4,'unavailable')
x.label('preflight').get(4,0,pf['handoff']).invoke(GATE,'get',I,[],[4],dest=8)
x.cond('gt',8,6,'unavailable').cond('ne',8,6,'label').invoke(GATE,'compareAndSet',Z,[I,I],[4,6,5],dest=8).zero('eq',8,'unavailable')
x.label('label').string(4,'Switch both to channel ').cond('eq',role,7,'log')
x.string(4,'Switch mouse to channel ').cond('eq',role,5,'log').string(4,'Switch keyboard to channel ')
x.label('log').add(8,t,1).invoke(INT,'toString',STR,[I],[8],kind='s',dest=8)
x.invoke(STR,'concat',STR,[STR],[4,8],dest=8).call('v',DASH,'append',V,[STR],[3,8])
# Send the keyboard first. Keep the pointer on the tablet if that write is refused.
x.cond('eq',role,5,'mouse').invoke(D,'switchHost',Z,[I],[2,t],dest=4).zero('eq',4,'failed')
x.label('mouse').cond('eq',role,6,'done').invoke(D,'switchHost',Z,[I],[1,t],dest=4).zero('eq',4,'failed')
x.label('done').string(4,'Switch requested. Check the device LEDs.').ret(4,True)
x.label('failed').string(4,'Switch failed. Check each device before retrying.').call('v',DASH,'append',V,[STR],[3,4]).ret(4,True)
x.label('unavailable').string(4,'Wait for a ready Bluetooth connection on each selected device.').ret(4,True)

# Keep history across Connect on an away card only when Android resolved the
# same bonded peripheral in the same role. Never copy connection or write state.
x=m(D,'restoreChannels',V,[D,BD],6);a=3;previous=4;selected=5
x.zero('eq',previous,'end').get(0,previous,f['isKeys']).get(1,a,f['isKeys']).cond('ne',0,1,'end')
x.get(0,previous,f['device']).zero('eq',0,'end')
x.invoke(BD,'equals',Z,[OBJ],[selected,0],dest=1).zero('eq',1,'end')
for key in ('lastChannel','requested'):
 x.get(0,previous,f[key]).put(0,a,f[key])
x.label('end').ret()

# Only the chosen, already bonded, peripheral may be used. Never log aliases.
x=m(A,'scan',V,[I],14);a=12;keys=13
x.get(0,a,af['state']).get(1,0,pf['authBusy']).zero('ne',1,'end')
x.get(10,0,pf['dashboard']).zero('ne',keys,'keyboard')
x.get(4,10,F(DASH,'mouse',STR)).get(1,0,pf['session']).string(9,'Mouse').go('reset')
x.label('keyboard').get(4,10,F(DASH,'keyboard',STR)).get(1,0,pf['keyboard']).string(9,'Keyboard')
x.label('reset').move(8,1,True).zero('eq',1,'new').call('v',D,'disconnect',V,[],[1])
x.label('new').new(7,D).call('d',D,'<init>',V,[PSTATE,STR],[7,0,9]).put(keys,7,f['isKeys'])
x.zero('ne',keys,'setKeys').put(7,0,pf['session']).go('adapter')
x.label('setKeys').put(7,0,pf['keyboard'])
x.label('adapter').label('try').invoke(BA,'getDefaultAdapter',BA,[],[],kind='s',dest=1).zero('eq',1,'off')
x.invoke(BA,'isEnabled',Z,[],[1],dest=2).zero('eq',2,'off')
x.invoke(BA,'getBondedDevices',SET,[],[1],dest=1).invoke(SET,'iterator',IT,[],[1],kind='i',dest=1)
x.const(6,0)
x.label('loop').invoke(IT,'hasNext',Z,[],[1],kind='i',dest=2).zero('eq',2,'found')
x.invoke(IT,'next',OBJ,[],[1],kind='i',dest=2).cast(2,BD)
x.invoke(BD,'getName',STR,[],[2],dest=3).invoke(STR,'equalsIgnoreCase',Z,[STR],[4,3],dest=5)
x.zero('eq',5,'loop').zero('ne',6,'ambiguous').move(6,2,True).go('loop')
x.label('found').zero('eq',6,'none').call('v',D,'restoreChannels',V,[D,BD],[7,8,6])
x.call('v',D,'connect',V,[BD],[7,6]).ret()
x.label('tryend').label('catch').emit('exception',1).string(1,'Bluetooth unavailable. Check Nearby devices permission.').go('message')
x.label('off').string(1,'Turn on Bluetooth and reconnect.').go('message')
x.label('ambiguous').string(1,'Duplicate paired names. Choose a unique name.').go('message')
x.label('none').string(1,'No match. Check the paired name in Settings.')
x.label('message').call('v',D,'status',V,[STR],[7,1]).call('v',D,'append',V,[STR],[7,1])
x.label('end').ret()
x.tries=[('try','tryend','catch')]

# Initial selection (2) queries both exact paired names after a single
# permission grant. A refresh (0 or 1) re-reads only the chosen device.
x=m(A,'selectDevices',V,[I],8);a=6;keys=7
x.const(1,2).cond('ne',keys,1,'one')
x.const(1,0).call('v',A,'scan',V,[I],[a,1])
x.const(1,1).call('v',A,'scan',V,[I],[a,1]).ret()
x.label('one').get(0,a,af['state']).zero('ne',keys,'keyboard')
x.get(1,0,pf['session']).go('check')
x.label('keyboard').get(1,0,pf['keyboard'])
x.label('check').zero('eq',1,'scan').const(2,0)
x.invoke(D,'canSwitch',Z,[I],[1,2],dest=3).zero('eq',3,'scan')
x.put(2,1,f['hosts']).put(2,1,f['flowIdentity']).put(2,1,f['ticks'])
x.string(3,'Reading current channel…').call('v',D,'status',V,[STR],[1,3])
x.call('v',D,'query',V,[],[1]).ret()
x.label('scan').call('v',A,'scan',V,[I],[a,keys]).ret()

x=m(A,'find',V,[I],8);a=6;keys=7
x.invoke(A,'allowed',Z,[],[a],dest=1).zero('ne',1,'yes').get(0,a,af['state'])
x.put(keys,a,af['wantKeys']).string(1,'Allow Nearby devices, then reconnect.').put(1,0,pf['status']).put(1,0,pf['keyboardStatus'])
x.call('v',A,'refresh',V,[],[a]).string(0,'android.permission.BLUETOOTH_CONNECT').const(1,1).array(2,1,'[Ljava/lang/String;')
x.const(3,0).aput(0,2,3,True).call('v',ACT,'requestPermissions',V,['[Ljava/lang/String;',I],[a,2,1]).ret()
x.label('yes').call('v',A,'selectDevices',V,[I],[a,keys]).ret()

x=m(A,'onRequestPermissionsResult',V,[I,'[Ljava/lang/String;','[I'],7);a=3
x.call('super',ACT,'onRequestPermissionsResult',V,[I,'[Ljava/lang/String;','[I'],[3,4,5,6])
x.const(0,1).cond('ne',4,0,'end')
x.invoke(A,'allowed',Z,[],[a],dest=0).zero('eq',0,'end').get(1,a,af['wantKeys'])
x.call('v',A,'selectDevices',V,[I],[a,1]).label('end').ret()
