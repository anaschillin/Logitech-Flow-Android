"""Exercise the Android motion callback's generated instructions with synthetic events."""
import unittest
import build as b


def motion(gate=3, source=8194, action=7, name='MX Master 4', default_result=1):
    fn = next(c for k,c in b.defs.items() if k[:2]==(b.A, 'dispatchGenericMotionEvent'))
    labels = {op[1]:i for i,op in enumerate(fn.ops) if op[0]=='label'}
    regs = [None]*fn.regs
    state = {b.pf['handoff']:object()}
    event = object()
    regs[-2:] = [{b.af['state']:state}, event]
    pc = forwarded = 0
    while pc < len(fn.ops):
        kind,*args = fn.ops[pc]
        pc += 1
        if kind=='label':
            continue
        if kind in ('const','string'):
            regs[args[0]] = args[1]
        elif kind=='field':
            put,d,r,f = args
            assert not put
            regs[d] = regs[r][f]
        elif kind=='call':
            mode,(owner,method,_,_),rr = args
            v=[regs[r] for r in rr]
            if method=='get' and owner==b.GATE:
                ret=gate
            elif method=='isFromSource':
                ret=(source & v[1])==v[1]
            elif method=='getActionMasked':
                ret=action
            elif method=='getDevice':
                ret=None if name is None else object()
            elif method=='getName':
                ret=name
            elif method=='equalsIgnoreCase':
                ret=v[0].lower()==v[1].lower()
            elif method=='compareAndSet':
                ret=gate==v[1]
                if ret:gate=v[2]
            elif method=='dispatchGenericMotionEvent':
                assert mode=='super' and v[1] is event
                ret=default_result
                forwarded+=1
            else:raise AssertionError(method)
        elif kind=='result':
            regs[args[0]]=ret
        elif kind in ('if','ifz'):
            op,reg,*rest=args
            if kind=='ifz':same=regs[reg] is None or regs[reg]==0
            else:same=regs[reg]==regs[rest[0]]
            assert op in ('eq','ne')
            if same==(op=='eq'):pc=labels[rest[-1]]
        elif kind=='ret':
            return gate,forwarded,regs[args[0]]
        else:raise AssertionError(kind)
    raise AssertionError("Missing return")


class DirectionTests(unittest.TestCase):
    def test_detects_hover_after_reply(self):
        self.assertEqual(motion(),(4,1,1))
        self.assertEqual(motion(source=8194,action=2,name='mx master 4 mouse',default_result=0),(4,1,0))

    def test_ignores_touch_other_mice_and_scroll(self):
        for kwargs in ({'source':4098},{'action':8},{'name':None},{'name':'Other Mouse'},{'name':'MX Keys B'}):
            self.assertEqual(motion(**kwargs),(3,1,1))

    def test_no_motion_credit_before_reply_or_after_consumption(self):
        for phase in (0,1,2,4,5):
            self.assertEqual(motion(gate=phase),(phase,1,1))

    def test_no_pointer_or_keyboard_injection(self):
        names={x[1] for x in b.mm}
        self.assertFalse(names & {'injectInputEvent','sendKeySync','sendPointerSync','getX','getY','setPointerCapture','getPrimaryClip','getPrimaryClipDescription'})
        self.assertTrue({'compareAndSet','dispatchGenericMotionEvent','edgePacket'} <= names)

    def test_arm_not_saved(self):
        self.assertNotIn('putBoolean',{x[1] for x in b.mm})
        handlers=next(c for k,c in b.defs.items() if k[:2]==(b.A,'command'))
        self.assertIn(('string',2,'arm'),handlers.ops)
        self.assertIn(('string',2,'disarm'),handlers.ops)
        self.assertEqual(len([o for o in handlers.ops if o[0]=='call' and o[2][:2]==(b.GATE,'compareAndSet')]),2)
