#!/usr/bin/env python3
"""Negative test vectors for draft-ramadan-mboned-mcast-manifest-02 (proposed for -03).

Each vector is derived from the positive example of the draft's Test Vectors appendix, checked by a
reference implementation of Processing step 1 (signature, binding, key range, epoch and mseq windows,
freshness, count, hash_alg, sequence bound, ctx) and step 2 (digest lookup). Run: python3 manifest_negative_vectors.py [--write-md F] [--write-json F]
Needs the `cryptography` package; the test fails without it.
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
SEQ_MAX = 2**53 - 1
MAX_AUTH_MS = 200
PAYLOADS = [b"\x11" * 1400, b"\x22" * 1400]


def pseudo(n, port=PORT):
    return S + G + bytes([0, 0x11]) + struct.pack(">HHHI", n, port, port, SID)


def digest(p, port=PORT):
    return hashlib.sha256(pseudo(len(p), port) + p).digest()


DIG = [digest(p) for p in PAYLOADS]


def record(kid=1, epoch=17, mseq=1, first=1000, flags=0, sent=SENT, ctx=CTX, digs=DIG, hash_alg=1,
           count=None, key=K, port=PORT, magic=b"MHM2", s=S, g=G, sid=SID):
    count = len(digs) if count is None else count
    body = magic + struct.pack(">IIQQHBBI", kid, epoch, mseq, first, count, hash_alg, flags, sent) + ctx + b"".join(digs)
    msg = b"mcast-manifest-v2\x00" + struct.pack(">I", sid) + s + g + struct.pack(">H", port) + body
    return body + key.sign(msg)


def flip(b, i):
    return b[:i] + bytes([b[i] ^ 1]) + b[i + 1:]


def verdict(rec, now=SENT, min_epoch=0, expect_ctx=CTX, keys=((1, 1),), port=PORT, seen=(),
            current_epoch=None, grace_epoch=None, highest_mseq=None, closed_at=None):
    """Processing step 1; returns the check that drops the record, or None if verified.

    keys: (kid, firstEpoch) pairs. current_epoch: None until a record has verified. grace_epoch: the
    previous epoch while its grace period runs, else None. highest_mseq and closed_at (the mseq whose
    record set the epoch-end flag) are the receiver's state for this record's (kid, epoch).
    """
    if not rec.startswith(b"MHM2"):
        return "not-a-record"          # step 2: a data datagram
    if not (164 <= len(rec) <= 1316) or (len(rec) - 132) % 32:
        return "length"
    kid, epoch, mseq, first, count, ha, flags, sent = struct.unpack(">IIQQHBBI", rec[4:32 + 4])
    first_epochs = dict(keys)
    if kid not in first_epochs:
        return "unknown-kid"
    lo = first_epochs[kid]
    hi = min((f for f in first_epochs.values() if f > lo), default=None)  # next larger firstEpoch
    if epoch < lo or (hi is not None and epoch >= hi):
        return "epoch-outside-kid-range"
    if (kid, epoch, mseq) in seen:
        return "duplicate"
    if current_epoch is None:
        if epoch < min_epoch:
            return "epoch-below-floor"
    elif epoch < current_epoch and epoch != grace_epoch:
        return "epoch-below-current"
    if highest_mseq is not None and mseq + 64 <= highest_mseq:
        return "mseq-below-replay-floor"
    if closed_at is not None and mseq > closed_at:
        return "mseq-after-epoch-end"
    if sent < now - 7 - MAX_AUTH_MS / 1000 or sent > now + 6:
        return "sent-outside-freshness-window"
    if count != (len(rec) - 132) // 32:
        return "count-mismatch"
    if ha != 1:
        return "hash_alg-not-accepted"
    if first + count - 1 > SEQ_MAX:
        return "sequence-above-2^53-1"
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
    # Stateful: the receiver has already verified records of this channel, as each row's receiver state says.
    ("N16", "mseq at the replay floor: mseq 1 when the highest verified mseq of (kid 1, epoch 17) is 65",
     POS, {"current_epoch": 17, "highest_mseq": 65}, "mseq-below-replay-floor", "receiver state; 1 + 64 <= 65"),
    ("N17", "Control: mseq 1 just above the replay floor, highest verified mseq 64",
     POS, {"current_epoch": 17, "highest_mseq": 64}, None, "receiver state; 1 + 64 > 64"),
    ("N18", "Unauthorized rollover: kid 1 signs epoch 18, but kid 2 signs from firstEpoch 18",
     record(epoch=18), {"keys": ((1, 1), (2, 18))}, "epoch-outside-kid-range",
     "epoch 18; key set {kid 1 firstEpoch 1, kid 2 firstEpoch 18}"),
    ("N19", "Epoch below the signing kid's firstEpoch: kid 1 with firstEpoch 18 signs epoch 17",
     POS, {"keys": ((1, 18),)}, "epoch-outside-kid-range", "key set {kid 1 firstEpoch 18}"),
    ("N20", "mseq 2 after the record with mseq 1 closed epoch 17 (epoch-end flag)",
     record(mseq=2), {"current_epoch": 17, "highest_mseq": 1, "closed_at": 1}, "mseq-after-epoch-end",
     "mseq 2; receiver state: epoch 17 closed at mseq 1"),
    ("N21", "Previous epoch after its grace period: a record of epoch 17 once epoch 18 is current",
     POS, {"current_epoch": 18}, "epoch-below-current", "receiver state: epoch 18 current, grace period of 17 ended"),
    ("N22", "Control: the same record within the grace period of epoch 17",
     POS, {"current_epoch": 18, "grace_epoch": 17}, None, "receiver state: epoch 18 current, 17 in its grace period"),
    ("N23", "first_seq + count - 1 = 2^53: first_seq 2^53 - 1, count 2",
     record(first=SEQ_MAX), {}, "sequence-above-2^53-1", "first_seq 0x1fffffffffffff"),
    ("N24", "Control: first_seq + count - 1 = 2^53 - 1: first_seq 2^53 - 2, count 2",
     record(first=SEQ_MAX - 1), {}, None, "first_seq 0x1ffffffffffffe"),
    ("N25", "Signed for another source S (198.51.100.8)", record(s=socket.inet_aton("198.51.100.8")), {},
     "signature", "signed_message uses S 198.51.100.8"),
    ("N26", "Signed for another group G (232.10.20.31)", record(g=socket.inet_aton("232.10.20.31")), {},
     "signature", "signed_message uses G 232.10.20.31"),
    ("N27", "Signed for another streamId (0xAABBCCDE)", record(sid=SID + 1), {},
     "signature", "signed_message uses streamId 0xAABBCCDE"),
    ("N29", "Control: minEpoch 18 no longer applies once a record has verified (epoch 17 current)",
     POS, {"min_epoch": 18, "current_epoch": 17}, None, "receiver state; minEpoch 18"),
    # Two checks apply; the earlier one in the order of step 1 is named.
    ("N30", "epoch below minEpoch 18 and sent 8 s behind the clock",
     record(sent=SENT - 8), {"min_epoch": 18}, "epoch-below-floor", "sent = 1792972792; receiver state"),
    ("N31", "Previous epoch after its grace period, mseq also at that epoch's replay floor",
     POS, {"current_epoch": 18, "highest_mseq": 65}, "epoch-below-current",
     "receiver state: epoch 18 current, grace period of 17 ended; highest verified mseq of epoch 17 is 65"),
    # No vector orders the replay floor against the epoch end: the closing record (mseq c) passed the floor, so
    # c + 64 > highest verified mseq, which no later record can raise, so an mseq after c is never below the floor.
]
DATA_NEG = [  # (id, description, payload, port it arrives on, note, text after the digest)
    ("N15", "Data datagram: payload 0 with one bit flipped, against the verified record", flip(PAYLOADS[0], 0), PORT,
     "Payload 0 of the appendix (0x11 repeated 1400 times) with octet 0 set to 0x10", ""),
    ("N28", "Data datagram: payload 0 unchanged, arriving on port 5050, against the verified record of port 5004",
     PAYLOADS[0], 5050, "Payload 0 of the appendix unchanged, hashed with the pseudoheader of the port it arrived on (5050)",
     "A receiver that drops it earlier, because it arrived on a port other than the record's, is equally conformant."),
]


def render():
    out = ["# Negative test vectors for draft-ramadan-mboned-mcast-manifest (proposed for -03)", "",
           "Generated by `manifest_negative_vectors.py`; do not edit by hand. Each record is the positive",
           "record of the Test Vectors appendix of -02 (196 octets, 2 digests) altered as stated, and re-signed",
           "where the alteration is inside the signed region and the failure under test is not the signature.",
           "Receiver: clock = `sent` of the positive record (2026-10-26T00:00:00Z), maxAuthDelayMs 200, key set {kid 1,",
           "firstEpoch 1} with the public key of the appendix, no record yet verified, flow context as in the appendix,",
           "unless the row says otherwise. Common inputs are those of the appendix. Rows marked receiver state hold",
           "verified state for the record's (kid, epoch): the current epoch, the previous epoch in its grace period,",
           "the highest verified mseq, or the mseq whose record set the epoch-end flag. Rows marked Control verify.", "",
           "| Id | Case | Dropped by (Processing step 1 unless stated) |", "|---|---|---|"]
    rows = []
    for i, d, r, kw, exp, how in VECTORS:
        assert verdict(r, **kw) == exp, (i, verdict(r, **kw))
        rows.append((i, f"| {i} | {d} ({how}) | {exp or 'none: verified'} |"))
    for i, d, p, port, *_ in DATA_NEG:
        assert digest(p, port=port) not in DIG, i
        rows.append((i, f"| {i} | {d} | step 2: its digest is in no pending entry, so it is held and dropped at expiry, never admitted |"))
    out += [row for _, row in sorted(rows, key=lambda t: int(t[0][1:]))] + [""]
    out += ["Where two checks apply, the earlier one in the order of step 1 is named; a receiver that checks in that",
            "order reports the same cause. A record dropped here MUST NOT admit any datagram.", ""]
    for i, d, r, kw, exp, how in VECTORS:
        out += [f"## {i}: {d}", "", "~~~"]
        h = r.hex()
        out += [h[j:j + 32] for j in range(0, len(h), 32)]
        out += ["~~~", ""]
    for i, d, p, port, note, after in DATA_NEG:
        out += [f"## {i}: {d}", "", f"{note}; its sha-256 digest over the",
                f"pseudoheader and payload is `{digest(p, port=port).hex()}`, not `{DIG[0].hex()}`."] + ([after] if after else []) + [""]
    return "\n".join(out)


def json_state(k, v):
    if k == "keys":
        return [{"kid": kid, "firstEpoch": f} for kid, f in v]
    return list(map(list, v)) if k == "seen" else v


def render_json():
    """Machine-readable form for consumers (WPT negatives, other implementations)."""
    rows = [{"id": i, "case": d, "record_hex": r.hex(), "receiver": {k: json_state(k, v) for k, v in kw.items()},
             "drop": exp} for i, d, r, kw, exp, how in VECTORS]
    rows += [{"id": i, "case": d, "datagram_hex": p.hex(), "port": port, "digest_hex": digest(p, port=port).hex(),
              "drop": "step-2-no-pending-digest"} for i, d, p, port, *_ in DATA_NEG]
    return json.dumps({"draft": "draft-ramadan-mboned-mcast-manifest", "proposed_for": "-03",
                       "clock": SENT, "pubkey_hex": PUB.public_bytes_raw().hex(), "vectors": rows}, indent=1) + "\n"


if __name__ == "__main__":
    render()  # asserts every verdict
    if len(sys.argv) == 5 and sys.argv[1] == "--write-md" and sys.argv[3] == "--write-json":
        open(sys.argv[2], "w").write(render())
        open(sys.argv[4], "w").write(render_json())
    else:
        print(render())
