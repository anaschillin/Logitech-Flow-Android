"""Independent structural check on the subset of DEX used by this build.
Does not replace verification on ART.
"""
import struct


def validate(d):
    def read(fmt,off):return struct.unpack_from('<'+fmt,d,off)
    def u32(off):return read('I',off)[0]
    def uleb(off):
        n=0
        for k in range(5):
            v=d[off];off+=1;n|=(v&127)<<(7*k)
            if v<128:return n,off
        raise ValueError('invalid ULEB')
    def string(off):
        units,pos=uleb(off)
        val=d[pos:d.index(b'\0',pos)].decode('utf8')
        assert len(val.encode('utf-16le'))==units*2
        return val
    ns,so,nt,to,np,po,nf,fo,nm,mo,nc,co=read('12I',56)
    names=[string(u32(so+i*4)) for i in range(ns)]
    types=[names[u32(to+i*4)] for i in range(nt)]
    assert names==sorted(set(names)) and types==sorted(set(types))
    def proto(i):
        _,ret,lst=read('III',po+12*i)
        return types[ret],tuple(types[x] for x in read(str(u32(lst))+'H',lst+4)) if lst else ()
    def method(i):
        cl,pr,n=read('HHI',mo+8*i)
        return (types[cl],names[n],*proto(pr))
    methods=[method(i) for i in range(nm)]
    def nwords(params):return sum(2 if t in ('D','J') else 1 for t in params)
    def walk(ref,off):
        assert off%4==0
        regs,ins,outs,tries,_,size=read('4HII',off)
        assert ins==1+nwords(ref[3]) and regs>=ins
        code=read(str(size)+'H',off+16)
        pos=0;bounds=set();branches=set();previous=None
        while pos<size:
            w=code[pos];op=w&255;a=w>>8;l=a&15;h=a>>4
            bounds.add(pos)
            idx=code[pos+1] if pos+1<size else 0
            arg=();length=1
            if op in (2,5,8):
                arg=(a,idx);length=2
                if op==5:arg+=(a+1,idx+1)
            elif op in (1,7,0x21,0x7b,0x81,0x82,0x84,0x8d,0x8e,0x8f):
                arg=(l,h)
            elif op in (0xa,0xb,0xc):
                assert previous and previous!='V' and op==(0xb if previous in ('J','D') else 0xc if previous[0] in 'L[' else 0xa)
                arg=(a,a+1) if op==0xb else (a,)
            elif op==0xe:assert ref[2]=='V'
            elif op in (0xd,0xf,0x10,0x11,0x27):arg=(a,)
            elif op in (0x13,0x14,0x16,0x17,0x18,0x1a,0x1c,0x1f,0x22,0x60):
                arg=(a,);length={0x14:3,0x17:3,0x18:5}.get(op,2)
                if op==0x1a:assert idx<ns
                if op in (0x1c,0x1f,0x22):assert idx<nt
                if op==0x60:assert idx<nf
                if op in (0x16,0x17,0x18):arg+=(a+1,)
            elif op in (0x20,0x23,0xd5) or 0x52<=op<=0x5f:
                arg=(l,h);length=2
                if 0x52<=op<=0x5f:
                    assert idx<nf
                    t=types[read('H',fo+8*idx+2)[0]]
                    suffix=2 if t[0] in 'L[' else {'I':0,'J':1,'Z':3,'B':4,'C':5,'S':6}[t]
                    assert (op-0x52)%7==suffix
            elif op==0x29 or 0x32<=op<=0x3d:
                if op!=0x29:arg=(l,h) if op<0x38 else (a,)
                length=2;assert idx
                branches.add(pos+idx-(65536 if idx>=32768 else 0))
            elif op==0x31 or 0x44<=op<=0x51 or 0x90<=op<=0x9e:
                arg=(a,idx&255,idx>>8);length=2
            elif 0xd8<=op<=0xe2:
                length=2;arg=(a,idx&255)
            elif 0x6e<=op<=0x72 or 0x74<=op<=0x78:
                length=3;callee=methods[idx];packed=code[pos+2]
                if op<0x74:arg=tuple((packed>>(4*i))&15 for i in range(4))+(l,);arg=arg[:h]
                else:arg=tuple(range(packed,packed+a))
                assert len(arg)==nwords(callee[3])+(op not in (0x71,0x77)) and len(arg)<=outs
            else:raise ValueError((ref,hex(op),pos))
            assert all(r<regs for r in arg),(ref,pos,arg)
            previous=callee[2] if 0x6e<=op<=0x78 else None
            pos+=length
        assert pos==size and branches<=bounds
        if tries:
            assert tries==1
            at=off+16+2*size+2*(size%2)
            start,n,delta=read('IHH',at)
            assert start in bounds and start+n in bounds and delta==1
            count,pos=uleb(at+8);assert count==1
            typed,pos=uleb(pos);assert typed in (0,1)
            if typed:
                t,pos=uleb(pos);assert types[t]=='Ljava/lang/Exception;'
            handler,pos=uleb(pos)
            assert handler in bounds and code[handler]&255==13
        return len(bounds)
    defined=set();total=0;classes=set()
    for i in range(nc):
        idx,_,_,_,_,_,p,_=read('8I',co+i*32)
        cl=types[idx];classes.add(cl)
        st,p=uleb(p);inst,p=uleb(p);direct,p=uleb(p);virtual,p=uleb(p)
        assert st==0
        for _ in range(inst):_,p=uleb(p);_,p=uleb(p)
        for count in (direct,virtual):
            num=0
            for _ in range(count):
                diff,p=uleb(p);num+=diff;access,p=uleb(p);off,p=uleb(p)
                ref=methods[num]
                assert ref[0]==cl and ref not in defined
                assert (ref[1]=='<init>')==bool(access&65536)
                total+=walk(ref,off);defined.add(ref)
    assert set(k for k in methods if k[0] in classes)==defined
    assert {'probe','handshake','sendToPC','receiveFrame'}<={k[1] for k in defined if k[0]=='Lorg/flowprobe/Host;'}
    assert not any('HostTest' in t or 'ReadClass' in t for t in types)
    print('PASS: checked',len(defined),'packaged methods and',total,'instructions including register ranges, references, branches and handlers.')
