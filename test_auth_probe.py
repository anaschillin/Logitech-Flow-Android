"""Exercise actual assembler operations using only synthetic unit IDs and secrets.
The mock models a small subset of JVM operations, not Android's DEX runtime."""
import base64
import hashlib
import struct
import unittest
import build as b
from types import SimpleNamespace
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

class Buffer:
    def __init__(self, data):
        self.data = data
        self.pos = 0
    def put(self, value):
        if isinstance(value, int):
            value = bytes([value & 255])
        end = self.pos + len(value)
        if end > len(self.data):
            raise ValueError("overflow")
        self.data[self.pos:end] = value
        self.pos = end
        return self

class Fake:
    def __init__(self, fields=None):
        self.fields = dict(fields or {})
        self.messages = []
        self.requests = []
        self.copied = None

def signed(v, bits):
    return v - (1 << bits) if v & (1 << (bits-1)) else v

class VM:
    def run(self, name, owner, *args):
        owners=(b.A,) if name=='manual' else (b.PSTATE,) if name in ('returnDevices','mouseReady','keyboardReady','keyboardLast') else (b.D,b.AW)
        method = next(m for k,m in b.defs.items() if k[0] in owners and k[1]==name)
        regs=[0]*method.regs
        regs[method.regs-method.ins:]=[owner,*args]
        ops=method.ops
        labels={o[1]:i for i,o in enumerate(ops) if o[0]=='label'}
        i=0; result=None; pending_error=None
        while i<len(ops):
            op,*a=ops[i]; i+=1
            if op=='label': continue
            if op=='const': regs[a[0]]=a[1]
            elif op=='string': regs[a[0]]=a[1]
            elif op=='exception': regs[a[0]]=pending_error
            elif op=='instance':
                d,r,t=a
                assert t==b.BADTAG
                regs[d]=isinstance(regs[r],InvalidTag)
            elif op in ('addint','subint'):
                d,l,r=a
                regs[d]=regs[l]+regs[r] if op=='addint' else regs[l]-regs[r]
            elif op=='array': regs[a[0]]=bytearray(regs[a[1]])
            elif op=='field':
                put,d,o,f=a
                if put: regs[o].fields[f]=regs[d]
                else: regs[d]=regs[o].fields.get(f,0)
            elif op=='length': regs[a[0]]=len(regs[a[1]])
            elif op=='aput':
                v,array,index,obj=a
                regs[array][regs[index]]=regs[v]&255
            elif op=='aget': regs[a[0]]=signed(regs[a[1]][regs[a[2]]],8)
            elif op=='lit':
                opcode,d,r,v=a
                if opcode==0xe2: regs[d]=(regs[r]&0xffffffff)>>v
                elif opcode==0xd8: regs[d]=regs[r]+v
                else: raise AssertionError(opcode)
            elif op=='mask':
                d,r,v=a;regs[d]=regs[r]&signed(v&65535,16)
            elif op=='if':
                op2,r,z,label=a
                l,h=regs[r],regs[z]
                if {'eq':lambda:l==h,'ne':lambda:l!=h,'ge':lambda:l>=h,'lt':lambda:l<h,'gt':lambda:l>h,'le':lambda:l<=h}[op2]():i=labels[label]
            elif op=='ifz':
                op2,r,label=a
                if (op2=='eq' and not regs[r]) or (op2=='ne' and regs[r]):i=labels[label]
            elif op=='goto':i=labels[a[0]]
            elif op=='new':
                dest,kind=a
                if kind==b.SB:regs[dest]=[]
                elif kind in (b.KEYSPEC,b.GCM):regs[dest]=SimpleNamespace()
                else:raise AssertionError(kind)
            elif op=='call':
                kind,(typ,func,out,params),rr=a
                v=[regs[r] for r in rr]
                if typ==b.BUFFER:
                    if func=='wrap':result=Buffer(v[0])
                    elif func=='allocate':result=Buffer(bytearray(v[0]))
                    elif func=='put':result=v[0].put(v[1])
                    elif func=='putInt':result=v[0].put(struct.pack('>I',v[1]&0xffffffff))
                    elif func=='getShort':result=struct.unpack_from('>h',v[0].data,v[1])[0]
                    elif func=='getInt':result=struct.unpack_from('>i',v[0].data,v[1])[0]
                    elif func=='array':result=v[0].data
                    else:raise AssertionError(func)
                elif typ==b.A and func=='allowed':result=True
                elif typ==b.BD and func=='equals':result=v[0]==v[1]
                elif typ==b.PSTATE and func in ('mouseReady','keyboardReady','keyboardLast'):result=self.run(func,*v)
                elif typ in (b.GATE,b.ATOMIC):
                    if func=='get':result=v[0].value
                    elif func=='compareAndSet':
                        result=(v[0].value==v[1])
                        if result:v[0].value=v[2]
                    else:raise AssertionError(func)
                elif typ==b.DASH and func=='append':v[0].messages.append(v[1])
                elif typ==b.STR and func=='concat':result=v[0]+v[1]
                elif typ==b.INT and func=='toString':result=str(v[0])
                elif typ==b.STR and func=='getBytes':result=bytearray(v[0].encode(v[1]))
                elif typ==b.STR and func=='equals': result=v[0]==v[1]
                elif typ==b.B64 and func=='decode': result=bytearray(base64.b64decode(v[0],validate=True))
                elif typ==b.ARR and func=='copyOf': result=v[0][:v[1]]
                elif typ==b.ARR and func=='copyOfRange': result=v[0][v[1]:v[2]]
                elif typ==b.GCM:
                    assert v[1]==128
                    v[0].iv=bytes(v[2])
                elif typ==b.KEYSPEC:
                    assert v[2]=='AES'
                    v[0].key=bytes(v[1])
                elif typ==b.CIPHER:
                    if func=='getInstance':
                        assert v[0]=='AES/GCM/NoPadding'
                        result=SimpleNamespace()
                    elif func=='init':
                        assert v[1]==2
                        v[0].key=v[2].key;v[0].iv=v[3].iv
                    elif func=='doFinal':
                        try:
                            result=bytearray(AESGCM(v[0].key).decrypt(v[0].iv,bytes(v[1]),None))
                            self.last_plain=result
                        except InvalidTag as e:
                            pending_error=e
                            i=labels[method.tries[0][2]]
                    else:raise AssertionError(func)
                elif typ==b.AW:
                    if func=='report':v[0].messages.append(v[1])
                    else:result=self.run(func,*v)
                elif typ==b.SB:
                    if func=='<init>':result=None
                    elif func=='append':v[0].append(str(v[1]));result=v[0]
                    elif func=='toString':result=''.join(v[0])
                    else:raise AssertionError(func)
                elif typ==b.INT and func=='toUnsignedString':result=str(v[0]&0xffffffff)
                elif typ==b.MD:
                    if func=='isEqual':result=v[0]==v[1]
                    elif func=='getInstance':result=hashlib.new(v[0].replace('-',''))
                    elif func=='digest':result=bytearray(v[0].copy().digest()) if not v[1] else bytearray(hashlib.sha256(v[1]).digest())
                    else:raise AssertionError(func)
                elif typ==b.ARR and func=='fill':
                    v[0][:]=bytes([v[1]&255])*len(v[0])
                elif typ==b.SYS and func=='arraycopy':
                    v[2][v[3]:v[3]+v[4]]=v[0][v[1]:v[1]+v[4]]
                elif typ==b.D:
                    if func in ('channel','canSwitch','switchHost','makeSelector','validateMouse','rememberIdentity','identityReply','authReply','readIdentity','number'):result=self.run(func,*v)
                    elif func in ('status','append','fail'):v[0].messages.append(v[1])
                    elif func=='submit':v[0].requests.append(tuple(v[1][:4]))
                    elif func=='writeFailed':v[0].messages.append('failed')
                    elif func=='send':
                        v[0].requests.append(tuple(v[1:]))
                        if v[2]==0x1b:
                            if hasattr(self,'order'):self.order.append(v[0])
                            if not getattr(v[0],'refuse',False):v[0].fields[b.f['writing']]=1
                    elif func=='beginAuthScan':v[0].copied=bytes(v[1])
                    elif func=='clearAuth':v[0].fields[b.f['authStage']]=0
                    else:raise AssertionError(func)
                else:raise AssertionError((typ,func))
            elif op=='result':regs[a[0]]=result
            elif op=='ret':return regs[a[0]] if a[0] is not None else None
            else:raise AssertionError(op)
        raise AssertionError('no return')

