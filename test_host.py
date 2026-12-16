import tempfile
from pathlib import Path
import unittest
from jvm import compile_host

class HostTest(unittest.TestCase):
    def test_synthetic_peer(self):
        with tempfile.TemporaryDirectory() as tmp:
            compile_host(Path(__file__).resolve().parent,Path(tmp),tests=True)

if __name__=='__main__': unittest.main()
