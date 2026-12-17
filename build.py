#!/usr/bin/env python3
# Offline proof-of-concept assembler; no proprietary code or assets.
import struct as st, hashlib as h, zlib, zipfile, io, datetime, os, sys
from pathlib import Path
P=Path(__file__).resolve().parent
O=Path(sys.argv[1]) if len(sys.argv)>1 else P/'flow-probe.apk'
def u16(*a):return st.pack('<'+'H'*len(a),*a)
def u32(*a):return st.pack('<'+'I'*len(a),*a)
def leb(x):
 b=bytearray()
 while x>127:b.append((x&127)|128);x>>=7
 return bytes(b+bytes([x]))
def cls(s):return 'L'+s.replace('.','/')+';'
A=cls('org.flowprobe.MainActivity'); C=cls('org.flowprobe.Callback'); ACT=cls('android.app.Activity'); CTX=cls('android.content.Context'); BUN=cls('android.os.Bundle'); OBJ=cls('java.lang.Object'); STR=cls('java.lang.String'); CS=cls('java.lang.CharSequence'); V='V'; I='I'; Z='Z'; BYTE='[B'; VIEW=cls('android.view.View'); VG=cls('android.view.ViewGroup'); LL=cls('android.widget.LinearLayout'); SV=cls('android.widget.ScrollView'); TV=cls('android.widget.TextView'); BTN=cls('android.widget.Button'); CLICK=cls('android.view.View$OnClickListener'); BD=cls('android.bluetooth.BluetoothDevice'); BA=cls('android.bluetooth.BluetoothAdapter'); BG=cls('android.bluetooth.BluetoothGatt'); GC=cls('android.bluetooth.BluetoothGattCallback'); BC=cls('android.bluetooth.BluetoothGattCharacteristic'); BS=cls('android.bluetooth.BluetoothGattService'); DESC=cls('android.bluetooth.BluetoothGattDescriptor'); UUID=cls('java.util.UUID'); LIST=cls('java.util.List'); SET=cls('java.util.Set'); IT=cls('java.util.Iterator'); HAND=cls('android.os.Handler'); LOOP=cls('android.os.Looper'); ARR=cls('java.util.Arrays'); BUILD=cls('android.os.Build$VERSION'); INT=cls('java.lang.Integer'); SB=cls('java.lang.StringBuilder')
strings=set(); types=set(); protos=set(); methods=set(); fields=set(); defs={}; classes={}
def S(s): strings.add(s);return s
def T(t):types.add(t);S(t);return t
def M(c,n,r,*p):
 T(c);S(n);T(r);[T(i) for i in p]; sh=''.join(x[0] if x[0] not in '[L' else 'L' for x in (r,*p));S(sh);protos.add((r,p)); x=(c,n,r,p);methods.add(x);return x
def F(c,n,t):T(c);T(t);S(n);x=(c,n,t);fields.add(x);return x
def clazz(c,s,interfaces=()):T(c);T(s);[T(x) for x in interfaces];classes[c]=(s,interfaces,[])

from samples import read_samples
from peer_config import TEST_PC, build_pc
PC_IP = build_pc() if __name__ == "__main__" else TEST_PC
SAMPLE_ID, SAMPLES = read_samples(P, is_build=(__name__ == '__main__'))
APP=cls('android.app.Application')
PSTATE=cls('org.flowprobe.FlowState')
D=cls('org.flowprobe.Session')
RUN=cls('java.lang.Runnable')
WINDOW=cls('android.view.Window')
ATOMIC=cls('java.util.concurrent.atomic.AtomicBoolean')
GATE=cls('java.util.concurrent.atomic.AtomicInteger')
clazz(A,ACT,(CLICK,))
clazz(C,GC)
clazz(D,OBJ)
clazz(PSTATE,APP)
cf=F(C,'owner',D)
f={n:F(D,n,t) for n,t in [
    ('gatt',BG),('ch',BC),('feature',I),('hosts',I),('current',I),('ready',I),('device',BD),
    ('state',PSTATE),('name',STR),('ticks',I),('hold',I),('identityFeature',I),
    ('identityPending',I),('flowIdentity',BYTE)]}
