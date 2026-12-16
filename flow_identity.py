"""Recognise a discovery envelope's non-secret device selector.
This does not authenticate a peer or derive an encryption key.
"""
from dataclasses import dataclass
from hashlib import sha256
from hmac import compare_digest
from struct import unpack_from

# Explicit catalog IDs; do not assume the reported BLE extension is the registry prefix.
# https://openlogi.org/hidpp/model-ids
REGISTRY_IDS = {0xB042: 0x2B042, 0xB363: 0x2B363}

@dataclass(frozen=True)
class FlowIdentity:
    model_id: int
    unit_id: int

    def __post_init__(self):
        if not (0 < self.model_id <= 0xFFFFFFFF and 0 <= self.unit_id <= 0xFFFFFFFF):
            raise ValueError("model and unit identifiers must be unsigned 32-bit values")

    @classmethod
    def from_ble(cls, product_id: int, unit_bytes: bytes):
        if len(unit_bytes) != 4 or product_id not in REGISTRY_IDS:
            raise ValueError("unknown product or invalid unit ID")
        return cls(REGISTRY_IDS[product_id], int.from_bytes(unit_bytes, "big"))

    def device_bytes(self):
        return self.model_id.to_bytes(4, "big") + self.unit_id.to_bytes(4, "big")

    def key_id(self):
        # Public selector, never use as an AES key!
        label = f"Master device key for: {self.model_id}:{self.unit_id}."
        return sha256(label.encode("ascii")).digest()

    def matches_frame(self, frame):
        if not 72 <= len(frame) <= 4096:
            return False
        total, iv, ct, tag = unpack_from(">IHIH", frame, 32)
        if total != len(frame)-36 or iv != 12 or ct != len(frame)-72 or tag != 16:
            return False
        return compare_digest(frame[:32], self.key_id())
