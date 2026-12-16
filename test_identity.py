import unittest
import struct
from flow_identity import FlowIdentity
from discovery_codec import Codec, Discovery
from cryptography.exceptions import InvalidTag

class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.subject = FlowIdentity.from_ble(0xB042, bytes.fromhex("fedcba98"))

    def test_registry_and_unsigned_values(self):
        self.assertEqual(self.subject.model_id, 0x2B042)
        self.assertEqual(self.subject.unit_id, 4275878552)
        self.assertEqual(self.subject.device_bytes().hex(), "0002b042fedcba98")
        self.assertEqual(self.subject.key_id().hex(), "579a2e8ad39a83e70d26f8ca780d10c0d43d0a04f0557dc248d0c5c42c862d51")
        self.assertEqual(FlowIdentity.from_ble(0xB363, b"1234").model_id, 0x2B363)

    def test_match_is_not_authentication(self):
        key = bytes(range(32)) # synthetic key
        frame = Codec(self.subject.key_id(), key).encode(Discovery("InitiateDiscoveryPacket", self.subject.device_bytes(), 1))
        self.assertTrue(self.subject.matches_frame(frame))
        # A damaged authentication tag still has the same public header. Never trust matching frames alone.
        damaged = frame[:-1] + bytes([frame[-1] ^ 1])
        self.assertTrue(self.subject.matches_frame(damaged))
        with self.assertRaises(InvalidTag):
            Codec(self.subject.key_id(), key).decode(damaged)
        self.assertFalse(FlowIdentity(0xB042, self.subject.unit_id).matches_frame(frame))
        self.assertFalse(self.subject.matches_frame(frame[:-1]))
        broken = bytearray(frame); struct.pack_into(">I",broken,32,0)
        self.assertFalse(self.subject.matches_frame(broken))

    def test_reject_invalid_input(self):
        for args in [(0xDEAD,b"1234"),(0xB042,b"123")]:
            with self.assertRaises(ValueError):
                FlowIdentity.from_ble(*args)
        for model, unit in [(0,1),(1,-1),(1, 2**32)]:
            with self.assertRaises(ValueError):
                FlowIdentity(model, unit)

if __name__ == "__main__":
    unittest.main()