pf={n:F(PSTATE,n,t) for n,t in [
    ('session',D),('handler',HAND),('activity',A),('history',STR),('status',STR),
    ('saved',STR),('live',STR),('mode',I),('authBusy',I),('stop',ATOMIC),
    ('hostName',STR),('discoveryRunning',I),('handoff',GATE)]}
af={n:F(A,n,t) for n,t in [('state',PSTATE),('status',TV),('saved',TV),('live',TV),
    ('log',TV),('savedBtn',BTN),('liveBtn',BTN),('stopBtn',BTN),('connectBtn',BTN),('hostBtn',BTN),('armBtn',BTN),('forgetBtn',BTN),('profile',TV),('forgetArmed',I),('nameBox',cls('android.widget.EditText'))]}
class Code:
 def __init__(self,c,n,r,p,regs,access=1):
  self.key=M(c,n,r,*p);self.regs=regs;self.ins=len(p)+(0 if access&8 else 1);self.access=access;self.ops=[];self.out=0;defs[self.key]=self;classes[c][2].append(self)
 def emit(self,*args):self.ops.append(args);return self
 def label(self,n):return self.emit('label',n)
 def const(self,r,v):return self.emit('const',r,v)
 def string(self,r,v):return self.emit('string',r,S(v))
 def new(self,r,t):return self.emit('new',r,T(t))
 def cast(self,r,t):return self.emit('cast',r,T(t))
 def move(self,d,s,obj=False):return self.emit('move',d,s,obj)
 def result(self,r,obj=False):return self.emit('result',r,obj)
 def call(self,kind,c,n,r,p,regs):
  self.out=max(self.out,len(regs));return self.emit('call',kind,M(c,n,r,*p),tuple(regs))
 def get(self,d,o,field):return self.emit('field',False,d,o,field)
 def put(self,d,o,field):return self.emit('field',True,d,o,field)
 def ret(self,r=None,obj=False):return self.emit('ret',r,obj)
 def cond(self,op,r,s,l):return self.emit('if',op,r,s,l)
 def zero(self,op,r,l):return self.emit('ifz',op,r,l)
 def go(self,l):return self.emit('goto',l)
 def array(self,d,n,t):return self.emit('array',d,n,T(t))
 def aput(self,v,a,i,obj=False):return self.emit('aput',v,a,i,obj)
 def aget(self,v,a,i):return self.emit('aget',v,a,i)
 def length(self,d,a):return self.emit('length',d,a)
 def add(self,d,s,k):return self.emit('lit',0xd8,d,s,k)
 def mask(self,d,s,k):return self.emit('mask',d,s,k)
 def instance(self,d,s,t):return self.emit('instance',d,s,T(t))
 def log(self,a,r):return self.call('v',A if self.key[0]==A else D,'append',V,[STR],[a,r])
 def msg(self,a,r,s):return self.string(r,s).log(a,r)
 def invoke(self,c,n,r,p,regs,kind='v',dest=None):
  self.call(kind,c,n,r,p,regs)
  if dest is not None:self.result(dest,r.startswith(('L','[')))
  return self
# concise helpers
m=lambda c,n,r,p,regs,access=1:Code(c,n,r,p,regs,access)
def ui(c,receiver,layout,text,tmp=0):
 c.new(tmp,TV).call('d',TV,'<init>',V,[CTX],[tmp,receiver]).string(tmp+1,text).call('v',TV,'setText',V,[CS],[tmp,tmp+1]).call('v',VG,'addView',V,[VIEW],[layout,tmp]);return c
def button(c,a,layout,r,tmp,text,ident=None,tag=None):
 c.new(r,BTN).call('d',BTN,'<init>',V,[CTX],[r,a]).string(tmp,text).call('v',TV,'setText',V,[CS],[r,tmp]);
 if ident is not None:c.const(tmp,ident).call('v',VIEW,'setId',V,[I],[r,tmp])
 c.call('v',VIEW,'setOnClickListener',V,[CLICK],[r,a]).call('v',VG,'addView',V,[VIEW],[layout,r]);return c
