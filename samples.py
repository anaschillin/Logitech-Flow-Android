"""Build input for the saved-packet test. No settings, keys or PCAP parsing."""
import base64
import hashlib
import json
import os
import struct
from pathlib import Path


def prepare(values):
    if not isinstance(values, list) or len(values) != 18:
        raise ValueError("Expected the 18 encrypted samples from the v0.12 personal-PC check")
    frames = [base64.b64decode(s, validate=True) for s in values]
    if any(not 73 <= len(f) < 4096 for f in frames):
        raise ValueError("Unsupported sample length")
    if len({f[:32] for f in frames}) != 1 or len({f[44:56] for f in frames}) != 18:
        raise ValueError("Expected one mouse and distinct samples")
    for frame in frames:
        if struct.unpack_from('>IHIH', frame, 32) != (len(frame)-36, 12, len(frame)-72, 16):
            raise ValueError("Invalid sample envelope")
    # The selector is a public hardware identifier. Only retain its digest.
    digest = hashlib.sha256(frames[0][:32]).digest()
    encode = lambda b: base64.b64encode(b).decode('ascii')
    return encode(digest), tuple(encode(f[32:]) for f in frames)


def read_samples(folder, is_build=False):
    if not is_build:
        # Synthetic frames for assembler tests only. Production builds require
        # explicit samples, so they cannot accidentally ship with dummy records.
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from discovery_codec import Discovery
        # Synthetic known-answer key produced by the v0.12 Windows reference.
        key = bytes.fromhex('1815ae6f42273524498b321d8a98a82fbf46b24c565a20ac57e957c070226290')
        selector = bytes.fromhex('579a2e8ad39a83e70d26f8ca780d10c0d43d0a04f0557dc248d0c5c42c862d51')
        model_unit = bytes.fromhex('0002b042fedcba98')
        values = []
        for i in range(18):
            iv = i.to_bytes(12, 'big')
            packet = [Discovery('InitiateDiscoveryPacket',model_unit,1),
                      Discovery('BeaconPacket',model_unit,1,'Lab',0,59870),
                      Discovery('PingPacket',model_unit,1,'Lab',0,59869)][i%3]
            raw = bytes([i,0]) + bytes(i) + packet.fars()
            blob = AESGCM(key).encrypt(iv,raw,None)
            header = struct.pack('>IHIH',20+len(blob),12,len(raw),16)
            values.append(base64.b64encode(selector + header + iv + blob).decode('ascii'))
        return prepare(values)
    source = Path(os.environ.get('FLOW_SAMPLES', folder / 'discovery_frames.json'))
    if not source.is_file() or source.stat().st_size > 150000:
        raise SystemExit("Set FLOW_SAMPLES to the v0.12 personal-PC discovery_frames.json file.")
    return prepare(json.loads(source.read_text(encoding='utf-8')))
