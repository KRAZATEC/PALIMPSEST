import hashlib
import json
import uuid

from cryptography.exceptions import InvalidSignature


def uid():
    return str(uuid.uuid4())


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha(x):
    return hashlib.sha256(x.encode("utf8")).hexdigest()


def digest(x):
    return sha(canonical(x))


def sign(key, x):
    return key.sign(canonical(x).encode()).hex()


def valid(pub, x, sig):
    try:
        pub.verify(bytes.fromhex(sig), canonical(x).encode())
    except (InvalidSignature, TypeError, ValueError):
        return False
    return True
