"""Keep the single target PC local to the build. Tests use a documentation IP."""
from ipaddress import IPv4Address, IPv4Network
import os

TEST_PC = "192.0.2.1"
LAN_RANGES = tuple(IPv4Network(s) for s in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def build_pc():
    try:
        addr = IPv4Address(os.environ.get("FLOW_PC_IP", ""))
    except ValueError:
        raise SystemExit("Set FLOW_PC_IP to the private IPv4 address of your Windows PC.") from None
    if not any(addr in net and addr not in (net.network_address, net.broadcast_address)
               for net in LAN_RANGES):
        raise SystemExit("FLOW_PC_IP must be an individual PC address on a private IPv4 LAN.")
    return str(addr)
