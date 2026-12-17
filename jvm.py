"""Translate the small Java 8 subset used by Host.java into our DEX assembler.
The local JDK reads the class file. No downloads or third-party build tools.
Locals follow the operand stack. Java stack positions use DEX register words.
"""
import base64, re, subprocess, tempfile
from pathlib import Path
from peer_config import TEST_PC

def compile_host(root, output, tests=False, pc=TEST_PC):
    java=root/'java'
    exports=['--add-exports=java.base/jdk.internal.org.objectweb.asm'+x+'=ALL-UNNAMED'
             for x in ('','.tree','.tree.analysis','.util')]
    compiler=['java','-XX:-UsePerfData','-m','jdk.compiler/com.sun.tools.javac.Main']
    def run(args):
        subprocess.run(args, check=True, capture_output=False)
    # Compile a temporary copy so no configured address is written to the checkout.
    source = (java / "Host.java").read_text(encoding="utf-8")
    marker = 'static final String PC = "' + TEST_PC + '";'
    if source.count(marker) != 1:
        raise ValueError("Expected a single test PC address in Host.java")
    host = output / "Host.java"
    host.write_text(source.replace(marker, marker.replace(TEST_PC, pc)), encoding="utf-8")
    inputs = [host, java / "AuthWorker.java", java / "Dashboard.java"]
    if tests:
        inputs.extend([java / "HostTest.java", java / "DashboardTest.java"])
    run(compiler+['-source','8','-target','8','-Xlint:-options','-g:none','-d',str(output)]+list(map(str, inputs)))
    if tests:
        run(['java','-XX:-UsePerfData','-ea','-cp',str(output),'org.flowprobe.HostTest'])
        run(['java','-XX:-UsePerfData','-ea','-cp',str(output),'org.flowprobe.DashboardTest'])
        return
    run(compiler+exports+['-d',str(output),str(java/'ReadClass.java')])
    return ''.join(subprocess.check_output(['java','-XX:-UsePerfData',*exports,'-cp',str(output),'ReadClass',
                                    str(output/('org/flowprobe/'+name+'.class'))],text=True) for name in ('Host','Dashboard'))

def _signature(desc):
    args,ret=desc[1:].split(')')
    types=re.findall(r'\[*(?:L[^;]+;|[BSZJIFCD])',args)
    assert ''.join(types)==args
    return types,ret

def _words(t):return 2 if t in ('D','J') else 1

