# Synthetic scanner input only. Intentionally weak digest.
import hashlib


def checksum():
    return hashlib.md5(b"demo").hexdigest()

