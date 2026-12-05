#!/usr/bin/env python3
"""Send Wake-on-LAN magic packets. Usage: wol.py MAC [MAC...] [-- BROADCAST...]"""
import socket, sys
args = sys.argv[1:]
if "--" in args:
    i = args.index("--"); macs, targets = args[:i], args[i+1:]
else:
    macs, targets = args, []
targets = targets or ["255.255.255.255"]
if not macs:
    sys.exit("usage: wol.py MAC [MAC...] [-- BROADCAST...]")
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
for mac in macs:
    raw = bytes.fromhex(mac.replace(":", "").replace("-", ""))
    if len(raw) != 6:
        sys.exit(f"bad MAC: {mac}")
    pkt = b"\xff" * 6 + raw * 16
    for t in targets:
        for port in (7, 9):
            s.sendto(pkt, (t, port))
s.close()
print("Magic packet sent.")
