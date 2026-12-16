import hashlib


def checksum():
    return hashlib.sha256(b"demo").hexdigest()

