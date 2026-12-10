#!/usr/bin/env python3
"""Negative test vectors for draft-ramadan-mboned-mcast-manifest-02 (proposed for -03).

Each vector is derived from the positive example of the draft's Test Vectors appendix, checked by a
reference implementation of Processing step 1 (signature, binding, freshness, count, hash_alg, ctx)
and step 2 (digest lookup). Run: python3 manifest_negative_vectors.py [--write-md F] [--write-json F]
Needs the `cryptography` package; the test skips without it.
"""
from __future__ import annotations
import hashlib, json, socket, struct, sys

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

K = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
OTHER = Ed25519PrivateKey.from_private_bytes(bytes(range(32, 64)))
PUB = K.public_key()
S, G, PORT, SID = socket.inet_aton("198.51.100.7"), socket.inet_aton("232.10.20.30"), 5004, 0xAABBCCDD
CTX = bytes.fromhex("fe68177dd329ee6fdd668cb43ebdeb6d2e4c2ae351fd25050ab68dd98af19214")
SENT = 1792972800
MAX_AUTH_MS = 200
PAYLOADS = [b"\x11" * 1400, b"\x22" * 1400]


def pseudo(n, port=PORT):
    return S + G + bytes([0, 0x11]) + struct.pack(">HHHI", n, port, port, SID)


def digest(p, port=PORT):
    return hashlib.sha256(pseudo(len(p), port) + p).digest()


DIG = [digest(p) for p in PAYLOADS]


def record(kid=1, epoch=17, mseq=1, first=1000, flags=0, sent=SENT, ctx=CTX, digs=DIG, hash_alg=1,
           count=None, key=K, port=PORT, magic=b"MHM2"):
    count = len(digs) if count is None else count
    body = magic + struct.pack(">IIQQHBBI", kid, epoch, mseq, first, count, hash_alg, flags, sent) + ctx + b"".join(digs)
    msg = b"mcast-manifest-v2\x00" + struct.pack(">I", SID) + S + G + struct.pack(">H", port) + body
    return body + key.sign(msg)


def flip(b, i):
    return b[:i] + bytes([b[i] ^ 1]) + b[i + 1:]


def verdict(rec, now=SENT, min_epoch=0, expect_ctx=CTX, kids=(1,), port=PORT, seen=()):
    """Processing step 1; returns the check that drops the record, or None if verified."""
    if not rec.startswith(b"MHM2"):
        return "not-a-record"          # step 2: a data datagram
    if not (164 <= len(rec) <= 1316) or (len(rec) - 132) % 32:
        return "length"
    kid, epoch, mseq, first, count, ha, flags, sent = struct.unpack(">IIQQHBBI", rec[4:32 + 4])
    if kid not in kids:
        return "unknown-kid"
    if (kid, epoch, mseq) in seen:
        return "duplicate"
    if epoch < min_epoch:
        return "epoch-below-floor"
    if sent < now - 7 - MAX_AUTH_MS / 1000 or sent > now + 6:
        return "sent-outside-freshness-window"
    if count != (len(rec) - 132) // 32:
        return "count-mismatch"
    if ha != 1:
        return "hash_alg-not-accepted"
    if expect_ctx is not None and rec[36:68] != expect_ctx:
        return "ctx-mismatch"
    msg = b"mcast-manifest-v2\x00" + struct.pack(">I", SID) + S + G + struct.pack(">H", port) + rec[:-64]
    try:
        PUB.verify(rec[-64:], msg)
    except InvalidSignature:
        return "signature"
    return None


