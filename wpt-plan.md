# Web Platform Tests plan

The proposal is not ready for a WPT submission until an independent user agent can run these
tests without implementation-specific hooks. Tests use a local HTTPS sender fixture and a fake
authenticated receive service so that no test depends on public multicast routing. Step numbers
refer to the [processing model](https://blockcast.github.io/multicast-receive/#processing-model).

## API and permission contract

- Constructor rejects malformed, wrong-family, non-SSM, and out-of-range inputs before network
  activity.
  Accepted groups are exactly 232.0.0.0/8 minus 232.0.0.0/24 and 232.128.0.0/24, and
  ff3e::8000:0000 to ff3e::ffff:ffff; `localPort` outside 1024-65535 throws `TypeError`.
- A new membership delivers nothing for 1 to 3 s after the join, warm or cold; datagrams in the hold
  are dropped, not buffered (step 6). With a fake receive service that sends from the join, `opened`
  stays pending for at least 1 s after construction, then resolves on the first delivered datagram,
  and that datagram is the first one in the first `readable` chunk. The service's record shows that it
  arrived at least 1 s after the join, so a user agent that buffers the hold and delivers it late fails.
- A first open requests the multicast capability and records allow, allow-once, and deny outcomes
  per origin and profile. Deny rejects `opened` with `NotAllowedError` (step 2).
- Dismissing the prompt is not an outcome (step 2): `opened` stays pending for every open that shares
  the prompt until `close()` ends it, and the dismissal counts toward any automatic block exactly as
  an unanswered prompt does.
- An existing grant opens without another prompt. Revocation closes every active receiver for the
  origin with `consent-withdrawn` and prevents the next open without a new grant (step 2).
- Private and ephemeral profiles do not persist or copy grants (step 2). In such a profile:
  - an open that would prompt shows no prompt, makes no consent fetch or join, and stays pending until
    `close()` ends it;
  - `navigator.permissions.query()` reports `prompt`, as in a profile without a grant (the
    specification does not define the permission name yet, so this case waits until it does);
  - the open has the prompt's other observable effects, such as leaving fullscreen;
  - `MulticastReceiver` is still exposed in Window.
- Permissions Policy and embedded-origin delegation are enforced.
- `MulticastReceiver` is exposed in Window only: `typeof MulticastReceiver` is `'undefined'` in
  dedicated, shared, and service workers, in ordinary and private profiles. No case opens a receiver
  from a worker; worker cases are future work.

## Consent, authentication, and lifecycle

- The consent fetch at open enforces HTTPS, ordinary CSP/CORS/mixed-content checks, exact origin and
  channel authorization, and the specified failure timing. A re-fetch applies no `connect-src`, checks
  `Access-Control-Allow-Origin` by exact comparison in place of CORS, and closes with the reason its
  evaluation order gives.
- Invalid signatures, unknown keys, replay, malformed manifests, stale `sent` values, and
  unauthorized rollovers deliver no datagram and cause a gap or a `NetworkError` (step 4).
- Negative authorization cases at open (step 3). None joins or delivers a datagram.
  - A consent document that passes every check and names the origin, but lists no channel for the
    opened (source, group, port), or lists the channel only with an unusable key set (no key, more than
    four, a repeated `kid` or `firstEpoch`, a `publicKey` that is not 32 octets), rejects `opened` with
    `NotAllowedError`.
  - The port alone is enough to mismatch: with only (S, 232.10.20.30, 5050) listed, an open of that
    source and group with `localPort` 5004 rejects with `NotAllowedError`.
  - An otherwise valid document whose `Access-Control-Allow-Origin` is `*` or `null` does not
    authorize the origin and rejects with `NetworkError`.
  - A failed fetch, a certificate without an `iPAddress` SAN for S, a redirect, and a malformed
    document reject with `NetworkError`, never `NotAllowedError`.
  - Every `NetworkError` above comes no earlier than 2 s after construction.
- DNSSEC locator profile cases, deferred until the IETF locator record type and wire encoding are
  standardized. The fixture publishes a
  DNSSEC-validated locator for a delegated HTTPS host and checks that the user agent rejects an
  unsigned, bogus, expired, or alias-outside-the-validated-chain answer; accepts the delegated host
  only when its certificate and authenticated binding name the same source; and still requires exact
  origin and `(source, group, port)` authorization. A single-channel response at or below 16 KiB is accepted, a larger single-channel response is
  rejected before join, and a multi-channel response at or below 64 KiB is accepted while a larger one
  is rejected. The fixture also checks credentials omitted, cache mode default at open, redirect error,
  CSP/mixed-content/Local Network Access enforcement, and NetworkError for locator or DNSSEC failure. The fixture changes the locator, its TTL, and the RRSIG deadline to
  verify the earlier freshness deadline, partitioned cache reuse, revalidation, withdrawal, and
  `network` close on failed DNSSEC revalidation. Page script cannot select the locator or resolver.
- Re-fetch cases (step 3). The fixture serves the shortest lifetime, 60 s, and changes its answer after
  the open.
  - A usable document that omits the channel or its whole key set, or a success response whose
    `Access-Control-Allow-Origin` is missing or is not exactly the origin: `closed` resolves with
    `consent-withdrawn`.
  - A transport or TLS failure, a redirect, a non-success status, a response over the size or duration
    bound, or a document that cannot be used as a whole: `closed` resolves with `network`.
- A trip of the bitrate breaker or of the loss breaker resolves `closed` with `oversubscribed`
  (step 7).
- Every close other than `close()` or a cancel of `readable` errors `readable` with `NetworkError`, and
  a pending `read()` rejects with it. `close()` and a cancel close `readable` normally and resolve
  `closed` with `closed` (steps 7 and 8).
- When an open fails for a reason other than `close()`, `closed` rejects with the error that rejected
  `opened` and fires no `unhandledrejection` event of its own. `close()` before `opened` settles rejects
  `opened` with `AbortError` and resolves `closed` with `closed` (step 8).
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
  document destruction follow the specified ordering and idempotence rules.

## Transport and families

- Native IPv4 uses IGMPv3 source filtering and native IPv6 uses MLDv2 source filtering.
- The fixture exercises IPv4-in-IPv4, IPv4-in-IPv6, IPv6-in-IPv4, and IPv6-in-IPv6 AMT where the
  user agent advertises those capabilities. Unsupported combinations reject consistently without
  selecting a wrong-family relay.
- Before `opened` resolves, native silence with no relay answer, or with a relay that sends no data,
  leaves `opened` pending until the fallback deadline. It then rejects with `NetworkError`, no earlier
  than 2 s after construction, and the fixture records no remaining membership (step 5 and
  [platform conformance](https://blockcast.github.io/multicast-receive/#platform-conformance)).
- After `opened` resolves, silence, authenticated path switching, and cleanup are observable only
  through the defined browser diagnostics and close semantics.

## Resource and privacy behavior

- Missing, zero, stale, or conflicting `maxBitrate` rejects admission. A valid ceiling is
  not reported as an observed receive rate.
- `ecn` and `receiveTime` use the specified values and timing coarsening. Diagnostics may expose
  path details to developer tools, while page script cannot select a relay or read its address.
- Active-membership indicators are browser-owned, accessible, revocable, and remain present while
  a membership is active in the background.

The platform matrix in [implementation-status.md](implementation-status.md) records which user
agents have run this plan. A source-only or unit-only result is not an end-to-end pass.
