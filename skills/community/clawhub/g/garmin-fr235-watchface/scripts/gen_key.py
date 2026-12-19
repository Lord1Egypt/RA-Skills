# -*- coding: utf-8 -*-
"""Generate a Connect IQ developer signing key (RSA-4096, PKCS#8 DER).

Usage:
    python gen_key.py [output.der]

If no path is given, writes developer_key.der into the current directory.
The same key must be used for every build that targets the same installed app,
otherwise the watch will reject the update as a different developer.
"""
import sys
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

out = sys.argv[1] if len(sys.argv) > 1 else 'developer_key.der'
key = rsa.generate_private_key(public_exponent=65537, key_size=4096)
pem = key.private_bytes(
    encoding=serialization.Encoding.DER,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption(),
)
with open(out, 'wb') as f:
    f.write(pem)
print('developer key written:', len(pem), 'bytes ->', out)
