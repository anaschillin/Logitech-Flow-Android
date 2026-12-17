"""Drive the actual generated switch guard with synthetic GATT state."""
import unittest
import build as b
from test_auth_probe import Fake, VM

class SwitchTests(unittest.TestCase):
    def setUp(self):
        self.vm=VM()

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
