"""Offline ZIP, DEX header/structure and APK v2 signing-block verification."""
import hashlib as h
import io
import struct as s
import sys
import zipfile
import zlib
from pathlib import Path
from peer_config import build_pc, TEST_PC
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

raw=Path(sys.argv[1]).read_bytes()
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    assert z.testzip() is None
    assert {"classes.dex","classes2.dex","AndroidManifest.xml","resources.arsc"} <= set(z.namelist())
    assert len(set(z.namelist()))==len(z.namelist())
    for name in ("classes2.dex","resources.arsc"):
        info=z.getinfo(name)
        pos=info.header_offset+30+sum(s.unpack_from("<HH",raw,info.header_offset+26))
        assert info.compress_type==zipfile.ZIP_STORED and pos%4==0
    primary=z.read("classes.dex")
    for sym in [b"Lorg/flowprobe/NativeDashboard;",b"MaterialButton;",b"MaterialCardView;",b"MaterialSwitch;",b"NavigationRailView;",b"BottomNavigationView;",b"Arm switching",b"Copy all",b"Switch both"]:
        assert sym in primary,sym
    d=z.read("classes2.dex")
    xml=z.read("AndroidManifest.xml")
    assert "org.flowprobe.authprobe".encode("utf-16le") in xml
    assert "android.permission.INTERNET".encode("utf-16le") in xml
    assert b"AuthWorker" in d and b"authReply" in d
    assert d[:8]==b"dex\n035\0" and s.unpack_from("<I",d,32)[0]==len(d)
    assert s.unpack_from("<I",d,8)[0]==zlib.adler32(d[12:])&0xffffffff
    assert d[12:32]==h.sha1(d[32:]).digest()
    assert s.unpack_from("<I",xml,4)[0]==len(xml)
e=raw.rfind(b"PK\x05\x06")
cd=s.unpack_from("<I",raw,e+16)[0]
assert raw[cd-16:cd]==b"APK Sig Block 42"
size=s.unpack_from("<Q",raw,cd-24)[0]
start=cd-size-8
assert s.unpack_from("<Q",raw,start)[0]==size
pairsize,algo=s.unpack_from("<QI",raw,start+8)
assert algo==0x7109871a and start+16+pairsize==cd-24
def take(buf):
    n=s.unpack_from("<I",buf)[0]
    assert 4+n<=len(buf)
    return buf[4:4+n],buf[4+n:]
signers,rem=take(raw[start+20:cd-24]);assert not rem
signer,rem=take(signers);assert not rem
signed,rest=take(signer);sigs,rest=take(rest);public,rest=take(rest);assert not rest
signature,rest=take(sigs);assert not rest and s.unpack_from("<I",signature)[0]==0x103
sig,rest=take(signature[4:]);assert not rest
digests,rest=take(signed);certs,rest=take(rest);attrs,rest=take(rest);assert not rest
certbytes,rest=take(certs);assert not rest
cert=x509.load_der_x509_certificate(certbytes)
assert cert.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)==public
cert.public_key().verify(sig,signed,padding.PKCS1v15(),hashes.SHA256())
record,rem=take(digests);assert not rem and s.unpack_from("<I",record)[0]==0x103
digest,rem=take(record[4:]);assert not rem
end=bytearray(raw[e:]);s.pack_into("<I",end,16,start)
chunks=[]
for part in (raw[:start],raw[cd:e],end):
    for off in range(0,len(part),1048576):
        data=part[off:off+1048576]
        chunks.append(h.sha256(b"\xa5"+s.pack("<I",len(data))+data).digest())
assert digest==h.sha256(b"\x5a"+s.pack("<I",len(chunks))+b"".join(chunks)).digest()
print("PASS: ZIP integrity, manifest presence/length, DEX hashes and APK v2 signature/content digest.")
print("This check covers the package. Runtime and hardware tests are separate.")