def vertical(c,a,r,tmp):return c.new(r,LL).call('d',LL,'<init>',V,[CTX],[r,a]).const(tmp,1).call('v',LL,'setOrientation',V,[I],[r,tmp])

HOST=cls('org.flowprobe.Host')
import jvm
jvm.inject(globals())
for module in ('screen','auth_probe','bluetooth','discovery'):
 exec(compile((P/(module+'.py')).read_text(encoding='utf-8'),module+'.py','exec'))
# Dex file writer. All references are sorted as specified by the DEX format.
ss=sorted(strings); si={s:i for i,s in enumerate(ss)}; tt=sorted(types,key=si.get); ti={t:i for i,t in enumerate(tt)}
pp=sorted(protos,key=lambda p:(ti[p[0]],tuple(ti[x] for x in p[1]))); pi={p:i for i,p in enumerate(pp)}
mm=sorted(methods,key=lambda m:(ti[m[0]],si[m[1]],pi[(m[2],m[3])])); mi={m:i for i,m in enumerate(mm)}
ff=sorted(fields,key=lambda f:(ti[f[0]],si[f[1]],ti[f[2]])); fi={f:i for i,f in enumerate(ff)}
cc=sorted(classes,key=ti.get)
def words(op,labels=None,pc=0):
 k,*a=op
 if k=='raw':return a
 if k=='label':return []
 if k=='const':
  r,v=a
  if -32768<=v<=32767:return [0x13|r<<8,v&65535]
  return [0x14|r<<8,v&65535,(v>>16)&65535]
 if k=='class':r,t=a;return [0x1c|r<<8,ti[t]]
 if k=='exception':return [0x0d|a[0]<<8]
 if k=='wide':r,v=a;return [0x16|r<<8,v&65535]
 if k=='wide32':r,v=a;return [0x17|r<<8,v&65535,(v>>16)&65535]
 if k=='resultwide':return [0x0b|a[0]<<8]
 if k=='addint':d,l,r=a;return [0x90|d<<8,l|r<<8]
 if k=='subint':d,l,r=a;return [0x91|d<<8,l|r<<8]
 if k=='addlong':d,l,r=a;return [0x9b|d<<8,l|r<<8]
 if k=='cmplong':d,l,r=a;return [0x31|d<<8,l|r<<8]
 if k=='float':d,s=a;return [0x82|d<<8|s<<12]
 if k=='agetobj':v,a,i=a;return [0x46|v<<8,a|i<<8]
 if k=='string':r,s=a;return [0x1a|r<<8,si[s]]
 if k=='new':r,t=a;return [0x22|r<<8,ti[t]]
 if k=='cast':r,t=a;return [0x1f|r<<8,ti[t]]
 if k=='move':d,s,obj=a;return [(0x07 if obj else 0x01)|d<<8|s<<12]
 if k=='result':r,obj=a;return [(0x0c if obj else 0x0a)|r<<8]
 if k=='call':kind,m,rr=a; assert all(0<=i<16 for i in rr);n=len(rr)
 if k=='call':
  if kind in ('range','drange'):assert tuple(range(rr[0],rr[0]+n))==rr;return [(0x74 if kind=='range' else 0x76)|n<<8,mi[m],rr[0]]
  assert n<=5; regs=rr+(0,)*(5-n);c,d,e,f,g=regs
  return [{'v':0x6e,'super':0x6f,'d':0x70,'s':0x71,'i':0x72}[kind]|n<<12|g<<8,mi[m],c|d<<4|e<<8|f<<12]
 if k=='sget':r,f=a;return [0x60|r<<8,fi[f]]
 if k=='field':put,d,o,field=a;t=field[2];return [(0x59 if put else 0x52)+(2 if t[0] in 'L[' else {'I':0,'J':1,'Z':3,'B':4,'C':5,'S':6}[t])|d<<8|o<<12,fi[field]]
 if k=='ret':r,obj=a;return [0x0e if r is None else (0x11 if obj else 0x0f)|r<<8]
 if k in ('if','ifz'):
  if k=='if':op,r,s,l=a;word=0x32+['eq','ne','lt','ge','gt','le'].index(op)|r<<8|s<<12
  else:op,r,l=a;word=0x38+['eq','ne','lt','ge','gt','le'].index(op)|r<<8
  offset=0 if labels is None else labels[l]-pc;assert labels is None or (offset!=0 and -32768<=offset<=32767);return [word,offset&65535]
 if k=='goto':l=a[0];offset=0 if labels is None else labels[l]-pc;assert labels is None or (offset!=0 and -32768<=offset<=32767);return [0x29,offset&65535]
 if k=='array':d,n,t=a;return [0x23|d<<8|n<<12,ti[t]]
 if k=='aput':v,a,i,obj=a;return [(0x4d if obj else 0x4f)|v<<8,a|i<<8]
 if k=='aget':v,a,i=a;return [0x48|v<<8,a|i<<8]
 if k=='length':d,a=a;return [0x21|d<<8|a<<12]
 if k=='lit':op,d,s,val=a;return [op|d<<8,s|(val&255)<<8]
 if k=='mask':d,s,val=a;return [0xd5|d<<8|s<<12,val&65535]
 if k=='instance':d,s,t=a;return [0x20|d<<8|s<<12,ti[t]]
 raise ValueError(op)
