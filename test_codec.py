import unittest
from cryptography.exceptions import InvalidTag
from discovery_codec import Codec, Discovery, DiscoveryGate, dimensions

class Tests(unittest.TestCase):
    def setUp(self):
        # Synthetic, public test values only. Never a real device credential.
        self.codec = Codec(bytes(range(32)),bytes(range(32,64)))
        self.identity = b'LABMOUSE'
        self.packet = Discovery('InitiateDiscoveryPacket',self.identity,1)
        self.gate = DiscoveryGate(self.codec,self.identity,3,'Lab tablet','lab-peer')
    def test_roundtrip(self):
        for p in [self.packet, Discovery('BeaconPacket',self.identity,3,'Lab tablet',0,59870),Discovery('PingPacket',self.identity,3,'Lab tablet',0,59869)]:
            self.assertEqual(self.codec.decode(self.codec.encode(p)),p)
    def test_random_nonce(self):
        a,b = self.codec.encode(self.packet),self.codec.encode(self.packet)
        self.assertNotEqual(a[44:56],b[44:56])
    def test_modified_tag(self):
        a=bytearray(self.codec.encode(self.packet));a[-1]^=1
        with self.assertRaises(InvalidTag): self.codec.decode(bytes(a))
    def test_unknown_id(self):
        a=bytearray(self.codec.encode(self.packet));a[0]^=1
        with self.assertRaises(ValueError): self.codec.decode(bytes(a))
    def test_truncated(self):
        with self.assertRaises(ValueError): dimensions(self.codec.encode(self.packet)[:-1])
    def test_response_plan(self):
        replies=self.gate.respond(self.codec.encode(self.packet),'lab-peer',59870)
        self.assertEqual([(x,y) for x,y,z in replies],[('peer',59870),('peer',59871),('peer',59870)])
        self.assertEqual([self.codec.decode(z).kind for x,y,z in replies],['BeaconPacket','BeaconPacket','PingPacket'])
        self.assertTrue(all(self.codec.decode(z).channel==3 for x,y,z in replies))
    def test_directed(self):
        replies=self.gate.respond(self.codec.encode(self.packet),'lab-peer',59871)
        self.assertEqual(len(replies),2)
        self.assertTrue(all(y==59871 for x,y,z in replies))
    def test_gate_rejects_other_peers(self):
        self.assertEqual(self.gate.respond(self.codec.encode(self.packet),'other-peer',59870),[])
    def test_gate_rejects_other_peripherals(self):
        other=Discovery('InitiateDiscoveryPacket',b'OTHERDEV',1)
        self.assertEqual(self.gate.respond(self.codec.encode(other),'lab-peer',59870),[])
    def test_gate_rejects_own_channel(self):
        same=Discovery('InitiateDiscoveryPacket',self.identity,3)
        self.assertEqual(self.gate.respond(self.codec.encode(same),'lab-peer',59870),[])
    def test_wrong_key(self):
        other=Codec(bytes(range(32)),b'\x55'*32)
        with self.assertRaises(InvalidTag): self.gate.respond(other.encode(self.packet),'lab-peer',59870)
    def test_invalid_channel(self):
        with self.assertRaises(ValueError): self.codec.encode(Discovery('InitiateDiscoveryPacket',self.identity,0))

if __name__=='__main__': unittest.main()