# Additional package-identity and embedded sample checks for this release.
def parse_manifest(data):
    pos=8;pool=[];elements=[]
    while pos<len(data):
        kind,hsize,size=s.unpack_from('<HHI',data,pos)
        assert hsize>=8 and size>=hsize and pos+size<=len(data)
        if kind==1:
            count,_,flags,off,_=s.unpack_from('<IIIII',data,pos+8)
            assert not flags&0x100
            for index in range(count):
                at=pos+off+s.unpack_from('<I',data,pos+hsize+index*4)[0]
                n=s.unpack_from('<H',data,at)[0]
                pool.append(data[at+2:at+2+n*2].decode('utf-16le'))
        if kind==0x102:
            node=pos+hsize
            _,name,start,stride,num=s.unpack_from('<IIHHH',data,node)
            attrs={}
            for index in range(num):
                _,attr,_,_,_,ty,value=s.unpack_from('<IIIHBBI',data,node+start+index*stride)
                attrs[pool[attr]]=pool[value] if ty==3 else value
            elements.append((pool[name],attrs))
        pos+=size
    assert pos==len(data)
    return elements

el=parse_manifest(xml)
package=dict(el)['manifest']
print('Package',package['package'],'version',package['versionName'],'code',package['versionCode'])
print('Certificate SHA-256',h.sha256(certbytes).hexdigest())
assert package['versionName']=='0.19'
if package['versionName']=='0.19':
    assert package['package']=='org.flowprobe.authprobe' and package['versionCode']==19
    assert dict(el)['uses-sdk']=={'minSdkVersion':31,'targetSdkVersion':34}
    assert dict(el)['application']['allowBackup']==0
    assert dict(el)['application']['name']=='org.flowprobe.FlowState'
    assert [a['name'] for k,a in el if k=='activity']==['org.flowprobe.MainActivity']
    assert not any(name in ('receiver','provider') for name,_ in el)
    service,=[a for k,a in el if k=='service']
    assert service['name']=='org.flowprobe.FlowService' and service['exported']==0
    assert service['foregroundServiceType']==16
    assert {a['name'] for k,a in el if k=='uses-permission'}=={
        'android.permission.BLUETOOTH_CONNECT','android.permission.INTERNET',
        'android.permission.FOREGROUND_SERVICE','android.permission.FOREGROUND_SERVICE_CONNECTED_DEVICE',
        'android.permission.POST_NOTIFICATIONS','android.permission.SYSTEM_ALERT_WINDOW',
        'org.flowprobe.authprobe.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION'}
    assert b'DefaultAllocator' in d and b'SecureAllocator' not in d
    assert b'Flow Probe 0.19' in d
    assert b'Lorg/flowprobe/FlowService;' in primary
    for symbol in (b'FlowControl', b'returnDevices', b'offerKeyboard', b'keyboardReady', b'keyboardLast', b'keysRequested', b'keepDevices', b'flowControl'):
        assert symbol in primary and symbol in d, symbol
    from verify_dex import validate
    validate(d)
    for value in (b'ClientDeviceConnectPacket',b'ServerDeviceConnectPacket',b'SettingsPacket',b'HeartbeatPacket',b'peerHash',b'InitiateFlowPacket',b'SetCurrentHostPacket',b'dispatchGenericMotionEvent',b'NativeDashboard',b'switchHost',b'setPrimaryClip',b'android.intent.action.CREATE_DOCUMENT',build_pc().encode("ascii")):
        assert value in d
    for value in (TEST_PC.encode("ascii"),b'getPrimaryClip',b'android/webkit/',b'SetOwnerPacket',b'android/accessibilityservice',b'255.255.255.255',b'--secret--'):
        assert value not in d
    if len(sys.argv)>2:
        import base64, json
        from samples import prepare
        values=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
        fingerprint,encrypted=prepare(values)
        assert fingerprint.encode('ascii') in d
        assert all(d.count(samp.encode('ascii'))==1 for samp in encrypted)
        assert all(full.encode('ascii') not in d for full in values)
        assert base64.b64encode(base64.b64decode(values[0])[:32]) not in d
        print('PASS: 18 stripped encrypted envelopes verified against supplied personal-PC samples.')
    print('PASS: v0.19 manifest, permissions, serializer and version.')
