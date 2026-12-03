# Standards review and interoperability plan

This review compares the proposal with WebTransport, WebCodecs, WebUSB, File System Access, and
Local Network Access review practice. It is informative. It records questions that a WICG
incubation and a later TAG review will expect the proposal to answer.

## What the successful proposals had in place

The WebTransport review request included an explainer, a draft specification, a security
questionnaire, WPT coverage, implementation status, and an intended standards venue. The review
also narrowed the design before requesting closure. WebCodecs added a real specification, WPT
tests, worker and memory semantics, and a migration plan to the Media Working Group. File System
Access documented staged rollout and the exact difference between the draft and the implementation.
WebUSB tracked its Permissions API integration as a specification issue instead of leaving the
permission relationship implicit.

Multicast Receive should follow the same pattern. The API contract is now separated from transport
implementation history. The next review packet should include a WPT plan, an implementation matrix,
an explicit venue proposal, and a changelog for unresolved behavior.

## Concerns that apply directly here

### User intent and trusted UI

The TAG review of Local Network Access concluded that a permission prompt is necessary as a short-
term speed bump but difficult to make freely given, specific, and informed. This proposal therefore
needs to minimize the capability granted by each decision, name the origin and sender, explain the
shared-stream exposure in plain language, and provide persistent revocation. A page must not be able
to imitate the browser indicator.

The permission should be requested only for the first grant. Later opens covered by a persisted
origin grant should proceed automatically until revocation or profile expiry. HTTPS's ordinary
security indicator is insufficient because it identifies the secure origin but does not describe a
shared `(S,G)` membership, its visibility to the access network or relay, or its bandwidth cost.
The active-membership indicator is therefore an additional browser-owned surface, not a replacement
for the HTTPS indicator.

A multicast grant MUST NOT suppress, repurpose, or be presented as the ordinary HTTPS secure-context
indicator. The lock or other secure-transport treatment continues to describe the authenticated
HTTPS connection, while the multicast permission and active-membership state use separate
browser-owned UI. A site that needs the root-level domain's secure-context treatment to retain an
unambiguous meaning should place multicast-authorized content on a dedicated origin or subdomain,
and keep surfaces that rely on that meaning on an origin that does not request multicast.

### Capability scope

The TAG review of Direct Sockets asked for higher-level APIs that express real user needs instead of
raw sockets. The proposal's receive-only, source-specific, authenticated shape is the right scope,
but the normative text must keep page-selected destinations, relays, arbitrary UDP, and sending out
of the API. Native SSM and AMT are implementation choices, not web-visible capabilities.

### Workers, persistence, and lifecycle

WebCodecs review discussion and WebUSB permission work show that worker exposure, permission storage,
revocation, and object lifetime must be specified together. This draft now states that workers reuse
an existing origin grant, cannot create a persistent grant, and close memberships when their global
object is discarded. WPT coverage must exercise navigation, worker termination, private browsing,
embedded frames, revocation, and site-data clearing.

### Protocol boundary and venue

The Local Peer-to-Peer review was held while protocol ownership was still moving between the web
proposal and the IETF. Multicast Receive should keep the web-facing API and observable security
properties here, while the IETF documents own wire formats and relay protocols. The proposal must
pin the required manifest profile and version for each release. A future revision can replace an
individual Internet-Draft reference without changing the API contract.

### Interoperability and platform parity

The API has one contract across user agents. Native SSM may use IGMPv3 or MLDv2, and fallback may use
AMT with any supported inner/outer address-family combination. A platform without a viable path has
the same defined failure behavior. It is not conforming to expose a Chrome-only permission name,
flag, process model, or DevTools surface as part of the web API.

## Required review packet

Before requesting TAG review, publish the following alongside the draft:

1. A WPT plan covering constructor validation, Permissions Policy, origin persistence, worker reuse,
   private browsing, revocation, consent failures, authentication failures, replay, IPv4/IPv6,
   native-to-tunnel fallback, and no-path errors.
2. An implementation matrix for Chromium, Gecko, WebKit, and embedders on Linux, Windows, macOS,
   Android, and iOS. Each cell must distinguish source support, build support, prompt behavior,
   native SSM, AMT, diagnostics, and verified end-to-end playback.
3. A security and privacy self-review covering join visibility, relay visibility, timing, ECN,
   receive timestamps, bitrate ceilings, shared payload confidentiality, and authenticated
   manifest rollover.
4. A migration and ownership plan identifying the eventual W3C Working Group or WHATWG home and the
   IETF documents that remain normative for the wire protocol.
5. A changelog that labels each feature as specified, implemented, experimentally shipped, or
   unverified.

## References

- WebTransport TAG review #669 — https://github.com/w3ctag/design-reviews/issues/669
- WebTransport security questionnaire — https://github.com/w3c/webtransport/issues/352
- WebCodecs TAG reviews #433 and #612 — https://github.com/w3ctag/design-reviews/issues/433 and https://github.com/w3ctag/design-reviews/issues/612
- File System Access TAG review #390 and staged rollout — https://github.com/w3ctag/design-reviews/issues/390 and https://github.com/WICG/file-system-access/issues/75
- WebUSB Permissions API integration — https://github.com/whatwg/usb/issues/84
- Local Network Access TAG review #1116 — https://github.com/w3ctag/design-reviews/issues/1116
- Direct Sockets TAG review #548 — https://github.com/w3ctag/design-reviews/issues/548
- Local Peer-to-Peer TAG review #932 — https://github.com/w3ctag/design-reviews/issues/932
- WebKit Local Network Access position request — https://github.com/WebKit/standards-positions/issues/520
- TAG Web API design principles — https://w3ctag.github.io/design-principles/
- W3C Security and Privacy Self-Review Questionnaire — https://www.w3.org/TR/security-privacy-questionnaire/