def code_bytes(c):
 labels={};pos=0
 for op in c.ops:
  if op[0]=='label':
   assert op[1] not in labels, (c.key, op[1])
   labels[op[1]]=pos
  else:pos+=len(words(op))
 out=[]
 for op in c.ops:out.extend(words(op,labels,len(out)))
 tries=getattr(c,'tries',[]); result=u16(c.regs,c.ins,c.out,len(tries))+u32(0,len(out))+u16(*out)
 if tries:
  assert len(tries)==1
  start,end,handler=map(labels.get,tries[0]); assert start<end<=handler and end-start<65536
  if len(out)%2:result+=u16(0)
  entry=leb(1)+leb(ti[c.catch_type]) if hasattr(c,'catch_type') else leb(0)
  result+=u32(start)+u16(end-start,1)+leb(1)+entry+leb(handler)
 return result
def dex():
 hdr=112; so=hdr;to=so+4*len(ss);po=to+4*len(tt);fo=po+12*len(pp);mo=fo+8*len(ff);co=mo+8*len(mm);do=co+32*len(cc)
 b=bytearray(do); maps=[(0,1,0),(1,len(ss),so),(2,len(tt),to),(3,len(pp),po),(4,len(ff),fo),(5,len(mm),mo),(6,len(cc),co)]
 def align():b.extend(b'\0'*((-len(b))%4))
 def data(raw,aligned=False):
  if aligned:align()
  o=len(b);b.extend(raw);return o
 def patch(o,raw):b[o:o+len(raw)]=raw
 lists=sorted(set(p[1] for p in pp if p[1])|set(tuple(sorted(classes[c][1],key=ti.get)) for c in cc if classes[c][1]),key=lambda p:tuple(ti[x] for x in p));tl={():0}
 for l in lists:tl[l]=data(u32(len(l))+u16(*(ti[x] for x in l)),True)
 if lists:maps.append((0x1001,len(lists),tl[lists[0]]))
 offs=[]
 for s in ss:offs.append(data(leb(len(s.encode('utf-16le'))//2)+s.encode('utf8')+b'\0'))
 maps.append((0x2002,len(ss),offs[0]));patch(so,u32(*offs));patch(to,u32(*(si[x] for x in tt)))
 for i,(r,p) in enumerate(pp):short=''.join(x[0] if x[0] not in '[L' else 'L' for x in (r,*p));patch(po+i*12,u32(si[short],ti[r],tl[p]))
 for i,(c,n,t) in enumerate(ff):patch(fo+i*8,u16(ti[c],ti[t])+u32(si[n]))
 for i,(c,n,r,p) in enumerate(mm):patch(mo+i*8,u16(ti[c],pi[(r,p)])+u32(si[n]))
 offsets={}
 for k in sorted(defs,key=mi.get):offsets[k]=data(code_bytes(defs[k]),True)
 maps.append((0x2001,len(offsets),min(offsets.values())))
 cd=[]
 for c in cc:
  parent,interfaces,decl=classes[c];fl=[f for f in ff if f[0]==c]; direct=sorted((m for m in decl if m.key[1]=='<init>'),key=lambda m:mi[m.key]);virtual=sorted((m for m in decl if m.key[1]!='<init>'),key=lambda m:mi[m.key]);raw=bytearray(leb(0)+leb(len(fl))+leb(len(direct))+leb(len(virtual)));prev=0
  for f in fl:idx=fi[f];raw+=leb(idx-prev)+leb(1);prev=idx
  for group in (direct,virtual):
   prev=0
   for m in group:idx=mi[m.key];raw+=leb(idx-prev)+leb(m.access)+leb(offsets[m.key]);prev=idx
  cd.append(data(raw))
  patch(co+cc.index(c)*32,u32(ti[c],1,ti[parent],tl[tuple(sorted(interfaces,key=ti.get))],0xffffffff,0,cd[-1],0))
 maps.append((0x2000,len(cd),cd[0]));align();mapoff=len(b);maps.append((0x1000,1,mapoff));maps.sort(key=lambda t:t[2]);b.extend(u32(len(maps))+b''.join(u16(t,0)+u32(n,o) for t,n,o in maps));
 patch(0,b'dex\n035\0'+b'\0'*24+u32(len(b),112,0x12345678,0,0,mapoff,len(ss),so,len(tt),to,len(pp),po,len(ff),fo,len(mm),mo,len(cc),co,len(b)-do,do));patch(12,h.sha1(b[32:]).digest());patch(8,u32(zlib.adler32(b[12:])&0xffffffff));return bytes(b)
# Binary Android XML manifest. No resource table or proprietary assets required.
NS='http://schemas.android.com/apk/res/android'; NA=0xffffffff
res={'name':0x01010003,'label':0x01010001,'exported':0x01010010,'minSdkVersion':0x0101020c,'targetSdkVersion':0x01010270,'versionCode':0x0101021b,'versionName':0x0101021c,'allowBackup':0x01010280,'theme':0x01010000,'foregroundServiceType':0x01010599}
# Android resource IDs in sorted order; all resource names first.
xmlstr=list(sorted(res,key=res.get)); chunks=[]
def xs(s):
 if s not in xmlstr:xmlstr.append(s)
 return xmlstr.index(s)
def chunk(t,header,body):return u16(t,8+len(header))+u32(8+len(header)+len(body))+header+body
def node(t,body):return chunk(t,u32(0,NA),body)
def start(name,attrs=[]):
 a=[]
 for android,n,v in attrs:
  ns=xs(NS) if android else NA;nameidx=xs(n)
  if isinstance(v,bool):raw=NA;typ=18;data=0xffffffff if v else 0
  elif isinstance(v,int):raw=NA;typ=16;data=v
  elif isinstance(v,tuple):raw=NA;typ,data=v
  else:raw=xs(v);typ=3;data=raw
  a.append((res.get(n,0) if android else 0,u32(ns,nameidx,raw)+u16(8)+bytes([0,typ])+u32(data)))
 chunks.append(node(0x102,u32(NA,xs(name))+u16(20,20,len(a),0,0,0)+b''.join(v for _,v in sorted(a,key=lambda t:t[0]))))
def end(name):chunks.append(node(0x103,u32(NA,xs(name))))
def manifest():
 chunks.append(node(0x100,u32(xs('android'),xs(NS))))
 start('manifest',[(False,'package','org.flowprobe.authprobe'),(True,'versionCode',16),(True,'versionName','0.16')]);start('uses-sdk',[(True,'minSdkVersion',31),(True,'targetSdkVersion',34)]);end('uses-sdk');
 for permission in ['BLUETOOTH_CONNECT','INTERNET']:
  start('uses-permission',[(True,'name','android.permission.'+permission)]);end('uses-permission')
 start('application',[(True,'name','org.flowprobe.FlowState'),(True,'label','Flow Probe'),(True,'allowBackup',False)]);start('activity',[(True,'name','org.flowprobe.MainActivity'),(True,'exported',True)]);start('intent-filter');start('action',[(True,'name','android.intent.action.MAIN')]);end('action');start('category',[(True,'name','android.intent.category.LAUNCHER')]);end('category');end('intent-filter');end('activity');end('application');end('manifest');chunks.append(node(0x101,u32(xs('android'),xs(NS))))
 # UTF16 pool; XML resource map only covers initial attribute names.
 data=bytearray();offs=[]
 for s in xmlstr:offs.append(len(data));data+=u16(len(s))+s.encode('utf-16le')+u16(0)
 data+=b'\0'*((-len(data))%4);pool=chunk(1,u32(len(xmlstr),0,0,28+4*len(xmlstr),0),u32(*offs)+data);rm=chunk(0x180,b'',u32(*(res[x] for x in xmlstr[:len(res)])));body=pool+rm+b''.join(chunks);return chunk(3,b'',body)
# APK signature scheme v2; development signing key stored OUTSIDE distributed archive.
def sign(raw):
 from cryptography import x509
 from cryptography.hazmat.primitives import hashes,serialization
 from cryptography.hazmat.primitives.asymmetric import rsa,padding
 from cryptography.x509.oid import NameOID
 keyfile=Path(os.environ.get('FLOW_SIGNING_KEY',str(P/'debug-key.pem')))
 if keyfile.exists():key=serialization.load_pem_private_key(keyfile.read_bytes(),None)
 else:
  key=rsa.generate_private_key(public_exponent=65537,key_size=2048);keyfile.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));os.chmod(keyfile,0o600)
 name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Flow Probe development')]);certfile=keyfile.with_suffix('.crt')
 if certfile.exists():cert=x509.load_pem_x509_certificate(certfile.read_bytes())
 else:
  now=datetime.datetime.now(datetime.timezone.utc);cert=x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(days=1)).not_valid_after(now+datetime.timedelta(days=3650)).sign(key,hashes.SHA256());certfile.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
 e=raw.rfind(b'PK\x05\x06');cd=st.unpack_from('<I',raw,e+16)[0];parts=[raw[:cd],raw[cd:e],raw[e:]];dig=[]
 for part in parts:
  for i in range(0,len(part),1048576):p=part[i:i+1048576];dig.append(h.sha256(b'\xa5'+u32(len(p))+p).digest())
 digest=h.sha256(b'\x5a'+u32(len(dig))+b''.join(dig)).digest();lp=lambda x:u32(len(x))+x;alg=u32(0x103);sd=lp(lp(alg+lp(digest)))+lp(lp(cert.public_bytes(serialization.Encoding.DER)))+lp(b'');sig=key.sign(sd,padding.PKCS1v15(),hashes.SHA256());pub=key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo);value=lp(lp(lp(sd)+lp(lp(alg+lp(sig)))+lp(pub)));pair=st.pack('<Q',4+len(value))+u32(0x7109871a)+value;size=len(pair)+24;block=st.pack('<Q',size)+pair+st.pack('<Q',size)+b'APK Sig Block 42';end=bytearray(raw[e:]);st.pack_into('<I',end,16,cd+len(block));return raw[:cd]+block+raw[cd:e]+end
if __name__=='__main__':
 tmp=io.BytesIO()
 with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('AndroidManifest.xml',manifest());z.writestr('classes.dex',dex())
 O.write_bytes(sign(tmp.getvalue()));print(f'{O}: {O.stat().st_size} bytes; SHA-256 {h.sha256(O.read_bytes()).hexdigest()}')
