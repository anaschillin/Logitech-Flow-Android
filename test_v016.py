"""Synthetic replay, live receive gate and offline build checks."""
import base64
import hashlib
import random
import struct
import unittest
from pathlib import Path

import build as b
import samples
from test_auth_probe import Fake, VM
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from discovery_codec import Discovery


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.vm = VM()
        self.session = Fake({b.f['current']: 2, b.f['ready']: 1})
        self.identity = bytes.fromhex('0002b042fedcba98')
        self.reply = bytearray(18)
        self.reply[3:7] = self.identity[4:]
        self.reply[9:11] = self.identity[2:4]
        self.vm.run('rememberIdentity', self.session, self.reply)
        self.selector = self.vm.run('makeSelector', self.session)
        self.key = self.vm.run('candidateKey', self.session, bytearray(range(32)))
        self.worker = Fake({b.awf['key']: self.key, b.awf['selector']: self.selector,
                            b.awf['identity']: self.identity})
        self.datagram = bytes(self.selector) + base64.b64decode(b.SAMPLES[0])

    def value(self, field):
        return self.worker.fields.get(b.awf[field], 0)

    def live(self, payload, peer=b.PC_IP, length=None):
        self.vm.run('acceptLive', self.worker, peer, payload, len(payload) if length is None else length)

    def test_late_gatt_callback_serializes_followup(self):
        self.session.fields[b.f['writing']]=1
        self.vm.run('send',self.session,0,12,0,3)
        self.assertEqual(self.session.requests,[])
        self.vm.run('writeComplete',self.session,0)
        self.assertEqual(self.session.requests,[(0,12,0,3)])
        self.assertFalse(self.session.fields[b.f['nextRead']])
        self.vm.run('writeComplete',self.session,0)
        self.assertEqual(len(self.session.requests),1)

    def test_failed_gatt_does_not_start_followup(self):
        self.session.fields[b.f['writing']]=1
        self.vm.run('send',self.session,0,12,0,3)
        self.vm.run('writeComplete',self.session,3)
        self.assertEqual(self.session.requests,[])
        self.assertIn('failed',self.session.messages)
        self.assertFalse(self.session.fields[b.f['nextRead']])

    def test_v012_reference_vectors(self):
        self.assertEqual(self.key.hex(),'1815ae6f42273524498b321d8a98a82fbf46b24c565a20ac57e957c070226290')
        self.session.fields[b.f['flowIdentity']]=bytes.fromhex('0002b04201020304')
        hi = self.vm.run('candidateKey', self.session, bytearray(range(255,223,-1)))
        self.assertEqual(hi.hex(),'5dbafba2d3924b2bc7c1bde907737093e5e918a46f0dd2523a061bf8773a9ac2')

    def test_saved_worker_end_to_end(self):
        self.vm.run('run',self.worker)
        self.assertEqual([self.value(n) for n in ('selected','authenticated','rejected','errors')],[18,18,0,0])
        self.assertEqual([self.value(n) for n in ('initiate','beacon','ping','other')],[6,6,6,0])
        self.assertEqual((self.value('sameMouse'),self.value('channel1')),(18,18))
        self.assertIn('Saved  matched=18  authenticated=18  rejected=0  errors=0',self.worker.messages[-1])
        self.assertNotIn('Lab',self.worker.messages[-1])
        self.assertFalse(any(self.key))
        self.assertFalse(self.value('key'))
        self.assertFalse(any(self.vm.last_plain))

    def test_saved_rejects_wrong_key(self):
        self.key[4]^=1
        self.vm.run('run',self.worker)
        self.assertEqual([self.value(n) for n in ('authenticated','rejected','errors')],[0,18,0])
        self.assertFalse(self.value('sameMouse'))
        self.assertFalse(any(self.key))

    def test_opt_in_scope(self):
        self.assertEqual([k[1] for k,c in b.defs.items() if any(
            op[0]=='call' and op[2][:2]==(b.SOCK,'send') for op in c.ops)],['sendToPC'])
        self.assertFalse(any(k[0] in ('Landroid/util/Log;','Ljava/io/File;','Ljava/io/FileOutputStream;') for k in b.mm))
        self.assertEqual([k[1] for k,c in b.defs.items() if any(
            op[0]=='call' and op[2][:2]==(b.EDITOR,'putString') for op in c.ops)],['saveName','writePeer','saveProfile'])
        self.assertNotIn('192.0.2.2',b.ss)
        self.assertNotIn('255.255.255.255',b.ss)
        self.assertFalse(any(k[1] in ('connect','joinGroup','sendUrgentData') and k[0].startswith('Ljava/net/') for k in b.mm))
        for k,c in b.defs.items():
            if k[1] in ('listen','checkSaved','receiveOne','checkEnvelope','acceptLive','authenticate'):
                self.assertFalse(any(op[0]=='call' and (op[2][0]==b.HOST or op[2][1]=='send') for op in c.ops))
        self.assertTrue(b.dex().startswith(b'dex'))

    def test_only_personal_pc(self):
        for addr in ['192.0.2.2','192.0.2.10','192.0.2.16','198.51.100.6','::1','']:
            self.live(self.datagram,addr)
        self.assertEqual(self.value('datagrams'),0)
        self.assertEqual(self.value('authenticated'),0)
        self.live(self.datagram+b'padding',length=len(self.datagram))
        self.assertEqual(self.value('datagrams'),1)
        self.assertEqual(self.value('authenticated'),1)

    def test_malformed_and_other_selector(self):
        for i in (0,32,35,36,37,38,41,42,43):
            damaged=bytearray(self.datagram);damaged[i]^=1
            self.live(damaged)
        self.live(self.datagram[:-1])
        self.live(self.datagram,length=len(self.datagram)+1)
        self.live(bytes(4096))
        self.live(bytes(72))
        self.live(bytes(0))
        self.assertEqual(self.value('selected'),0)

    def test_tampered_nonce_payload_or_tag(self):
        for i in (44,55,56,-1):
            damaged=bytearray(self.datagram);damaged[i]^=1
            self.live(damaged)
        self.assertEqual(self.value('selected'),4)
        self.assertEqual(self.value('rejected'),4)
        self.assertEqual(self.value('authenticated'),0)
        self.assertFalse(hasattr(self.vm,'last_plain'))

    def test_unsupported_inner_data_cannot_change_authentication_result(self):
        for i,raw in enumerate([b'?',b'\xff\x00',b'\x00\x00FARS\x31',b'\x00\x02other']):
            iv=(i+500).to_bytes(12,'big')
            blob=AESGCM(self.key).encrypt(iv,raw,None)
            frame=self.selector+struct.pack('>IHIH',20+len(blob),12,len(raw),16)+iv+blob
            self.live(frame)
        self.assertEqual(self.value('authenticated'),4)
        self.assertEqual(self.value('other'),4)
        self.assertEqual(self.value('rejected'),0)
        self.assertFalse(any(self.vm.last_plain))

    def test_v013_live_pattern_with_literal_wire_headers(self):
        # Independent synthetic record matching the reported 3+3 pattern.
        entries=[
            (b'FARS\x2fInitiateDiscoveryPacket\x00\x01\x1b', b'\x00'),
            (b'FARS\x19BeaconPacket\x00\x02\x27', b'\x07Lab\x00\xe9\xde')]
        for i in range(6):
            header,tail=entries[i%2]
            raw=b'\x00\x00'+header+self.identity+bytes(4)+tail
            iv=(100+i).to_bytes(12,'big')
            blob=AESGCM(self.key).encrypt(iv,raw,None)
            frame=self.selector+struct.pack('>IHIH',20+len(blob),12,len(raw),16)+iv+blob
            self.live(frame)
        self.assertEqual([self.value(n) for n in ('authenticated','initiate','beacon','other','channel1')],[6,3,3,0,6])

    def test_client_and_ui_peer_match(self):
        host_source=(Path(__file__).parent/'java'/'Host.java').read_text()
        self.assertIn('static final String PC = "'+b.PC_IP+'";',host_source)
        calls=[op for key,c in b.defs.items() if key[0]==b.AW and key[1]=='run' for op in c.ops]
        self.assertEqual([op[2][1] for op in calls if op[0]=='call' and op[2][0]==b.HOST],['<init>','probe'])
        self.assertIn(('if','eq',0,1,'host'),calls)

    def test_parser_optional_prefix_and_bounds(self):
        body=Discovery('InitiateDiscoveryPacket',self.identity,1).fars()
        plain=b'\x83\x01'+bytes(131)+bytes(24)+body
        for i in range(len(plain)):
            self.assertFalse(self.vm.run('inspect',self.worker,plain[:i]))
        self.assertTrue(self.vm.run('inspect',self.worker,plain))
        self.assertEqual(self.value('initiate'),1)
        self.assertEqual(self.value('channel1'),1)

    def test_identity_required_for_channel_count(self):
        for ident,ch in [(b'OTHERDEV',1),(self.identity,2)]:
            body=Discovery('InitiateDiscoveryPacket',ident,ch).fars()
            self.assertTrue(self.vm.run('inspect',self.worker,b'\x00\x00'+body))
        self.assertEqual(self.value('sameMouse'),1)
        self.assertEqual(self.value('channel1'),0)

    def test_other_mouse_or_channel_fails_closed(self):
        for field in (3,9,10):
            msg=bytearray(self.reply);msg[field]^=1
            self.vm.run('rememberIdentity',self.session,msg)
            self.assertFalse(self.session.fields[b.f['flowIdentity']])
        self.session.fields[b.f['current']]=0
        self.vm.run('rememberIdentity',self.session,self.reply)
        self.assertFalse(self.session.fields[b.f['flowIdentity']])
        self.assertEqual(self.session.requests,[])

    def test_notification_reader_keeps_raw_data_out_of_log(self):
        self.session.fields[b.f['authStage']]=1
        self.session.fields[b.f['authInput']]=bytearray(32)
        for raw in (bytearray([0,14,6])+bytearray(15),bytearray([6,14])+bytearray(range(16)),
                    bytearray([6,30])+bytearray(range(16,32))):
            self.vm.run('received',self.session,raw)
            self.assertFalse(any(raw))
        self.assertEqual(self.session.copied,bytes(range(32)))
        self.assertEqual(self.session.requests,[(6,14,0,0),(6,30,0,0)])
        self.assertFalse(any('[' in m for m in self.session.messages))

    def test_assembly_checks(self):
        self.assertTrue(b.dex().startswith(b'dex\n035'))
        for ref in b.mm:
            if ref[0] in b.classes:self.assertIn(ref,b.defs)
        for method in b.defs.values():
            for op in method.ops:
                if op[0]=='call':
                    _,kind,(owner,name,out,params),regs=op
                    self.assertEqual(len(regs),sum(1+(t in ('J','D')) for t in params)+(kind!='s'),op)
                    self.assertTrue(all(0<=r<method.regs for r in regs),op)
        self.assertNotIn('SecureAllocator',b.ss)
        self.assertIn('DefaultAllocator',b.ss)

    def test_private_settings_and_write_only_clipboard(self):
        for k,c in b.defs.items():
            puts=[op for op in c.ops if op[0]=='call' and op[2][:2]==(b.EDITOR,'putString')]
            if puts:
                self.assertEqual(k[0],b.PSTATE)
                self.assertIn({'saveName':'name','writePeer':'peerHash','saveProfile':'profile17'}[k[1]],
                              [o[2] for o in c.ops if o[0]=='string'])
        self.assertFalse(any('AccessibilityService' in t for t in b.tt))
        self.assertEqual({ref[1] for ref in b.mm if ref[0]==b.CLIPS},{'setPrimaryClip'})
        self.assertEqual({k[1] for k,c in b.defs.items() if any(
            op[0]=='call' and op[2][0]==b.CLIPS for op in c.ops)},{'output'})
        self.assertIn('InitiateFlowPacket', b.ss)
        self.assertIn('SetCurrentHostPacket', b.ss)
        self.assertNotIn('SetOwnerPacket', b.ss)

    def test_only_registration_layout_and_edge_ack_device_sends(self):
        self.assertEqual({k[1] for k,c in b.defs.items() if any(
            op[0]=='call' and op[2][:2]==(b.HOST,'sendDevice') for op in c.ops)},
            {'deviceConnect','settings','edgePacket'})
        self.assertEqual({k[1] for k,c in b.defs.items() if any(
            op[0]=='call' and op[2][:2]==(b.HOST,'transmit') for op in c.ops)},
            {'heartbeat','sendDevice'})

    def test_disconnect_and_profile_buttons(self):
        controls=next(c.ops for k,c in b.defs.items() if k[0]==b.A and k[1]=='command')
        self.assertIn(('string',2,'stop'),controls)
        self.assertIn(('string',2,'forget'),controls)
        stop=next(c.ops for k,c in b.defs.items() if k[:2]==(b.A,'stopFlow'))
        self.assertTrue(any(op[0]=='call' and op[2][:2]==(b.PSTATE,'shutdown') for op in stop))
        shutdown=next(c.ops for k,c in b.defs.items() if k[:2]==(b.PSTATE,'shutdown'))
        self.assertTrue(any(op[0]=='call' and op[2][:2]==(b.ATOMIC,'set') for op in shutdown))
        self.assertTrue(any(op[0]=='call' and op[2][:2]==(b.CONTROL,'end') for op in shutdown))
        self.assertTrue(any(op[0]=='call' and op[2][:2]==(b.PSTATE,'writePeer') for op in controls))

    def test_fixture_constraints(self):
        good=[base64.b64encode(self.selector+base64.b64decode(s)).decode('ascii') for s in b.SAMPLES]
        self.assertEqual(samples.prepare(good),(b.SAMPLE_ID,b.SAMPLES))
        for bad in (good[1:], [good[0]]*18, ['!']+good[1:], ['AAAA']+good[1:]):
            with self.assertRaises(ValueError):samples.prepare(bad)

if __name__=='__main__': unittest.main()