def translate(lines,asm):
    cls,clazz,m,F,T=[asm[k] for k in ('cls','clazz','m','F','T')]
    def ty(o):return o if o.startswith('[') else cls(o)
    def move(kind,d,s):
        assert 0<=d<256 and 0<=s<256
        x.emit('raw',{'I':2,'J':5,'L':5,'A':8}[kind]|d<<8,s)
    def wide(r,v):
        x.emit('raw',0x18|r<<8,*[(v>>sh)&65535 for sh in (0,16,32,48)])
    def end_method():
        if handlers:
            assert len({(handler,t) for start,end,handler,t in handlers})==1
            start,_,handler,t=handlers[0]
            assert t=='java/lang/Exception'
            x.tries=[(start,handlers[-1][1],handler)]
            x.catch_type=T(cls(t))
    handlers=[]
    for line in lines.splitlines():
        kind,*a=line.split()
        if kind=='CLASS':
            owner=cls(a[0]);clazz(owner,cls(a[1]));continue
        if kind=='FIELD':
            F(owner,*a);continue
        if kind=='METHOD':
            end_method()
            name,desc,nlocals,stack=a
            handlers=[];base=int(stack);last=int(nlocals)+base
            assert base<=15
            pars,ret=_signature(desc)
            ins=sum(map(_words,pars))+1
            x=m(owner,name,ret,pars,last+ins,0x10001 if name=='<init>' else 1)
            x.ins=ins
            n=0
            for tp in [owner]+pars:
                move('A' if tp[0] in 'L[' else 'J' if tp=='J' else 'I',base+n,last+n)
                n+=_words(tp)
            continue
        if kind=='CATCH':
            handlers.append(a);continue
        if kind=='LABEL':
            x.label(a[0])
            if a[0] in {entry[2] for entry in handlers}:x.emit('exception',0)
            continue
        assert kind=='OP'
        depth,op,*a=a
        d=int(depth)
        if op=='ACONST_NULL':x.const(d,0)
        elif op.startswith('ICONST_'):x.const(d,-1 if op.endswith('_M1') else int(op[-1]))
        elif op.startswith('LCONST_'):wide(d,int(op[-1]))
        elif op in ('BIPUSH','SIPUSH'):x.const(d,int(a[0]))
        elif op=='LDC':
            if a[0]=='S':x.string(d,base64.b64decode(a[1][1:]).decode())
            elif a[0]=='I':x.const(d,int(a[1]))
            elif a[0]=='J':wide(d,int(a[1]))
            else:raise ValueError(line)
        elif op in ('ALOAD','ILOAD','LLOAD'):move(op[0],d,base+int(a[0]))
        elif op in ('ASTORE','ISTORE','LSTORE'):move(op[0],base+int(a[0]),d-(2 if op[0]=='L' else 1))
        elif op=='NEW':x.new(d,ty(a[0]))
        elif op=='DUP':move(a[0],d,d-1)
        elif op in ('POP','POP2'):pass
        elif op=='CHECKCAST':x.cast(d-1,ty(a[0]))
        elif op=='INSTANCEOF':x.instance(d-1,d-1,ty(a[0]))
        elif op=='GETFIELD':x.get(d-1,d-1,F(ty(a[0]),*a[1:]))
        elif op=='PUTFIELD':
            src=d-_words(a[2]);x.put(src,src-1,F(ty(a[0]),*a[1:]))
        elif op.startswith('INVOKE'):
            c,n,desc=a
            k={'INVOKESTATIC':'s','INVOKEVIRTUAL':'v','INVOKEINTERFACE':'i','INVOKESPECIAL':'d'}[op]
            assert k!='d' or n=='<init>'
            params,r=_signature(desc)
            cnt=sum(map(_words,params))+(k!='s');start=d-cnt
            if cnt>5:k={'v':'range','d':'drange'}[k]
            x.call(k,ty(c),n,r,params,range(start,d))
            if r=='J':x.emit('resultwide',start)
            elif r!='V':x.result(start,r[0] in 'L[')
        elif op.startswith('IF_'):x.cond(op[-2:].lower(),d-2,d-1,a[0])
        elif op.startswith('IF'):
            cond={'IFNULL':'eq','IFNONNULL':'ne'}.get(op,op[-2:].lower())
            x.zero(cond,d-1,a[0])
        elif op=='GOTO':x.go(a[0])
        elif op=='RETURN':x.ret()
        elif op in ('ARETURN','IRETURN'):x.ret(d-1,op=='ARETURN')
        elif op=='LRETURN':x.emit('raw',0x10|(d-2)<<8)
        elif op=='ATHROW':x.emit('raw',0x27|(d-1)<<8)
        elif op=='NEWARRAY':
            assert a==['8']
            x.array(d-1,d-1,'[B')
        elif op=='ARRAYLENGTH':x.length(d-1,d-1)
        elif op=='BALOAD':x.aget(d-2,d-2,d-1)
        elif op=='BASTORE':x.aput(d-1,d-3,d-2)
        elif op=='IINC':
            loc=base+int(a[0]);assert -128<=int(a[1])<128
            x.add(loc,loc,int(a[1]))
        elif op in ('I2B','I2S','I2C','I2L','L2I','INEG'):
            dst=d-(2 if op=='L2I' else 1)
            x.emit('raw',{'I2B':0x8d,'I2C':0x8e,'I2S':0x8f,'I2L':0x81,'L2I':0x84,'INEG':0x7b}[op]|dst<<8|dst<<12)
        elif op in ('LCMP','LADD','LSUB','LMUL','LDIV'):
            x.emit('raw',{'LCMP':0x31,'LADD':0x9b,'LSUB':0x9c,'LMUL':0x9d,'LDIV':0x9e}[op]|(d-4)<<8,(d-4)|(d-2)<<8)
        elif op in ('IADD','ISUB','IMUL','IDIV','IREM','IAND','IOR','IXOR','ISHL','ISHR','IUSHR'):
            num=0x90+('IADD','ISUB','IMUL','IDIV','IREM','IAND','IOR','IXOR','ISHL','ISHR','IUSHR').index(op)
            x.emit('raw',num|(d-2)<<8,(d-2)|(d-1)<<8)
        else:raise ValueError((x.key,line))
    end_method()

def inject(asm):
    with tempfile.TemporaryDirectory() as work:
        translate(compile_host(asm['P'],Path(work),pc=asm['PC_IP']),asm)
