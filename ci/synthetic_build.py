"""Exercise local packaging on CI. Only known-answer test fixtures are used."""
from pathlib import Path
import base64
import json
import os
import subprocess
import sys
import tempfile
import zipfile

root=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from samples import read_samples


def build_instrumentation(folder):
    """Keep the emulator driver separate from the app. Use the disposable CI cert."""
    from cryptography.hazmat.primitives import serialization
    sdk=Path(os.environ["ANDROID_HOME"])
    jar=sdk/"platforms/android-35/android.jar"
    tools=sdk/"build-tools/35.0.0"
    source=root/"ci/SessionSmoke.java"
    package=folder/"driver.apk"
    subprocess.run(["javac","-source","8","-target","8","-classpath",jar,
                    "-d",folder,source],check=True)
    subprocess.run([tools/"d8","--lib",jar,"--min-api","31","--output",folder,
                    *folder.rglob("SessionSmoke*.class")],check=True)
    subprocess.run([tools/"aapt2","link","--manifest",root/"ci/AndroidManifest.xml",
                    "-I",jar,"-o",package],check=True)
    with zipfile.ZipFile(package,"a",compression=zipfile.ZIP_DEFLATED) as test:
        test.write(folder/"classes.dex","classes.dex")
    key=serialization.load_pem_private_key((folder/"test.pem").read_bytes(),None)
    private=folder/"test.pk8"
    private.write_bytes(key.private_bytes(serialization.Encoding.DER,
                        serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    subprocess.run([tools/"apksigner","sign","--key",private,"--cert",folder/"test.crt",
                    "--out",root/"session-test.apk",package],check=True)


def main():
    _, samples=read_samples(root)
    from flow_identity import FlowIdentity
    selector=FlowIdentity(0x2b042,0xfedcba98).key_id()
    frames=[base64.b64encode(selector+base64.b64decode(record)).decode("ascii") for record in samples]
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        fixture=folder/"frames.json"
        fixture.write_text(json.dumps(frames),encoding="utf-8")
        config=dict(os.environ,FLOW_SAMPLES=str(fixture),FLOW_PC_IP="192.168.42.23",
                    FLOW_SIGNING_KEY=str(folder/"test.pem"))
        apk=root/"synthetic.apk"
        for args in (("build.py",apk),("verify_apk.py",apk,fixture)):
            subprocess.run([sys.executable,*args],env=config,cwd=root,check=True)
        if os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("GITHUB_EVENT_NAME")=="push":
            build_instrumentation(folder)


if __name__=="__main__":
    main()
