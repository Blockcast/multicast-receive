# Web Platform Tests plan

The proposal is not ready for a WPT submission until an independent user agent can run these
tests without implementation-specific hooks. Tests use a local HTTPS sender fixture and a fake
authenticated receive service so that no test depends on public multicast routing.

## API and permission contract

- Constructor rejects malformed, wrong-family, non-SSM, and out-of-range inputs before network
  activity.
- A first open requests the multicast capability and records allow, allow-once, deny, and
  dismissal outcomes per origin and profile.
- An existing grant opens without another prompt. Revocation closes active receivers and prevents
  the next open. Private and ephemeral profiles do not persist or copy grants.
- Permissions Policy and embedded-origin delegation are enforced. A dedicated worker can reuse an
  existing grant, cannot prompt, and closes its memberships when terminated.

## Consent, authentication, and lifecycle

- Consent fetches enforce HTTPS, ordinary CSP/CORS/mixed-content checks, exact origin and channel
  authorization, and the specified failure timing.
- Invalid signatures, unknown keys, replay, malformed manifests, expired authorization, and
  unauthorized rollovers deliver no datagram and produce the defined error or close reason.
- `opened`, `closed`, `close()`, stream cancellation, navigation, back-forward cache eviction, and
  document or worker termination follow the specified ordering and idempotence rules.

## Transport and families

- Native IPv4 uses IGMPv3 source filtering and native IPv6 uses MLDv2 source filtering.
- The fixture exercises IPv4-in-IPv4, IPv4-in-IPv6, IPv6-in-IPv4, and IPv6-in-IPv6 AMT where the
  user agent advertises those capabilities. Unsupported combinations reject consistently without
  selecting a wrong-family relay.
- Native silence, relay no-answer, relay no-data, authenticated path switching, and cleanup are
  observable only through the defined browser diagnostics and close semantics.

## Resource and privacy behavior

- Missing, zero, stale, conflicting, or unsigned `maxBitrate` rejects admission. A valid ceiling is
  not reported as an observed receive rate.
- `ecn` and `receiveTime` use the specified values and timing coarsening. Diagnostics may expose
  path details to developer tools, while page script cannot select a relay or read its address.
- Active-membership indicators are browser-owned, accessible, revocable, and remain present while
  a membership is active in the background.

The platform matrix in [implementation-status.md](implementation-status.md) records which user
agents have run this plan. A source-only or unit-only result is not an end-to-end pass.
