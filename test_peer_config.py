import os
import unittest
from unittest.mock import patch

from peer_config import TEST_PC, build_pc


class PeerConfigTests(unittest.TestCase):
    def test_private_lan_addresses(self):
        for address in ("10.4.9.11", "172.18.2.7", "192.168.42.23"):
            with self.subTest(address=address), patch.dict(os.environ, FLOW_PC_IP=address):
                self.assertEqual(build_pc(), address)

    def test_invalid_or_non_lan_address(self):
        for address in ("", TEST_PC, "localhost", "127.0.0.1", "0.0.0.0", "::1",
                        "10.0.0.0", "172.31.255.255", "255.255.255.255", "10.1.1.1/24"):
            with self.subTest(address=address), patch.dict(os.environ, FLOW_PC_IP=address):
                with self.assertRaises(SystemExit):
                    build_pc()
