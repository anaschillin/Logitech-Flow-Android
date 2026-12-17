x=m(D,'<init>',V,[PSTATE,STR],3,0x10001);x.call('d',OBJ,'<init>',V,[],[0]).put(1,0,f['state']).put(2,0,f['name']).ret()
x=m(D,'append',V,[STR],6);a=4;s=5;x.get(0,a,f['state']).new(1,SB).call('d',SB,'<init>',V,[],[1]).get(2,a,f['name']).invoke(SB,'append',SB,[STR],[1,2],dest=1).string(2,': ').invoke(SB,'append',SB,[STR],[1,2],dest=1).invoke(SB,'append',SB,[STR],[1,s],dest=1).invoke(SB,'toString',STR,[],[1],dest=1).call('v',PSTATE,'append',V,[STR],[0,1]).ret()



x=m(D,'number',V,[STR,I],7);a=4;s=5;v=6;x.new(0,SB).call('d',SB,'<init>',V,[],[0]).invoke(SB,'append',SB,[STR],[0,s],dest=0).invoke(SB,'append',SB,[I],[0,v],dest=0).invoke(SB,'toString',STR,[],[0],dest=0).log(a,0).ret()

x=m(D,'disconnect',V,[],5);a=4
x.get(2,a,f['authStage']).call('v',D,'clearAuth',V,[],[a])
x.zero('eq',2,'reset').string(2,'Mouse disconnected before its read finished. Reconnect on channel 3 and try again.')
x.call('v',D,'fail',V,[STR],[a,2]).label('reset').const(1,0).put(1,a,f['writing']).put(1,a,f['nextRead'])
x.get(0,a,f['gatt']).const(1,0).put(1,a,f['gatt']).put(1,a,f['ch']).put(1,a,f['feature']).put(1,a,f['hosts']).put(1,a,f['current']).put(1,a,f['ready']).put(1,a,f['ticks']).put(1,a,f['waiting']).put(1,a,f['attached']).put(1,a,f['identityFeature']).put(1,a,f['identityPending']).put(1,a,f['flowIdentity']).zero('eq',0,'end').label('try').call('v',BG,'close',V,[],[0]).label('done').label('end').string(1,'Away · Waiting for channel 3.').call('v',D,'status',V,[STR],[a,1]).ret().label('catch').emit('exception',0).go('end');x.tries=[('try','done','catch')]

# Initial connection is direct. Subsequent connections during Flow wait for the
# original bonded peripheral. A new GATT object invalidates late callbacks.
for method,auto in [('connect',0),('waitForDevice',1)]:
 x=m(D,method,V,[BD],12);a=10;d=11
 x.label('try').invoke(BD,'getBondState',I,[],[d],dest=1).const(2,12).cond('ne',1,2,'gone')
 x.invoke(BA,'getDefaultAdapter',BA,[],[],kind='s',dest=1).zero('eq',1,'off')
 x.invoke(BA,'isEnabled',Z,[],[1],dest=2).zero('eq',2,'off')
 x.call('v',D,'disconnect',V,[],[a]).const(0,0).put(0,a,f['hold'])
 if auto:
  x.string(0,'Away · Auto-reconnect on channel 3')
 else:
  x.msg(a,0,'Connecting to selected bonded device. Keep it awake.').string(0,'Connecting… Keep the device awake.')
 x.call('v',D,'status',V,[STR],[a,0]).put(d,a,f['device']).move(0,d,True).get(1,a,f['state'])
 x.const(2,auto).put(2,a,f['waiting']).new(3,C).call('d',C,'<init>',V,[D],[3,a])
 x.const(4,2).const(5,1).get(6,1,pf['handler'])
 x.call('range',BD,'connectGatt',BG,[CTX,Z,GC,I,I,HAND],[0,1,2,3,4,5,6]).result(0,True)
 x.put(0,a,f['gatt']).zero('ne',0,'end').string(0,'Could not connect. Wake the device and tap Reconnect.').go('message')
 x.label('off').string(0,'Turn on Bluetooth to reconnect.').go('message')
 x.label('gone').const(0,0).put(0,a,f['device']).string(0,'Pairing changed. Check Android Bluetooth settings.').go('message')
 x.label('tryend').label('catch').emit('exception',1).string(0,'Bluetooth unavailable. Check Nearby devices.')
 x.label('message').call('v',D,'status',V,[STR],[a,0]).label('end').ret()
 x.tries=[('try','tryend','catch')]