def reference_candidate(model,unit,secret):
    assert len(secret)==32
    def buf(data):
        n=len(data)
        return bytes([1,2*n+1,1,2*n+1,33])+b'DefaultAllocator'+data
    return hashlib.sha256(struct.pack('>II',model,unit)+buf(secret.hex().encode('ascii'))+buf(b'')).digest()

class AuthTests(unittest.TestCase):
    def setUp(self):
        self.vm=VM()
        self.owner=Fake({b.f['current']:2})
        self.unit=0xfedcba98
        msg=bytearray(18)
        msg[3:7]=self.unit.to_bytes(4,'big')
        msg[9:11]=bytes.fromhex('b042')
        self.vm.run('rememberIdentity',self.owner,msg)
        self.secret=bytes(range(32))
    def test_actual_assembler_identity_and_selector(self):
        self.assertEqual(self.owner.fields[b.f['flowIdentity']],bytes.fromhex('0002b042fedcba98'))
        self.assertEqual(self.vm.run('makeSelector',self.owner).hex(),'579a2e8ad39a83e70d26f8ca780d10c0d43d0a04f0557dc248d0c5c42c862d51')
    def test_actual_assembler_candidate_matches_independent_reference(self):
        actual=self.vm.run('candidateKey',self.owner,bytearray(self.secret))
        self.assertEqual(actual,reference_candidate(0x2b042,self.unit,self.secret))
        nonce=bytes(range(12))
        blob=AESGCM(actual).encrypt(nonce,b'synthetic discovery payload',None)
        self.assertEqual(AESGCM(actual).decrypt(nonce,blob,None),b'synthetic discovery payload')
        with self.assertRaises(InvalidTag):
            AESGCM(actual).decrypt(nonce,blob[:-1]+bytes([blob[-1]^1]),None)
    def test_reply_read_only_and_ordered(self):
        self.owner.fields[b.f['authStage']]=1
        self.owner.fields[b.f['authInput']]=bytearray(32)
        root=bytearray(18);root[1]=14;root[2]=6;root[4]=1
        self.vm.run('authReply',self.owner,root)
        self.assertEqual(self.owner.requests,[(6,14,0,0)])
        first=bytearray([6,14])+bytearray(self.secret[:16])
        second=bytearray([6,30])+bytearray(self.secret[16:])
        self.vm.run('authReply',self.owner,second)
        self.assertIsNone(self.owner.copied)
        self.vm.run('authReply',self.owner,first)
        self.assertEqual(self.owner.requests,[(6,14,0,0),(6,30,0,0)])
        self.vm.run('authReply',self.owner,second)
        self.assertEqual(self.owner.copied,self.secret)
    def test_only_manual_and_local_return_switch_and_no_raw_dump(self):
        senders={k[:2] for k,c in b.defs.items() if any(
            op[0]=='call' and op[2][:2]==(b.D,'switchHost') for op in c.ops)}
        self.assertEqual(senders,{(b.A,'manual'),(b.PSTATE,'returnDevices')})
        for key,method in b.defs.items():
            if key[0]==b.D and key[1]=='received':
                self.assertFalse(any(o[0]=='call' and o[2][:2]==(b.ARR,'toString') for o in method.ops))

if __name__=='__main__':
    unittest.main()
