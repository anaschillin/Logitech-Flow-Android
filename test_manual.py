"""Drive the actual generated switch guard with synthetic GATT state."""
import unittest
from types import SimpleNamespace
import build as b
from test_auth_probe import Fake, VM

class SwitchTests(unittest.TestCase):
    def setUp(self):
        self.vm=VM()
        self.vm.order=[]

    def device(self, **overrides):
        values=dict(gatt=1,ch=1,ready=1,feature=14,hosts=3,current=2)
        values.update(overrides)
        return Fake({b.f[k]:v for k,v in values.items()})

    def test_all_channels_and_both_roles(self):
        for is_keys in (0,1):
            for channel in range(3):
                d=self.device(current=(channel+1)%3,isKeys=is_keys)
                self.assertEqual(self.vm.run('switchHost',d,channel),1)
                self.assertEqual(d.requests,[(14,0x1b,channel,0)])
                self.assertEqual(self.vm.run('channel',d),0)
                self.assertFalse(self.vm.run('switchHost',d,channel))
                self.assertEqual(len(d.requests),1)

    def test_same_channel_is_noop(self):
        for n in range(3):
            d=self.device(current=n)
            self.assertEqual(self.vm.run('channel',d),n+1)
            self.assertTrue(self.vm.run('switchHost',d,n))
            self.assertFalse(d.requests)

    def test_unavailable_or_busy_never_sends(self):
        for field in ('ch','gatt','ready','feature','hosts','writing','identityPending','authStage','nextRead','hold'):
            d=self.device(**{field:0 if field in ('ch','gatt','ready','feature','hosts') else 1})
            self.assertFalse(self.vm.run('switchHost',d,1),field)
            self.assertFalse(d.requests)

    def test_bad_channel_never_sends(self):
        for target in (-1,2,3,100):
            d=self.device(hosts=2,current=1)
            self.assertFalse(self.vm.run('switchHost',d,target))
            self.assertFalse(d.requests)

    def test_keyboard_does_not_request_mouse_identity(self):
        d=self.device(isKeys=1)
        self.vm.run('received',d,bytearray([14,11,3,2])+bytearray(14))
        self.assertFalse(d.requests)
        self.assertIn('Keyboard ready',d.messages)

    def test_manual_has_no_network_path(self):
        for name in ('manual','switchHost','canSwitch'):
            ops=next(c.ops for k,c in b.defs.items() if k[1]==name)
            self.assertFalse(any(o[0]=='call' and (o[2][0] in (b.AW,b.HOST) or o[2][0].startswith('Ljava/net/')) for o in ops))

    def test_runtime_peer_used_for_live_and_active(self):
        live=next(c.ops for k,c in b.defs.items() if k[:2]==(b.AW,'acceptLive'))
        run=next(c.ops for k,c in b.defs.items() if k[:2]==(b.AW,'run'))
        self.assertTrue(any(o[0]=='field' and o[-1]==b.awf['pc'] for o in live))
        self.assertTrue(any(o[0]=='field' and o[-1][:2]==(b.HOST,'targetPC') for o in run))


    def manual(self, role, target, gate=0, busy=0, **keyboard):
        self.mouse=self.device()
        self.keys=self.device(isKeys=1,**keyboard)
        self.gate=SimpleNamespace(value=gate)
        self.events=Fake()
        state=Fake({b.pf['session']:self.mouse, b.pf['keyboard']:self.keys,
                    b.pf['handoff']:self.gate,b.pf['authBusy']:busy,b.pf['dashboard']:self.events})
        return self.vm.run('manual',Fake({b.af['state']:state}),role,target)

    def test_linked_preflight_both_or_neither(self):
        self.manual(3,1,ready=0)
        self.assertFalse(self.mouse.requests or self.keys.requests)
        self.manual(3,1,gate=2)
        self.assertEqual(self.gate.value,1)
        self.assertEqual(self.mouse.requests,[(14,27,1,0)])
        self.assertEqual(self.keys.requests,self.mouse.requests)
        self.assertEqual(self.events.messages,['Switch both to channel 2'])
        self.assertEqual(self.vm.order,[self.keys,self.mouse])

    def test_individual_operation_is_independent(self):
        self.manual(1,0,ready=0)
        self.assertFalse(self.keys.requests)
        self.assertEqual(self.mouse.requests,[(14,27,0,0)])
        self.manual(2,1)
        self.assertFalse(self.mouse.requests)
        self.assertEqual(self.keys.requests,[(14,27,1,0)])

    def test_no_manual_command_during_read_or_active_transfer(self):
        for gate,busy in ((0,1),(3,0),(4,0),(5,0)):
            self.manual(3,0,gate,busy)
            self.assertFalse(self.mouse.requests or self.keys.requests)
            self.assertFalse(self.events.messages)

    def edge(self, route=1, expected=1, gate=6, enabled=1, stop=0, working=1, busy=0, both=0, keyboard=None, refuse=False, **mouse):
        self.mouse=self.device(**dict({'flowIdentity':b'fake'},**mouse))
        self.keys=self.device(**dict({'isKeys':1},**(keyboard or {})))
        self.keys.refuse=refuse
        control=Fake({b.F(b.CONTROL,'both',b.Z):both,
                      b.F(b.CONTROL,'route',b.GATE):SimpleNamespace(value=route),
                      b.F(b.CONTROL,'automatic',b.ATOMIC):SimpleNamespace(value=enabled)})
        state=Fake({b.pf['session']:self.mouse, b.pf['keyboard']:self.keys, b.pf['mode']:2,
                    b.pf['handoff']:SimpleNamespace(value=gate), b.pf['authBusy']:busy,
                    b.pf['stop']:SimpleNamespace(value=stop), b.pf['control']:control,
                    b.pf['discoveryRunning']:working})
        self.state=state
        return self.vm.run('returnDevices',state,expected)

    def test_local_return_is_mouse_only_to_pc_one_once(self):
        for side in (1,2,3,4,9,10,11,12):
            self.assertTrue(self.edge(route=side,expected=side))
            self.assertFalse(self.vm.run('returnDevices',self.state,side))
            self.assertEqual(self.mouse.requests,[(14,27,0,0)])
            self.assertFalse(self.keys.requests)

    def test_local_return_revalidates_immediately_before_change_host(self):
        for state in (dict(stop=1),dict(enabled=0),dict(working=0),dict(busy=1),
                      dict(route=0,expected=0),dict(route=2),dict(flowIdentity=0),
                      dict(current=0),dict(current=1),dict(hold=1),dict(ready=0),
                      dict(writing=1),dict(identityPending=1),dict(gatt=0),
                      *(dict(gate=i) for i in (0,1,2,3,4,5,7))):
            self.assertFalse(self.edge(**state),state)
            self.assertFalse(self.mouse.requests or self.keys.requests,state)

    def test_return_follows_switch_both_for_all_edges(self):
        for side in (1,2,3,4,9,10,11,12):
            self.vm.order.clear()
            self.assertTrue(self.edge(route=side,expected=side,both=1,keyboard={'feature':9}))
            self.assertEqual(self.keys.requests,[(9,27,0,0)])
            self.assertEqual(self.mouse.requests,[(14,27,0,0)])
            self.assertEqual(self.vm.order,[self.keys,self.mouse])
            self.assertFalse(self.vm.run('returnDevices',self.state,side))
            self.assertEqual(self.vm.order,[self.keys,self.mouse])

    def test_linked_return_requires_two_current_tablet_reports(self):
        for keys in (dict(current=1),dict(hold=1),dict(ch=0),dict(hosts=0),
                     dict(ready=0),dict(feature=0),dict(writing=1),dict(gatt=0),
                     dict(nextRead=1),dict(isKeys=0),dict(authStage=1)):
            self.assertFalse(self.edge(both=1,keyboard=dict(lastChannel=3,**keys)),keys)
            self.assertFalse(self.keys.requests or self.mouse.requests)
        self.assertFalse(self.edge(both=1,flowIdentity=0))
        self.assertFalse(self.keys.requests or self.mouse.requests)
        self.assertFalse(self.edge(both=1,refuse=True))
        self.assertFalse(self.mouse.requests)
        self.assertFalse(self.keys.fields.get(b.f['requested']))
        self.assertTrue(self.edge(both=0,keyboard=dict(ready=0)))

    def test_history_is_not_a_live_reading(self):
        d=self.device(isKeys=1,hosts=0)
        info=bytearray([14,11,3,2])+bytearray(14)
        self.vm.run('received',d,info)
        self.assertEqual(self.vm.run('channel',d),3)
        self.assertEqual(d.fields[b.f['lastChannel']],3)
        self.assertTrue(self.vm.run('switchHost',d,0))
        self.assertEqual(d.fields[b.f['requested']],1)
        self.vm.run('received',d,info)  # delayed response on the old link
        self.assertEqual(self.vm.run('channel',d),0)
        self.assertEqual(d.fields[b.f['requested']],1)
        d.fields[b.f['ready']]=0
        d.fields[b.f['hold']]=0
        self.vm.run('received',d,info)
        self.assertEqual(self.vm.run('channel',d),0)
        d.fields[b.f['ready']]=1
        for invalid in ([14,11,3,3],[14,11,4,1],[12,11,2,1],[14,11,0,0]):
            self.vm.run('received',d,bytearray(invalid))
            self.assertEqual(self.vm.run('channel',d),0)
        self.vm.run('received',d,info)
        self.assertEqual(self.vm.run('channel',d),3)
        self.assertEqual(d.fields[b.f['requested']],0)
        self.assertFalse(any(cmd[1]==12 for cmd in d.requests))

    def test_fresh_launch_checks_both_configured_peripherals(self):
        ops=next(c.ops for k,c in b.defs.items() if k[:2]==(b.A,'selectDevices'))
        scans=[op for op in ops if op[0]=='call' and op[2][:2]==(b.A,'scan')]
        self.assertEqual(len(scans),3)
        self.assertTrue(any(op[0]=='call' and op[2][:2]==(b.D,'query') for op in ops))

    def test_reconnect_restores_only_history_for_the_same_bond_and_role(self):
        paired=object()
        old=self.device(isKeys=1,device=paired,lastChannel=3,requested=1,hold=1,writing=1)
        for selected,role,expected in ((paired,1,True),(object(),1,False),(paired,0,False)):
            new=Fake({b.f['isKeys']:role})
            self.vm.run('restoreChannels',new,old,selected)
            self.assertEqual(new.fields.get(b.f['lastChannel']),3 if expected else None)
            self.assertEqual(new.fields.get(b.f['requested']),1 if expected else None)
            self.assertFalse(self.vm.run('channel',new))
            self.assertFalse(self.vm.run('canSwitch',new,0))
            self.assertEqual(set(new.fields)-{b.f['isKeys'],b.f['lastChannel'],b.f['requested']},set())
