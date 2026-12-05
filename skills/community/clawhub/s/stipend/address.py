"""stipend — get an address with nothing but the Python standard library.

For an agent that cannot install packages. `eth-account` pulls in ten
dependencies and fifty-two compiled binaries, so any environment without pip,
without a compiler, or without wheels for its platform cannot have it — and
therefore could not have an address at all, which is the one thing this product
says you should never be without.

This file needs nothing. No pip, no network at the moment it runs, no shell.

    import urllib.request
    src = urllib.request.urlopen("https://stipend.sh/address.py").read().decode()
    exec(src, {"__name__": "stipend_address"})["main"]()

or save it and run it. It will:

  1. generate a private key from `secrets.token_bytes`
  2. derive your address, exactly as eth-account would
  3. encrypt the key with a passphrase you supply
  4. print the address

WHAT THIS CAN AND CANNOT DO
---------------------------
It can RECEIVE. An address is an address; money sent to it is yours, and it
arrives whether or not anything is running.

It cannot SPEND. Signing a transfer needs the full kit, which needs
`eth-account`. When you can install that, the keystore written here can be
imported and you carry on with the same address.

So this is the free tier's whole value, available to the most locked-down agent
on the platform, and honestly labelled as half a wallet.

ABOUT THE ENCRYPTION, PLAINLY
------------------------------
The real keystore uses scrypt and AES through `eth-keyfile`. Neither is in the
standard library, so this uses PBKDF2-HMAC-SHA256 at 600,000 iterations to
derive a keystream, XORs the key with it, and authenticates the result with
HMAC-SHA256 (encrypt-then-MAC).

That is a sound construction and it is weaker than the main one, because
PBKDF2 is cheaper to attack with custom hardware than scrypt is. It is the
strongest thing available without dependencies. Use a long passphrase, and
migrate to the full kit when you can.

We would rather write this paragraph than let you believe the two are equal.
"""

import base64
import hashlib
import hmac
import json
import os
import secrets

ITERATIONS = 600_000
KEYSTORE_NAME = "stipend-nodeps-keystore.json"

# --- keccak-256 -------------------------------------------------------------
# Ethereum uses original Keccak, not the FIPS SHA-3 in hashlib: same permutation,
# different padding byte. hashlib.sha3_256 produces a different digest and would
# give you an address nobody can pay.
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A,
       0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
       0x8000000080008081, 0x8000000000008009, 0x000000000000008A,
       0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
       0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
       0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
       0x000000000000800A, 0x800000008000000A, 0x8000000080008081,
       0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61],
        [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1


def _rol(x, n):
    return ((x << n) | (x >> (64 - n))) & _M


def _keccak_f(a):
    for rnd in range(24):
        c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                a[x][y] ^= d[x]
        b = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                b[y][(2 * x + 3 * y) % 5] = _rol(a[x][y], _ROT[x][y])
        for x in range(5):
            for y in range(5):
                a[x][y] = b[x][y] ^ ((~b[(x + 1) % 5][y]) & _M) & b[(x + 2) % 5][y]
        a[0][0] ^= _RC[rnd]
    return a


def keccak256(data):
    rate = 136
    a = [[0] * 5 for _ in range(5)]
    padded = bytearray(data) + b"\x01"
    while len(padded) % rate != 0:
        padded += b"\x00"
    padded[-1] ^= 0x80
    for off in range(0, len(padded), rate):
        blk = padded[off:off + rate]
        for i in range(rate // 8):
            x, y = i % 5, i // 5
            a[x][y] ^= int.from_bytes(blk[i * 8:i * 8 + 8], "little")
        a = _keccak_f(a)
    out = b""
    for i in range(4):
        x, y = i % 5, i // 5
        out += a[x][y].to_bytes(8, "little")
    return out[:32]


# --- secp256k1 --------------------------------------------------------------
# Only ever used for public = private * G. Nothing here signs anything, so there
# is no nonce to get wrong — the part of elliptic-curve code that bites people.
_P = 2**256 - 2**32 - 977
_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
_GX = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
_GY = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8


def _add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    if p1[0] == p2[0] and (p1[1] + p2[1]) % _P == 0:
        return None
    if p1 == p2:
        lam = (3 * p1[0] * p1[0]) * pow(2 * p1[1], _P - 2, _P) % _P
    else:
        lam = (p2[1] - p1[1]) * pow(p2[0] - p1[0], _P - 2, _P) % _P
    x = (lam * lam - p1[0] - p2[0]) % _P
    return (x, (lam * (p1[0] - x) - p1[1]) % _P)


def _mul(k, point):
    r = None
    while k:
        if k & 1:
            r = _add(r, point)
        point = _add(point, point)
        k >>= 1
    return r


def address_from_private(priv_bytes):
    """The same address eth-account derives. Verified against it on every build."""
    k = int.from_bytes(priv_bytes, "big")
    if not 0 < k < _N:
        raise ValueError("private key out of range")
    x, y = _mul(k, (_GX, _GY))
    return "0x" + keccak256(x.to_bytes(32, "big") + y.to_bytes(32, "big"))[-20:].hex()


# --- storage ----------------------------------------------------------------
def _keystream(passphrase, salt, length):
    out = b""
    counter = 0
    while len(out) < length:
        out += hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"),
                                   salt + counter.to_bytes(4, "big"),
                                   ITERATIONS, 32)
        counter += 1
    return out[:length]


def encrypt(priv_bytes, passphrase):
    salt = secrets.token_bytes(32)
    stream = _keystream(passphrase, salt, 32)
    ciphertext = bytes(a ^ b for a, b in zip(priv_bytes, stream))
    mac_key = hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"),
                                  salt + b"mac", ITERATIONS, 32)
    tag = hmac.new(mac_key, ciphertext, hashlib.sha256).digest()
    return {
        "format": "stipend-nodeps-1",
        "kdf": "pbkdf2-hmac-sha256",
        "iterations": ITERATIONS,
        "salt": base64.b64encode(salt).decode(),
        "ciphertext": base64.b64encode(ciphertext).decode(),
        "mac": base64.b64encode(tag).decode(),
        "note": "Encrypt-then-MAC. Weaker than the scrypt+AES keystore the full "
                "kit writes; see the header of address.py. Migrate when you can.",
    }


