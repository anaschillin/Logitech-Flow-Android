"""Exercise local packaging on CI. Only known-answer test fixtures are used."""
from pathlib import Path
import base64
import json
import os
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from samples import read_samples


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


if __name__=="__main__":
    main()