# Reattach a remembered bonded device when the Activity returns to the
# foreground.  Manual Easy-Switch changes close the old GATT handle, but keep
# the bonded device reference so returning to channel 3 can recover without
# removing/re-adding the tablet in Options+.
x=m(D,'reconnect',V,[],6);a=5
x.get(0,a,f['gatt']).zero('ne',0,'end').get(0,a,f['device']).zero('eq',0,'end').call('v',D,'connect',V,[BD],[a,0]).label('end').ret()

x=m(D,'query',V,[],7);a=6;x.get(0,a,f['ready']).zero('eq',0,'no').get(0,a,f['feature']).const(1,0x0b).const(2,0).const(3,0).zero('ne',0,'send').const(2,0x18).const(3,0x14).label('send').call('v',D,'send',V,[I,I,I,I],[a,0,1,2,3]).ret().label('no').msg(a,0,'Connect and subscribe first.').ret()

# Android can deliver an HID++ notification before the GATT write callback.
# Keep one next, read-only request and release it when the earlier write completes.

x=m(D,'send',V,[I,I,I,I],9);a=4;fi=5;fn=6;p0=7;p1=8
x.const(2,18).array(2,2,BYTE)
for offset,r in enumerate([fi,fn,p0,p1]):
 x.const(3,offset).aput(r,2,3)
x.get(0,a,f['writing']).zero('eq',0,'now').get(1,a,f['nextRead']).zero('ne',1,'end')
x.put(2,a,f['nextRead']).ret().label('now').call('v',D,'submit',V,[BYTE],[a,2]).label('end').ret()

x=m(D,'submit',V,[BYTE],9);a=7;payload=8
x.label('try').get(0,a,f['gatt']).get(1,a,f['ch']).zero('eq',0,'fail').zero('eq',1,'fail')
x.invoke(BC,'getProperties',I,[],[1],dest=3).mask(3,3,8).zero('eq',3,'noresp')
x.const(3,2).go('type').label('noresp').const(3,1).label('type').call('v',BC,'setWriteType',V,[I],[1,3])
x.invoke(BC,'setValue',Z,[BYTE],[1,payload],dest=4).zero('eq',4,'fail')
x.invoke(BG,'writeCharacteristic',Z,[BC],[0,1],dest=4).zero('eq',4,'fail')
x.const(2,1).put(2,a,f['writing']).ret().label('tryend').label('catch').emit('exception',2)
x.label('fail').call('v',D,'writeFailed',V,[],[a]).ret()
x.tries=[('try','tryend','catch')]

x=m(D,'writeFailed',V,[],4);a=3
x.get(1,a,f['hold']).zero('eq',1,'disconnect').const(0,0).put(0,a,f['requested'])
x.msg(a,0,'Channel request failed. Check the physical channel.').label('disconnect')
x.call('v',D,'disconnect',V,[],[a]).string(0,'Bluetooth request failed. Wake the device and tap Reconnect.')
x.call('v',D,'status',V,[STR],[a,0]).ret()

x=m(D,'writeComplete',V,[I],6);a=4;status=5
x.const(0,0).put(0,a,f['writing']).get(1,a,f['nextRead']).put(0,a,f['nextRead'])
x.zero('ne',status,'fail').zero('eq',1,'end').call('v',D,'submit',V,[BYTE],[a,1]).label('end').get(3,a,f['state']).zero('eq',3,'skipRefresh').call('v',PSTATE,'refresh',V,[],[3]).label('skipRefresh').ret()
x.label('fail').string(2,'GATT write status: ').call('v',D,'number',V,[STR,I],[a,2,status])
x.call('v',D,'writeFailed',V,[],[a]).ret()

