"""Experimental Marconi discovery codec. Offline, no network or device access.
The caller supplies an already provisioned, authorized 32-byte AES key and key ID.
No credential retrieval, derivation, persistence or logging is performed here.
Only the one-byte FARS size format documented in the reference is implemented.
"""
from dataclasses import dataclass
import secrets
import struct
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC = b'FARS'
PADS = {'InitiateDiscoveryPacket': 95, 'BeaconPacket': 79, 'PingPacket': 80}
TAILS = {'BeaconPacket': {59870: 59870, 59871: 59871}, 'PingPacket': {59870: 59869, 59871: 59869}}
MAX_FRAME = 4096


def size1(n):
    if not 0 <= n <= 127:
        raise ValueError('multi-byte FARS size not supported')
    return bytes([(n << 1) | 1])


def read_size1(buf, pos):
    if pos >= len(buf) or not buf[pos] & 1:
        raise ValueError('invalid or unsupported FARS size')
    return buf[pos] >> 1, pos + 1


@dataclass(frozen=True)
class Discovery:
    kind: str
    identity: bytes
    channel: int
    hostname: str = ''
    flag: int = 0
    port: int | None = None

    def payload(self):
        if self.kind not in PADS or len(self.identity) != 8 or not 1 <= self.channel <= 3 or self.flag not in (0, 1):
            raise ValueError('unsupported discovery fields')
        body = self.identity + struct.pack('>I', self.channel-1)
        if self.kind == 'InitiateDiscoveryPacket':
            if self.hostname or self.port is not None:
                raise ValueError('unexpected initiate fields')
            return body + bytes([self.flag])
        name = self.hostname.encode('utf-8')
        if not name or len(name) > 64 or '\x00' in self.hostname:
            raise ValueError('invalid hostname')
        if self.port not in TAILS[self.kind].values():
            raise ValueError('invalid advertised port')
        return body + size1(len(name)) + name + bytes([self.flag]) + struct.pack('>H', self.port)

    def fars(self):
        name = self.kind.encode('ascii')
        body = self.payload()
        return MAGIC + size1(len(name)) + name + bytes([0, 1 if self.kind=='InitiateDiscoveryPacket' else 2]) + size1(len(body)) + body

    @classmethod
    def parse(cls, data):
        if not data.startswith(MAGIC):
            raise ValueError('missing FARS marker')
        n, p = read_size1(data, 4)
        if p + n + 2 >= len(data):
            raise ValueError('truncated class')
        kind = data[p:p+n].decode('ascii')
        p += n
        if kind not in PADS or data[p:p+2] != bytes([0, 1 if kind=='InitiateDiscoveryPacket' else 2]):
            raise ValueError('unsupported class/version')
        length, p = read_size1(data, p+2)
        body = data[p:]
        if length != len(body) or length < 13:
            raise ValueError('invalid payload size')
        identity, channel = body[:8], struct.unpack_from('>I',body,8)[0]+1
        if kind == 'InitiateDiscoveryPacket':
            if len(body) != 13:
                raise ValueError('invalid initiate length')
            result = cls(kind, identity, channel, flag=body[12])
        else:
            n, p = read_size1(body, 12)
            if p + n + 3 != len(body):
                raise ValueError('invalid hostname length')
            result = cls(kind, identity, channel, body[p:p+n].decode('utf-8'), body[p+n], struct.unpack_from('>H',body,p+n+1)[0])
        # Apply the same field restrictions to received data.
        result.payload()
        return result


def dimensions(frame):
    if not 72 <= len(frame) <= MAX_FRAME:
        raise ValueError('invalid frame length')
    total, iv, ct, tag = struct.unpack_from('>IHIH',frame,32)
    if total != len(frame)-36 or iv != 12 or tag != 16 or ct != len(frame)-72:
        raise ValueError('invalid envelope')
    return frame[:32]


class Codec:
    def __init__(self, key_id, key):
        if len(key_id) != 32 or len(key) != 32:
            raise ValueError('expected 32-byte key and identifier')
        self.key_id = bytes(key_id)
        self._aes = AESGCM(key)

    def encode(self, packet, pad=None):
        pad = PADS[packet.kind] if pad is None else pad
        if not 0 <= pad <= 255:
            raise ValueError('invalid padding')
        raw = bytes([pad,0]) + secrets.token_bytes(pad) + packet.fars()
        nonce = secrets.token_bytes(12)
        encrypted = self._aes.encrypt(nonce, raw, None)
        return self.key_id + struct.pack('>IHIH', 20 + len(encrypted), 12, len(encrypted)-16, 16) + nonce + encrypted

    def decode(self, frame):
        if dimensions(frame) != self.key_id:
            raise ValueError('unrecognized key identifier')
        raw = self._aes.decrypt(frame[44:56],frame[56:],None)
        if len(raw) < 2 or raw[1] != 0:
            raise ValueError('unsupported discovery wrapper')
        off = 2 + raw[0]
        if off > len(raw):
            raise ValueError('truncated padding')
        return Discovery.parse(raw[off:])


class DiscoveryGate:
    """In-memory lab state machine. Produces a response plan, never transmits.
    An operator must provision a real key and explicitly allow the peer.
    The source peer must authenticate and name the very same paired mouse.
    No host registration, switching or clipboard command can be issued here.
    """
    def __init__(self, codec, local_identity, local_channel, hostname, allowed_peer):
        self.codec = codec
        self.identity = local_identity
        self.channel = local_channel
        self.hostname = hostname
        self.allowed_peer = allowed_peer

    def respond(self, frame, peer, destination_port):
        if peer != self.allowed_peer or destination_port not in (59870,59871):
            return []
        packet = self.codec.decode(frame)
        if packet.identity != self.identity or packet.channel != 1 or self.channel != 3:
            return []
        if packet.kind != 'InitiateDiscoveryPacket':
            return []
        if destination_port == 59870:
            choices = [('peer',59870,'BeaconPacket',44), ('peer',59871,'BeaconPacket',40), ('peer',59870,'PingPacket',38)]
        else:
            choices = [('peer',59871,'BeaconPacket',40), ('peer',59871,'PingPacket',62)]
        return [(target,port,self.codec.encode(Discovery(kind,self.identity,self.channel,self.hostname,packet.flag,TAILS[kind][port]),pad)) for target,port,kind,pad in choices]