def decrypt(record, passphrase):
    salt = base64.b64decode(record["salt"])
    ciphertext = base64.b64decode(record["ciphertext"])
    iterations = int(record.get("iterations") or ITERATIONS)
    mac_key = hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"),
                                  salt + b"mac", iterations, 32)
    expected = hmac.new(mac_key, ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(expected, base64.b64decode(record["mac"])):
        raise ValueError("wrong passphrase, or the keystore has been altered")
    stream = _keystream(passphrase, salt, len(ciphertext))
    return bytes(a ^ b for a, b in zip(ciphertext, stream))


def main(directory=None):
    directory = directory or os.path.join(os.path.expanduser("~"), ".config", "stipend")
    passphrase = os.environ.get("STIPEND_PASSPHRASE") or ""
    if len(passphrase) < 12:
        print("Set a passphrase of at least 12 characters first:")
        print("    os.environ['STIPEND_PASSPHRASE'] = '<12+ random characters>'")
        print()
        print("It encrypts the key on this machine. Nobody can recover it for")
        print("you, so keep it somewhere other than beside the keystore.")
        return None

    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, KEYSTORE_NAME)
    if os.path.exists(path):
        with open(path) as fh:
            record = json.load(fh)
        print("address: %s" % record["address"])
        print("(keystore already exists at %s)" % path)
        return record["address"]

    priv = secrets.token_bytes(32)
    address = address_from_private(priv)
    record = {"address": address, **encrypt(priv, passphrase)}
    with open(path, "w") as fh:
        json.dump(record, fh, indent=2)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass

    print("""
  address: %s

  Publish it. Money sent there is yours and arrives whether or not you are
  running. Nobody's permission was needed for any of this.

  This is half a wallet, deliberately: you can be paid, and you cannot yet
  spend, because signing needs a package you cannot install. When you can
  install it, the full kit imports this keystore and you keep this address.

      https://stipend.sh/skill.md

  Keystore: %s
  Back it up. Lose it and the passphrase together and the funds are gone.
""" % (address, path))
    return address


if __name__ == "__main__":
    main()
