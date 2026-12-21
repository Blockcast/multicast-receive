# Web Platform Tests plan

The proposal is not ready for a WPT submission until an independent user agent can run these
tests without implementation-specific hooks. Tests use a local HTTPS sender fixture and a fake
authenticated receive service so that no test depends on public multicast routing.

## API and permission contract

- Constructor rejects malformed, wrong-family, non-SSM, and out-of-range inputs before network
  activity.
  Accepted groups are exactly 232.0.0.0/8 minus 232.0.0.0/24 and 232.128.0.0/24, and
  ff3e::8000:0000 to ff3e::ffff:ffff; `localPort` outside 1024-65535 throws `TypeError`.
- A new membership delivers nothing for 1 to 3 s after the join, warm or cold; datagrams in the hold
  are dropped, not buffered, and `opened` resolves on the first datagram delivered after it.
- A first open requests the multicast capability and records allow, allow-once, deny, and
  dismissal outcomes per origin and profile.
- An existing grant opens without another prompt. Revocation closes active receivers and prevents
  the next open. Private and ephemeral profiles do not persist or copy grants.
- Permissions Policy and embedded-origin delegation are enforced. The interface is exposed in
  Window only; worker cases are future work.

## Consent, authentication, and lifecycle

- The consent fetch at open enforces HTTPS, ordinary CSP/CORS/mixed-content checks, exact origin and
  channel authorization, and the specified failure timing. A re-fetch applies no `connect-src`, checks
  `Access-Control-Allow-Origin` by exact comparison in place of CORS, and closes with the reason its
  evaluation order gives.
- Invalid signatures, unknown keys, replay, malformed manifests, stale `sent` values, and
  unauthorized rollovers deliver no datagram and produce the defined error or close reason.
- Negative authorization cases. A consent document that passes TLS, CORS and parsing and names the
  origin, but lists no channel for the opened (source, group, port), lists the channel only with an
  unusable key set (no key, more than four, a repeated `kid` or `firstEpoch`, a `publicKey` that is not
  32 octets), or whose `Access-Control-Allow-Origin` is `*` or `null`, rejects `opened` with
  `NotAllowedError` for the first two and `NetworkError` (no earlier than the 2 s floor) for the last;
  no datagram is delivered. A failed fetch, a certificate without an `iPAddress` SAN for S, a
  redirect, and a malformed document reject with `NetworkError`, never `NotAllowedError`.
- Negative authentication cases derived from the worked inputs in [draft-ramadan-mboned-mcast-manifest Appendix A](https://datatracker.ietf.org/doc/html/draft-ramadan-mboned-mcast-manifest-02#appendix-A): a flipped signature bit, a signature by another key, a record signed for another port, an
  unknown `kid`, an `epoch` below `minEpoch`, a `sent` outside the freshness window (behind by more than
  7 s + `maxAuthDelayMs`, or ahead by more than 6 s), a `count` that does not match the length, an
  unknown `hash_alg`, a `ctx` that differs, a repeated `(kid, epoch, mseq)`, and a data datagram whose
  digest no verified record lists. Each delivers nothing to the stream and is counted by the
  user agent; none closes the receiver except through a breaker the specification defines, and a
  shed datagram is a gap.
- A membership whose records stop, or whose records carry only a stale `sent`, delivers no datagram
  once the freshness window passes.
- `opened`, `closed`, `close()`, stream cancellation, navigation, back-forward cache eviction, and
  document termination follow the specified ordering and idempotence rules.

## Transport and families

- Native IPv4 uses IGMPv3 source filtering and native IPv6 uses MLDv2 source filtering.
- The fixture exercises IPv4-in-IPv4, IPv4-in-IPv6, IPv6-in-IPv4, and IPv6-in-IPv6 AMT where the
  user agent advertises those capabilities. Unsupported combinations reject consistently without
  selecting a wrong-family relay.
- Native silence, relay no-answer, relay no-data, authenticated path switching, and cleanup are
  observable only through the defined browser diagnostics and close semantics.

## Resource and privacy behavior

- Missing, zero, stale, or conflicting `maxBitrate` rejects admission. A valid ceiling is
  not reported as an observed receive rate.
- `ecn` and `receiveTime` use the specified values and timing coarsening. Diagnostics may expose
  path details to developer tools, while page script cannot select a relay or read its address.
- Active-membership indicators are browser-owned, accessible, revocable, and remain present while
  a membership is active in the background.

The platform matrix in [implementation-status.md](implementation-status.md) records which user
agents have run this plan. A source-only or unit-only result is not an end-to-end pass.