# Accept host information only on an active subscription. A late notification
# from just before SetCurrentHost cannot restore the old live check mark.
x=m(D,'received',V,[BYTE],9);a=7;data=8
x.length(0,data).const(1,4).cond('lt',0,1,'end')
x.const(1,0).aget(2,data,1).mask(2,2,255).const(1,1).aget(3,data,1).mask(3,3,255)
x.mask(4,3,15).const(5,14).cond('ne',4,5,'non_auth').call('v',D,'authReply',V,[BYTE],[a,data])
x.const(0,0).call('s',ARR,'fill',V,[BYTE,'B'],[data,0]).ret()
x.label('non_auth').const(4,0x0c).cond('ne',3,4,'normalhost').call('v',D,'identityReply',V,[BYTE],[a,data]).ret()
x.label('normalhost').const(4,0x0b).cond('ne',3,4,'end')
x.get(4,a,f['hold']).zero('ne',4,'end').get(4,a,f['ready']).zero('eq',4,'end')
x.const(1,2).aget(4,data,1).mask(4,4,255).const(1,3).aget(5,data,1).mask(5,5,255)
x.zero('ne',2,'host').zero('eq',4,'unsupported').put(4,a,f['feature'])
x.string(0,'CHANGE_HOST feature index: ').call('v',D,'number',V,[STR,I],[a,0,4])
x.const(0,0).const(1,0x0b).call('v',D,'send',V,[I,I,I,I],[a,4,1,0,0]).ret()
x.label('host').get(0,a,f['feature']).cond('ne',0,2,'end')
x.const(0,3).cond('gt',4,0,'end').zero('eq',4,'end').cond('ge',5,4,'end')
x.put(4,a,f['hosts']).put(5,a,f['current']).add(5,5,1).put(5,a,f['lastChannel'])
x.const(0,0).put(0,a,f['requested']).put(0,a,f['ticks'])
x.string(0,'Host slots: ').call('v',D,'number',V,[STR,I],[a,0,4])
x.string(0,'Current channel: ').call('v',D,'number',V,[STR,I],[a,0,5])
x.get(1,a,f['isKeys']).zero('eq',1,'mouseOnly')
x.string(0,'Keyboard ready').call('v',D,'status',V,[STR],[a,0]).ret()
x.label('mouseOnly').string(0,'Reading mouse identity...').call('v',D,'status',V,[STR],[a,0])
x.call('v',D,'readIdentity',V,[],[a]).ret()
x.label('unsupported').string(0,'Easy-Switch is unsupported on this device.').call('v',D,'status',V,[STR],[a,0]).log(a,0)
x.label('end').ret()

x=m(C,'<init>',V,[D],2,0x10001);x.call('d',GC,'<init>',V,[],[0]).put(1,0,cf).ret()

x=m(C,'onConnectionStateChange',V,[BG,I,I],9);self=5;g=6;status=7;state=8;x.get(0,self,cf).get(1,0,f['gatt']).cond('ne',1,g,'end').string(2,'Connection status: ').call('v',D,'number',V,[STR,I],[0,2,status]).zero('ne',status,'disconnected').const(2,2).cond('ne',state,2,'disconnected').const(2,1).put(2,0,f['attached']).msg(0,2,'Connected. Discovering GATT services...').invoke(BG,'discoverServices',Z,[],[g],dest=1).zero('ne',1,'end').msg(0,2,'Service discovery could not start.').go('closed').label('disconnected').get(2,0,f['state']).get(2,2,pf['control']).invoke(CONTROL,'isActive',Z,[],[2],dest=2).zero('eq',2,'away').msg(0,2,'Bluetooth disconnected. The network session continues.').go('closed').label('away').msg(0,2,'Bluetooth disconnected.').label('closed').call('v',D,'disconnect',V,[],[0]).label('end').ret()

x=m(C,'onServicesDiscovered',V,[BG,I],13);self=10;g=11;status=12;x.get(0,self,cf).get(1,0,f['gatt']).cond('ne',1,g,'end').string(1,'Service discovery status: ').call('v',D,'number',V,[STR,I],[0,1,status]).zero('ne',status,'end').invoke(BG,'getServices',LIST,[],[g],dest=1).invoke(LIST,'iterator',IT,[],[1],kind='i',dest=1).string(2,'00010001-0000-1000-8000-011f2000046d').invoke(UUID,'fromString',UUID,[STR],[2],kind='s',dest=2);x.label('loop').invoke(IT,'hasNext',Z,[],[1],kind='i',dest=3).zero('eq',3,'notfound').invoke(IT,'next',OBJ,[],[1],kind='i',dest=3).cast(3,BS).invoke(BS,'getUuid',UUID,[],[3],dest=4).invoke(BS,'getCharacteristic',BC,[UUID],[3,2],dest=4).zero('eq',4,'loop').put(4,0,f['ch']).msg(0,3,'Logitech vendor HID++ characteristic found.').invoke(BC,'getProperties',I,[],[4],dest=3).string(5,'Characteristic properties: ').call('v',D,'number',V,[STR,I],[0,5,3]).mask(5,3,12).zero('eq',5,'notwritable').mask(5,3,48).zero('eq',5,'notwritable').const(5,1).invoke(BG,'setCharacteristicNotification',Z,[BC,Z],[g,4,5],dest=5).zero('eq',5,'fail').string(5,'00002902-0000-1000-8000-00805f9b34fb').invoke(UUID,'fromString',UUID,[STR],[5],kind='s',dest=5).invoke(BC,'getDescriptor',DESC,[UUID],[4,5],dest=5).zero('eq',5,'fail').const(6,2).array(6,6,BYTE).mask(7,3,16).zero('eq',7,'indicate').const(7,1).go('cccd').label('indicate').const(7,2).label('cccd').const(8,0).aput(7,6,8).invoke(DESC,'setValue',Z,[BYTE],[5,6],dest=7).zero('eq',7,'fail').invoke(BG,'writeDescriptor',Z,[DESC],[g,5],dest=7).zero('eq',7,'fail').msg(0,3,'Subscribing to vendor notifications.').ret().label('notfound').msg(0,3,'Vendor characteristic not found. This device/Android build may not expose it.').ret().label('notwritable').msg(0,3,'Vendor characteristic lacks write or notify/indicate access.').ret().label('fail').msg(0,3,'Could not enable vendor notifications.').label('end').ret()

