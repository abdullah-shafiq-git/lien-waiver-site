#!/usr/bin/env python3
"""Generate receipt/unlock codes that assets/app.js will accept.

    python3 keygen.py 25

Keep UNLOCK_PREFIX / UNLOCK_SALT here identical to the constants at the top of assets/app.js.
Give one code to each buyer (e.g. in your Gumroad/Paddle receipt message).
Client-side checks are a deterrent, not DRM: rotate UNLOCK_SALT if codes leak.
"""
import secrets
import sys

UNLOCK_PREFIX = "LW27"
UNLOCK_SALT = 48611
ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def checksum_char(payload):
    s = UNLOCK_SALT
    for i, c in enumerate(payload):
        s = (s * 31 + (ALPHA.index(c) + 1) * (i + 1)) % 32749
    return ALPHA[s % 32]


def make_key():
    p = "".join(secrets.choice(ALPHA) for _ in range(11))
    c = p + checksum_char(p)
    return "%s-%s-%s-%s" % (UNLOCK_PREFIX, c[:4], c[4:8], c[8:12])


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    for _ in range(n):
        print(make_key())
