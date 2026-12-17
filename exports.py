"""One-way, user-initiated diagnostics. No clipboard reads, remote content,
storage permission or file path supplied by the web page."""
CLIP=cls('android.content.ClipData')
CLIPS=cls('android.content.ClipboardManager')
INTENT=cls('android.content.Intent')
RESOLVER=cls('android.content.ContentResolver')
URI=cls('android.net.Uri')
OUT=cls('java.io.OutputStream')
TOAST=cls('android.widget.Toast')

x=m(A,'output',STR,[STR],11);a=9;cmd=10
x.get(0,a,af['state']).get(0,0,pf['dashboard'])
x.string(1,'summary').invoke(STR,'equals',Z,[OBJ],[1,cmd],dest=2).zero('eq',2,'full')
x.invoke(DASH,'summary',STR,[],[0],dest=3).string(7,'Summary copied.').go('copy')
x.label('full').invoke(DASH,'exportText',STR,[],[0],dest=3)
x.string(1,'copy').invoke(STR,'equals',Z,[OBJ],[1,cmd],dest=2).zero('eq',2,'intent').string(7,'All logs copied.')
x.label('copy').string(1,'clipboard').invoke(CTX,'getSystemService',OBJ,[STR],[a,1],dest=2).cast(2,CLIPS)
x.string(4,'Flow Probe diagnostics').invoke(CLIP,'newPlainText',CLIP,[CS,CS],[4,3],kind='s',dest=5)
x.call('v',CLIPS,'setPrimaryClip',V,[CLIP],[2,5]).ret(7,True)
x.label('intent').string(4,'text/plain').string(1,'share').invoke(STR,'equals',Z,[OBJ],[1,cmd],dest=2)
x.zero('eq',2,'file').new(5,INTENT).string(1,'android.intent.action.SEND').call('d',INTENT,'<init>',V,[STR],[5,1])
x.call('v',INTENT,'setType',INTENT,[STR],[5,4]).string(1,'android.intent.extra.TEXT')
x.call('v',INTENT,'putExtra',INTENT,[STR,STR],[5,1,3]).string(1,'Share Flow diagnostics')
x.invoke(INTENT,'createChooser',INTENT,[INTENT,CS],[5,1],kind='s',dest=6)
x.call('v',ACT,'startActivity',V,[INTENT],[a,6]).string(1,'').ret(1,True)
x.label('file').new(5,INTENT).string(1,'android.intent.action.CREATE_DOCUMENT').call('d',INTENT,'<init>',V,[STR],[5,1])
x.call('v',INTENT,'setType',INTENT,[STR],[5,4]).string(1,'android.intent.category.OPENABLE')
x.call('v',INTENT,'addCategory',INTENT,[STR],[5,1]).string(1,'android.intent.extra.TITLE').string(2,'Flow-Probe-logs.txt')
x.call('v',INTENT,'putExtra',INTENT,[STR,STR],[5,1,2]).const(6,1701)
x.call('v',ACT,'startActivityForResult',V,[INTENT,I],[a,5,6]).put(3,0,F(DASH,'pending',STR)).string(1,'').ret(1,True)

x=m(A,'closeLog',V,[OUT],3);a=1;stream=2
x.zero('eq',stream,'done').label('try').call('v',OUT,'close',V,[],[stream]).label('done').ret()
x.label('catch').emit('exception',0).ret()
x.tries=[('try','done','catch')]

x=m(A,'onActivityResult',V,[I,I,INTENT],14,4);a=10;request=11;status=12;data=13
x.call('super',ACT,'onActivityResult',V,[I,I,INTENT],[a,request,status,data])
x.const(0,1701).cond('ne',request,0,'done').get(1,a,af['state']).get(1,1,pf['dashboard'])
x.get(2,1,F(DASH,'pending',STR)).string(3,'').put(3,1,F(DASH,'pending',STR))
x.const(1,-1).cond('ne',status,1,'done').zero('eq',data,'done')
x.invoke(STR,'length',I,[],[2],dest=1).zero('eq',1,'error').const(5,0)
x.label('try').invoke(INTENT,'getData',URI,[],[data],dest=3).zero('eq',3,'error')
x.invoke(URI,'getScheme',STR,[],[3],dest=4).string(1,'content').invoke(STR,'equals',Z,[OBJ],[1,4],dest=1).zero('eq',1,'error')
x.invoke(CTX,'getContentResolver',RESOLVER,[],[a],dest=4).invoke(RESOLVER,'openOutputStream',OUT,[URI],[4,3],dest=5)
x.zero('eq',5,'error').string(1,'UTF-8').invoke(STR,'getBytes',BYTE,[STR],[2,1],dest=2)
x.call('v',OUT,'write',V,[BYTE],[5,2]).call('v',OUT,'close',V,[],[5]).string(6,'Log file saved.').go('show')
x.label('endtry').label('catch').emit('exception',1).call('v',A,'closeLog',V,[OUT],[a,5])
x.label('error').string(6,'Unable to save logs. Choose a writable folder and try again.')
x.label('show').const(1,0).invoke(TOAST,'makeText',TOAST,[CTX,CS,I],[a,6,1],kind='s',dest=2)
x.call('v',TOAST,'show',V,[],[2]).label('done').ret()
x.tries=[('try','endtry','catch')]