x=m(C,'onDescriptorWrite',V,[BG,DESC,I],9);self=5;g=6;d=7;s=8;x.get(0,self,cf).get(1,0,f['gatt']).cond('ne',1,g,'end').string(1,'Notification subscription status: ').call('v',D,'number',V,[STR,I],[0,1,s]).zero('eq',s,'subscribed').msg(0,4,'Subscription failed. Wake the device on channel 3 and tap Reconnect.').string(4,'Wake the device on channel 3 and tap Reconnect.').call('v',D,'status',V,[STR],[0,4]).go('end').label('subscribed').const(1,1).put(1,0,f['ready']).msg(0,4,'Querying feature 0x1814 (read only).').call('v',D,'query',V,[],[0]).label('end').ret()

x=m(C,'onCharacteristicChanged',V,[BG,BC],7);self=4;g=5;ch=6;x.emit('sget',0,F(BUILD,'SDK_INT',I)).const(1,33).cond('ge',0,1,'end').get(0,self,cf).get(1,0,f['gatt']).cond('ne',1,g,'end').get(1,0,f['ch']).cond('ne',1,ch,'end').invoke(BC,'getValue',BYTE,[],[ch],dest=2).zero('eq',2,'end').call('v',D,'received',V,[BYTE],[0,2]).label('end').ret()

x=m(C,'onCharacteristicChanged',V,[BG,BC,BYTE],8);self=4;g=5;ch=6;data=7;x.get(0,self,cf).get(1,0,f['gatt']).cond('ne',1,g,'end').get(1,0,f['ch']).cond('ne',1,ch,'end').zero('eq',data,'end').call('v',D,'received',V,[BYTE],[0,data]).label('end').ret()

x=m(C,'onCharacteristicWrite',V,[BG,BC,I],8);self=4;g=5;ch=6;s=7
x.get(0,self,cf).get(1,0,f['gatt']).cond('ne',1,g,'end').get(1,0,f['ch']).cond('ne',1,ch,'end')
x.call('v',D,'writeComplete',V,[I],[0,s]).label('end').ret()
x=m(D,'readIdentity',V,[],6);a=5
x.get(0,a,f['ready']).zero('eq',0,'no').get(0,a,f['hosts']).zero('eq',0,'no').const(0,1).put(0,a,f['identityPending']).const(0,0).put(0,a,f['identityFeature']).const(1,12).const(2,3).call('v',D,'send',V,[I,I,I,I],[a,0,1,0,2]).ret().label('no').msg(a,0,'Identity query skipped: device not ready.').ret()
x=m(D,'identityReply',V,[BYTE],9);a=7;data=8
x.get(0,a,f['identityPending']).zero('eq',0,'end').const(1,0).aget(2,data,1).mask(2,2,255).const(3,1).cond('ne',0,3,'info').zero('ne',2,'end').const(1,2).aget(3,data,1).mask(3,3,255).zero('eq',3,'unsupported').put(3,a,f['identityFeature']).const(0,2).put(0,a,f['identityPending']).string(0,'Identity feature index: ').call('v',D,'number',V,[STR,I],[a,0,3]).const(0,0).const(1,12).call('v',D,'send',V,[I,I,I,I],[a,3,1,0,0]).ret().label('info').get(0,a,f['identityFeature']).cond('ne',0,2,'end').const(0,0).put(0,a,f['identityPending']).call('v',D,'rememberIdentity',V,[BYTE],[a,data]).ret().label('unsupported').const(0,0).put(0,a,f['identityPending']).string(0,'The mouse did not offer its identity. Tap Reconnect.').call('v',D,'status',V,[STR],[a,0]).label('end').ret()