POS = record()
VECTORS = [  # (id, description, record, kwargs, expected, how)
    ("N0", "Control: the positive record of the appendix", POS, {}, None, "unchanged"),
    ("N1", "One bit of the signature flipped", flip(POS, 195), {}, "signature", "octet 195 XOR 0x01"),
    ("N2", "One bit of a digest flipped, signature kept", flip(POS, 68), {}, "signature", "octet 68 XOR 0x01"),
    ("N3", "Signed by another Ed25519 key under the same kid", record(key=OTHER), {}, "signature", "key seed 20..3f"),
    ("N4", "Signed for another port: a record replayed onto a flow on port 5005", record(port=5005), {}, "signature", "signed_message uses port 5005"),
    ("N5", "kid not in the key set", record(kid=2), {}, "unknown-kid", "kid 2, receiver key set {1}"),
    ("N6", "epoch below the receiver's minEpoch (minEpoch 18)", POS, {"min_epoch": 18}, "epoch-below-floor", "receiver state"),
    ("N7", "sent 8 s behind the receiver's clock (limit 7 s + maxAuthDelayMs 200 ms)", record(sent=SENT - 8), {}, "sent-outside-freshness-window", "sent = 1792972792"),
    ("N8", "sent 7 s ahead of the receiver's clock (limit 6 s)", record(sent=SENT + 7), {}, "sent-outside-freshness-window", "sent = 1792972807"),
    ("N9", "count field 3, two digests present", record(count=3), {}, "count-mismatch", "count 3, length 196"),
    ("N10", "Length 195: not 132 + 32 x count", POS[:-1], {}, "length", "last octet removed"),
    ("N11", "hash_alg 64, in the range that is not a Suite ID", record(hash_alg=64), {}, "hash_alg-not-accepted", "hash_alg 0x40"),
    ("N12", "ctx of 32 zero octets, at a receiver that holds the context source", record(ctx=bytes(32)), {}, "ctx-mismatch", "ctx 00..00"),
    ("N13", "Magic \"MHM1\": not a record, a data datagram that matches no digest", b"MHM1" + POS[4:], {}, "not-a-record", "octet 3 = 0x31"),
    ("N14", "Second copy of a record already verified (kid 1, epoch 17, mseq 1)", POS, {"seen": ((1, 17, 1),)}, "duplicate", "receiver state"),
]
DATA_NEG = ("N15", "Data datagram: payload 0 with one bit flipped, against the verified record",
            flip(PAYLOADS[0], 0))


def render():
    out = ["# Negative test vectors for draft-ramadan-mboned-mcast-manifest (proposed for -03)", "",
           "Generated by `manifest_negative_vectors.py`; do not edit by hand. Each record is the positive",
           "record of the Test Vectors appendix of -02 (196 octets, 2 digests) altered as stated, and re-signed",
           "where the alteration is inside the signed region and the failure under test is not the signature.",
           "Receiver: clock = `sent` of the positive record (2026-10-26T00:00:00Z), maxAuthDelayMs 200, key set {kid 1}",
           "with the public key of the appendix, no record yet verified, flow context as in the appendix, unless the",
           "row says otherwise. Common inputs are those of the appendix.", "",
           "| Id | Case | Dropped by (Processing step 1 unless stated) |", "|---|---|---|"]
    for i, d, r, kw, exp, how in VECTORS:
        assert verdict(r, **kw) == exp, (i, verdict(r, **kw))
        out.append(f"| {i} | {d} ({how}) | {exp or 'none: verified'} |")
    n15 = DATA_NEG
    assert digest(n15[2]) not in DIG
    out += [f"| {n15[0]} | {n15[1]} | step 2: its digest is in no pending entry, so it is held and dropped at expiry, never admitted |", ""]
    out += ["Where two checks apply, the earlier one in the order of step 1 is named; a receiver that checks in that",
            "order reports the same cause. A record dropped here MUST NOT admit any datagram.", ""]
    for i, d, r, kw, exp, how in VECTORS:
        out += [f"## {i}: {d}", "", "~~~"]
        h = r.hex()
        out += [h[j:j + 32] for j in range(0, len(h), 32)]
        out += ["~~~", ""]
    out += [f"## {n15[0]}: {n15[1]}", "", "Payload 0 of the appendix (0x11 repeated 1400 times) with octet 0 set to 0x10; its sha-256 digest over the",
            f"pseudoheader and payload is `{digest(n15[2]).hex()}`, not `{DIG[0].hex()}`.", ""]
    return "\n".join(out)


def render_json():
    """Machine-readable form for consumers (WPT negatives, other implementations)."""
    rows = [{"id": i, "case": d, "record_hex": r.hex(), "receiver": {k: (list(map(list, v)) if k == "seen" else v) for k, v in kw.items()},
             "drop": exp} for i, d, r, kw, exp, how in VECTORS]
    rows.append({"id": DATA_NEG[0], "case": DATA_NEG[1], "datagram_hex": DATA_NEG[2].hex(),
                 "digest_hex": digest(DATA_NEG[2]).hex(), "drop": "step-2-no-pending-digest"})
    return json.dumps({"draft": "draft-ramadan-mboned-mcast-manifest", "proposed_for": "-03",
                       "clock": SENT, "pubkey_hex": PUB.public_bytes_raw().hex(), "vectors": rows}, indent=1) + "\n"


if __name__ == "__main__":
    render()  # asserts every verdict
    if len(sys.argv) == 5 and sys.argv[1] == "--write-md" and sys.argv[3] == "--write-json":
        open(sys.argv[2], "w").write(render())
        open(sys.argv[4], "w").write(render_json())
    else:
        print(render())
