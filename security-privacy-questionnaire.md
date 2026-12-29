# Security and Privacy Self-Review: Multicast Receive for the Open Web

Draft derived from the design record, design-notes.md (formerly explainer.md); not yet reviewed by
the editor. It is informative; the mechanisms it mentions are defined in the IETF drafts that
design-notes.md cites.

The questions are those of the W3C TAG
[Self-Review Questionnaire: Security and Privacy](https://www.w3.org/TR/security-privacy-questionnaire/)
(W3C Group Note, 18 April 2025). Each answer comes from [design-notes.md](design-notes.md) and cites
the section it comes from. The short reader-facing summary is [explainer.md](explainer.md).

## 2.1. What information does this feature expose, and for what purposes?

The page that opens a `MulticastReceiver` receives the UDP payloads of one channel `(S, G, port)`
that the sender lists for the page's origin in its consent document, and only datagrams that
verified under the sender's key. Each datagram carries `sequence`, `epoch`, `receiveTime` (the
arrival time, coarsened as `performance.now()` is) and `ecn` (the ECN field as received). `opened`
also gives the channel's `maxBitrate` and `integrityScheme` from the consent document, and `closed`
gives a close reason ([Proposed API], [Errors and timing]).

Purposes: one-to-many live delivery to a web page that a user navigates to
([Motivating use cases], [The Isolated Contexts questions] Q1). `receiveTime` lets a page run
packet-dispersion rate estimation across the authentication hold. `ecn` gives a page a
congestion signal: it treats a CE-marked datagram as a lost one when it picks a rendition, and can
summarise marks to its own server. On a QUIC multicast channel the user agent's QUIC stack, never
the page, reports cumulative ECN counts in `MC_ACK`/`MC_ACK_ECN` frames on the authenticated
unicast control connection ([Proposed API]). This is QUIC profile traffic, not a page callback or
a generic report for raw multicast.

- New to the page, all behind the permission ([Privacy considerations]):
  - whether the network has inter-domain multicast reach and, with the AMT gateway on, whether it
    delivers native multicast, from the time to the first datagram;
  - on a network without native multicast, for a page whose own sender publishes AMTRELAY records,
    whether the AMT switch is on, whether an anycast relay answers on the network, whether the
    user agent can validate the sender's DNSSEC chain, and whether a proxy applies to the relay or
    the WebRTC IP-handling policy rules out non-proxied UDP;
  - from a `"network"` close of a membership on the AMT path, a hint of when a change to the proxy
    settings or to the WebRTC IP-handling preference or policy ruled out its relay;
  - whether the operating system reports the link as metered and, from an `"oversubscribed"` close
    when the link turns metered, a hint of when it did;
  - where a broadcast receiver delivers a channel, the device's location to within that
    broadcast's coverage, from whether and when the channel arrives
    ([Broadcast receivers: the same channel over the air]);
  - near the shared budgets, whether other sites or grants are receiving;
  - from `ecn`, whether a queue on the path was congested; from `receiveTime`, for a page whose own
    sender emits back-to-back trains, the capacity of the narrowest link between S and the user;
  - a local "UDP port in use" oracle at the join budget, for a page that runs its own sender
    ([Security considerations], "Port scanning" row);
  - with the AMT switch on, for a page whose own sender holds and signs S's reverse zone, whether
    a relay answered at port 2268 of a global unicast address that the sender pointed Relay
    Discovery at, where no anycast relay answers,
    within the join budget, from delivery or a `"network"` close ([Security considerations],
    "Port scanning" row).
- New to other parties ([Privacy considerations]):
  - the sender, from the consent fetches: when a subscriber joined, its presence at cache-lifetime
    granularity and, within one lifetime, when it left; it does not learn what a subscriber
    decoded;
  - the AMT relay, which is whichever one answers anycast discovery and otherwise the one the
    sender's signed record names: each viewer's tunnel refreshes, at most 25 s apart, and
    its leave at close, so presence and departure at that granularity, behind the permission and
    the AMT switch;
  - the servers authoritative for S's reverse zone: the user's resolver and the time of the
    AMTRELAY query; for a type 3 AMTRELAY record, the server authoritative for the relay name: the
    user's resolver (or its EDNS Client Subnet) and when the user fell back to AMT;
  - under the optional DNSSEC locator consent profile (whose record type remains IETF-pending): the user's resolver, on-path observers where DNS
    is unencrypted, and the servers authoritative for S's reverse zone learn S and the time of every
    open and locator revalidation, independent of the AMT switch; the operator of the named consent
    host learns the subscriber's IP address, Origin and S;
  - a tracker embedded under two granted top-level origins: from whether an open is declined
    against the shared per-network-context memory budget, whether other sites hold streams above a
    threshold; one embedded under at least three can signal between its own embeddings.
- Already available to the page: `ecn` is a finer signal of the kind a page already approximates
  from loss and throughput, and `receiveTime` gives a steadier fingerprint than the throughput a
  page can already time ([Privacy considerations]).
- Already available to other parties: the consent fetches give the sender each subscriber's IP
  address and Origin, "as any CORS fetch reveals them", separately under each top-level site
  ([Privacy considerations]).

The network also sees the subscription: on-path observers see `(S, G)` joins on the local link and,
through the home router, at the ISP's access router. On the AMT path the relay and observers of the
relay leg see the receiver's IP address and `(S, G)`. Anycast relay discovery sends no DNS
query, but its Relay Discovery is a cleartext datagram to a well-known address: on-path observers,
and whichever network originates the anycast prefix, learn the receiver's address and the time of
the attempt, though not `(S, G)`. Where no anycast relay is found, the AMTRELAY query shows S and its
timing to the resolver and authoritative servers; DNSSEC authenticates the answer but does not hide
the query. The query runs after the IP-handling check and before the proxy check of the relay it
returns, and never through the proxy, so a user whose proxy keeps the membership native still
shows S to the resolver ([Privacy considerations]). An insecure, bogus or indeterminate answer
selects no relay. The design record gates all of these behind the user permission ([What TLS provides
and what this profile provides], [Consent model] step 1), and the AMT fallback, the DNS queries
included, also behind the AMT switch ([AMT gateway: networks without native SSM]).

## 2.2. Do features in your specification expose the minimum amount of information necessary to implement the intended functionality?

The design record makes these choices to limit what a page learns:

- A datagram carries no remote address or port: the remote address is always `sourceAddress`
  ([Proposed API]).
- `receiveTime` is coarsened by the realm's cross-origin isolated capability (100 us, or 5 us when
  cross-origin isolated), so it is never a finer clock than `performance.now()` ([Proposed API]).
- A page cannot choose the native or AMT path or read it from the API, though the AMT path's extra
  startup delay can reveal it by timing ([AMT gateway: networks without native SSM]).
- `NotAllowedError` keeps only causes that the page reaches from its own or the browser's state, or
  after the sender has named its origin. Every consent-fetch failure is a `NetworkError` returned no
  earlier than 2 s after the consent fetch starts, so a page cannot tell a fetch failure from a
  bind failure by timing. DevTools shows the cause, which the page cannot read
  ([Errors and timing]).
- A lowered bitrate ceiling or a tightened loss-breaker value ships as one value to every client,
  so neither tells a page about its device or its field-trial group ([Security considerations],
  "Amplification and resource abuse" row).

Beyond the payload, `ecn` and `receiveTime` expose path signals. The design record gives their uses
under [Proposed API] and their privacy cost under [Privacy considerations].

## 2.3. Do the features in your specification expose personal information, personally-identifiable information (PII), or information derived from either?

The design record names the exposure as the fact that a user receives a channel. It frames the privacy
question as "can others learn that this user is receiving it"
([What TLS provides and what this profile provides]). The sender learns each subscriber's IP
address and Origin from the consent fetches. On-path observers see `(S, G)` joins, and the ISP's
access router learns each household's subscriptions. On the AMT path the relay learns the
receiver's IP address and `(S, G)` ([Privacy considerations]). All of these are gated behind the
user permission ([What TLS provides and what this profile provides]).

Where a broadcast receiver delivers a channel, whether and when it arrives also shows the page
the device's location to within that broadcast's coverage, behind the same permission
([Broadcast receivers: the same channel over the air]).

## 2.4. How do the features in your specification deal with sensitive information?

Not addressed in the design record yet.

Related: confidentiality of multicast payloads is a non-goal, and applications that need it
encrypt at the application layer with keys fetched over HTTPS ([Non-goals],
[What TLS provides and what this profile provides]). An `(S, G)` join names a channel rather than a
host, and has no encrypted form in v1 ([Privacy considerations]).

## 2.5. Does data exposed by your specification carry related but distinct information that may not be obvious to users?

`ecn` is written by routers on the path, not by the sender or the page. It reveals whether a queue
between S and the user, the user's own access link included, was congested at that instant.
`receiveTime` lets a page whose own sender emits back-to-back trains read their dispersion, and from
it the capacity of the narrowest link between S and the user, usually the user's access link or, on
Wi-Fi, the access point's multicast rate. Both are available only inside a granted membership
([Privacy considerations]).

The permission also covers more than multicast receive: its `local-network` half gives the origin
Local Network Access for fetch and subresources, and the prompt copy names that scope
([Consent model] step 1).

## 2.6. Do the features in your specification introduce state that persists across browsing sessions?

Yes:

- The permission decision is remembered and revocable in site settings and page info
  ([Consent model] step 1). A grant persists until the user revokes it or clears site data
  ([Privacy considerations]).
- Daily counts of distinct sources and loss-breaker hold-offs, kept per (top-level site, origin).
  They are cleared when the user clears the data of the top-level site or of the origin. A site's
  own `Clear-Site-Data` header clears neither, so a site cannot lift its own caps
  ([Privacy considerations]).
- Consent documents, only in the HTTP cache, which is partitioned by top-level site. The user agent
  keeps no consent cache of its own ([Consent model] step 2). For a direct source URL, the cache
  lifetime comes from the response's `Cache-Control`, clamped to 60 s minimum and 24 h maximum.
  The optional DNSSEC locator profile is specified in this revision, but its locator record type remains
  pending IETF standardization. Its effective lifetime is the earlier
  of that HTTP deadline and the validated locator's TTL deadline, never past the earliest RRSIG
  expiration. The user agent revalidates the locator before the DNS deadline and does not continue
  relying on the resource after a locator change, withdrawal or failed DNSSEC validation
  ([Sender consent document]). A single-channel delegated response is bounded to 16 KiB and a multi-channel response to 64 KiB; both remain subject to exact
  origin and `(source, group, port)` checks.

Off the record (Incognito and Guest) no grant or consent state is stored ([Consent model] step 1).

## 2.7. Do the features in your specification expose information about the underlying platform to origins?

Yes, all behind the permission ([Privacy considerations]):

- Whether the network has inter-domain multicast reach ("a few bits of network fingerprint") and,
  with the AMT gateway on, whether it delivers native multicast.
- On a network without native multicast, for a page whose own sender publishes AMTRELAY records:
  whether the AMT switch is on, whether an anycast relay answers on the network, whether the user
  agent can validate the sender's DNSSEC chain, and whether a proxy applies to the relay or the
  WebRTC IP-handling policy rules out non-proxied UDP.
- Whether the operating system reports the link as metered.
- Where a broadcast receiver delivers a channel, the device's location: that it is in the coverage
  of a broadcast that carries the channel
  ([Broadcast receivers: the same channel over the air]).
- Whether other sites in the profile, or other grants on the device, are receiving: through the
  shared per-network-context memory budget, the service-wide CPU budgets and the single receive
  thread.
- Path congestion, from `ecn`, and, for a page whose own sender emits back-to-back trains, the
  capacity of the narrowest link, from `receiveTime`.

Locally, a page that runs its own sender can test whether a UDP port is in use, at the join budget
of 1 per second ([Security considerations], "Port scanning" row). A lowered bitrate ceiling or a
tightened loss-breaker value ships as one value to every client, so neither reveals the device or
its field-trial group ([Security considerations], "Amplification and resource abuse" row).

## 2.8. Does this specification allow an origin to send data to the underlying platform?

The page sends no application bytes. "Add no way to send application bytes to any host" is a goal,
and the network-service interface behind a membership has no send method ([Goals],
[Security considerations]).

The page gives the user agent two IP literals and a port. The constructor throws `TypeError` for
an unparsable literal, a group outside the global SSM ranges, a loopback, link-local or other
excluded source, a source and group of different address families, or a port below 1024, before
any permission, fetch or socket step ([Errors and timing]). From these values the user agent:

- discovers the consent resource required by an authenticated transport profile; page script cannot
  choose the endpoint. For the source-IP profile, the current profile, it fetches
  `https://<S>/.well-known/multicast-receive` at open with the document as client, mode `cors`, credentials
  omitted, cache mode `reload` and redirect `error`, so CSP `connect-src`, referrer policy, mixed-content rules, Local
  Network Access and CORS apply as they do to that fetch, and bounds response size, duration and
  freshness. The re-fetch when that freshness ends, also with cache mode `reload`, applies no `connect-src`
  and replaces the CORS check with an exact comparison of `Access-Control-Allow-Origin` with the page's origin. Any other profile defines its own authentication, freshness, error mapping and CSP
  treatment, and meets the same exact origin and `(S, G, port)` rules; the DNSSEC locator profile is optional until its IETF locator record is standardized ([Consent model] step 2);
- joins `(S, G)`, so IGMP reports put a page-chosen `(S, G)` on the LAN, which the design record
  documents as a covert channel bounded by the join budget and source caps
  ([Security considerations], "Covert channel" row);
- on the AMT path, sends RFC 7450 messages only to the anycast relay discovery addresses
  (RFC 7450 section 7), to global-unicast relays on port 2268 that a DNSSEC-validated AMTRELAY
  record in S's reverse DNS zone names, and to the global-unicast address in the Relay
  Advertisement that echoes the discovery nonce ([AMT gateway: networks without native SSM]).

## 2.9. Do features in this specification enable access to device sensors?

No. The API takes two IP literals and a port. It returns authenticated datagrams, the channel's
`maxBitrate` and `integrityScheme`, and a close reason ([Proposed API]). It reads no device sensor.

## 2.10. Do features in this specification enable new script execution/loading mechanisms?

No. Received bytes reach script as `Uint8Array` data. "Bytes never reach a document, media
element, fetch or UA parser" ([Security considerations], "Injection and spoofing" row), and the
payload is handed to the renderer "as a buffer the page parses in its own sandbox"
([Untrusted input and the Rule of 2]).

## 2.11. Do features in this specification allow an origin to access other devices?

- Local devices: on a managed device whose trust store holds a local or enterprise root, a page
  could receive the SSM stream of a camera, media server or set-top box on the local network. A
  source with a private address needs a certificate from such a root ([Motivating use cases],
  "Local devices"). Private sources are allowed; loopback and link-local sources are rejected
  ([Non-goals], [Errors and timing]).
- The user agent requires the `local-network` capability where the selected path needs it. The
  Chromium prototype requires the `local-network` permission policy and permission for every open,
  whatever the source address ([Local Network Access]). The grant also gives the origin Local Network Access for fetch
  and subresources, which the prompt copy states ([Consent model] step 1).
- The page chooses no unicast destination. The user agent performs only the bounded consent
  discovery required by an authenticated profile; for the current source-IP profile, the risk delta
  against `fetch('https://<S>/...')` is nil ([Consent model] step 2).
- Other applications on the user's device: a native join makes the host accept every datagram S
  sends to G, on every UDP port. On Linux, ChromeOS and Android these reach any other local socket
  of that address family bound to the unspecified address on the destination port. macOS hands
  IPv6 group datagrams to any IPv6 socket on that port that has set no multicast option, and its
  IPv4 group datagrams reach only sockets that joined the group. Windows is to be confirmed, and a
  host firewall can drop these datagrams. Once the user grants, S's operator or anyone who can
  spoof S on path can send unauthenticated UDP to those applications while the membership lives
  ([Security considerations], "Other applications on the host" row).
- Other devices on the user's network: on Wi-Fi a membership takes airtime that every station on
  the access point shares, and a switch that does not snoop IGMP or MLD floods the stream to every
  port ([Consent model] step 1; [Security considerations], "Amplification and resource abuse" row).
- A gateway on the home network that turns a broadcast back into the sender's IP multicast: the
  user agent receives from it by the native join of `(S, G)` that it makes on any network. The
  page names no broadcast or frequency and reads only what the sender has signed and published for
  its origin ([Non-goals], [Broadcast receivers: the same channel over the air]).
- AMT relays must be global unicast on port 2268 and come from anycast discovery, from a
  DNSSEC-validated record, or from the Relay Advertisement that answers either. A signed but
  malicious or misconfigured reverse zone, a network that answers the anycast address, or an
  on-path forger of a Relay Advertisement can still name a home device with a global IPv6
  address, which then receives small AMT messages on port 2268 ([Security considerations], "DNS
  rebinding" row); an unvalidated DNS answer is never used.
- With the AMT switch on, a sender that holds and signs S's reverse zone can, where no anycast relay answers, point Relay Discovery at port
  2268 of any global unicast address, within the join budget (1/s, burst 32), and its page learns
  from delivery or a `"network"` close whether a relay answered there ([Security considerations],
  "Port scanning" and "Reflection through Relay Discovery" rows).

## 2.12. Do features in this specification allow an origin some measure of control over a user agent’s native UI?

The first open shows a permission prompt, and a user agent may require transient activation for it
(the Chromium prototype does, and its browser process checks it). The design record proposes one grouped prompt for `multicast-receive` and `local-network`; the
exact strings belong to Chrome's UX writers ([Consent model] step 1). The browser also shows a persistent, browser-owned in-use indicator on desktop and mobile while a membership is active. It names the origin, channel state, and native/AMT path and provides revocation. Page content cannot control or imitate it.

## 2.13. What temporary identifiers do the features in this specification create or expose to the web?

The design record treats these identifier risks:

- Cross-site identifier via subscription timing: for every new membership the user agent holds
  first delivery for a delay drawn from 1 to 3 s, so where cold joins complete within 1 s, two
  sites read no warm-versus-cold difference. Where a cold join takes longer, a warm join can still
  show itself ([Security considerations], "Cross-site identifier via subscription timing" row).
- Per-user source minting: a cap on distinct sources per (top-level site, origin) per day
  (default 32, tunable by enterprise policy) limits it. The cap does not limit channel minting;
  channels under one source are bounded by the join budget and the membership caps
  ([Privacy considerations]).
- Read-back after clearing: the daily source counts and loss-breaker hold-offs are cleared with
  site data, so after a clear a site cannot read back a count or hold-off it set before
  ([Privacy considerations]).
- On the AMT path the IGMPv3 or MLDv2 report in the Membership Update has the unspecified address
  as its IP source, so no private or MAC-derived address crosses the AMT leg
  ([AMT gateway: networks without native SSM]). The relay still learns the receiver's IP address
  ([Privacy considerations]).

## 2.14. How does this specification distinguish between behavior in first-party and third-party contexts?

- Permissions Policy feature `multicast-receive`, default allowlist `self`. Third-party iframes
  need `allow="multicast-receive; local-network"` ([Consent model] step 3).
- A cross-origin frame's open uses Chrome's permission delegation: the prompt names the top-level
  origin and the grant is stored for it, while the consent fetch carries the frame's origin, so the
  sender's document must name the frame's origin ([Consent model] step 3).
- The consent fetch goes through the HTTP cache, partitioned by top-level site ([Consent model]
  step 2). Per-origin limits are keyed per (top-level site, origin): the cap of 64 memberships, the
  join budget, the CPU budgets, the daily source cap and the loss-breaker hold-off
  ([Security considerations], "Amplification and resource abuse" row; [Privacy considerations]).
- The per-grant rate ceiling covers every document and frame of the top-level origin whose
  permission covers the open ([Security considerations], "Amplification and resource abuse" row).
- The per-network-context memory budget is shared by every site in the profile; the residual
  cross-site signal is under 2.1 ([Privacy considerations]).

## 2.15. How do the features in this specification work in the context of a browser’s Private Browsing or Incognito mode?

Off the record (Incognito and Guest), `permissions.query` returns "prompt", as in a profile with no
grant. An open that would prompt shows no prompt and stays pending, as if the prompt were never
answered, with that prompt's other effects on the page, such as leaving fullscreen; the page can
still end it with `close()`. An open from a frame without
transient activation, where the user agent requires it, is denied at once, as in a profile with no grant. In a profile that keeps
permissions, a dismissed prompt leaves the open pending in the same way, so a dismissal and an
off-the-record profile look the same to the page; only Allow or Block shows that a profile keeps
permissions. No grant or consent state is stored. Neither the permission state nor whether or when an open settles reveals private
browsing ([Consent model] step 1, [Privacy considerations]).

## 2.16. Does this specification have both "Security Considerations" and "Privacy Considerations" sections?

Yes. The design record has [Security considerations], with a threat table of mitigations and residual
risks and the subsections [Bind semantics], [Untrusted input and the Rule of 2] and
[What TLS provides and what this profile provides], and [Privacy considerations].

## 2.17. Do features in your specification enable origins to downgrade default security protections?

The design record does not describe a way for an origin to opt out of a security setting. With the
user's permission, a membership changes these defaults:

- The `local-network` grant gives the origin Local Network Access for fetch and subresources
  ([Consent model] step 1).
- A native join opens an inbound path past the user's NAT or firewall, and S's datagrams to G can
  reach other applications on the device ([Security considerations], "SSRF, cross-protocol, NAT
  slipstream" and "Other applications on the host" rows).
- Delivered bytes are authenticated but not confidential, and the AMT leg is unencrypted in v1.
  The design record states that the profile meets two of the three properties of TLS, argues that
  confidentiality is inapplicable to multicast delivery, and answers the mixed-content objection
  ([What TLS provides and what this profile provides]).

The `direct-sockets` and `direct-sockets-multicast` permissions policies keep their
isolated-context visibility ([Permissions and gating]).

## 2.18. What happens when a document that uses your feature is kept alive in BFCache (instead of getting destroyed) after navigation, and potentially gets reused on future navigations back to the document?

A document is not kept in the back/forward cache with a live membership: either it is not eligible
for that cache, or its memberships close with `"network"` when it is frozen, and a restored page may
reopen; which one is left to the implementation. A `MulticastReceiver` constructed in a prerendered
page does not prompt, fetch or join before activation ([Errors and timing], "Lifecycle").

## 2.19. What happens when a document that uses your feature gets disconnected?

Destroying the document closes its receivers, which leave their
groups ([Errors and timing], "Lifecycle").

Not addressed in the design record yet: a document that is disconnected but not yet destroyed.

## 2.20. Does your spec define when and how new kinds of errors should be raised?

Yes ([Errors and timing]):

- The constructor throws `TypeError` for invalid arguments before any permission, fetch or socket
  step, so that error depends only on the arguments.
- `opened` rejects with `NotAllowedError` (permission, permissions policy, no matching channel, a
  limit exceeded, or the feature switched off), `NetworkError` (consent-fetch failure, CORS refusal
  or CSP block included; an unusable consent document; TLS or SAN failure; OS bind or join
  failure) or `AbortError` (the page called `close()` first).
- `NetworkError` is never returned earlier than 2 s from the start of the consent fetch. The floor
  hides only failures faster than 2 s; a slower one arrives at its own time.
- `NotAllowedError` keeps only causes that the page reaches from its own or the browser's state, or
  after the sender has named its origin, so it reveals nothing about a responder that did not
  consent.
- `closed` resolves with `"closed"`, `"oversubscribed"`, `"consent-withdrawn"` or `"network"`. These
  arrive after a successful open, except `"closed"` when the page's `close()` stopped a pending
  open, so the design record counts none as a timing oracle. After authenticated native data has
  arrived, inactivity alone never moves a membership to AMT. Only sustained loss against the
  sender's signed manifests starts an AMT attempt (proposed; the prototype does not make this
  move yet), and a CE mark never does
  ([AMT gateway: networks without native SSM], "Path").
- DevTools Issues, NetLog and UMA record the causes; the page cannot read the DevTools Issues.

The remaining distinguishability is in the "Port scanning" row of [Security considerations].

## 2.21. Does your feature allow sites to learn about the user’s use of assistive technology?

No. Nothing in the API's inputs or outputs depends on assistive technology ([Proposed API]).

## 2.22. What should this questionnaire have asked?

Not addressed in the design record yet.

[AMT gateway: networks without native SSM]: design-notes.md#amt-gateway-networks-without-native-ssm
[Bind semantics]: design-notes.md#bind-semantics
[Broadcast receivers: the same channel over the air]: design-notes.md#broadcast-receivers-the-same-channel-over-the-air
[Consent UX and adaptive path selection]: design-notes.md#consent-ux-and-adaptive-path-selection
[Consent model]: design-notes.md#consent-model
[Errors and timing]: design-notes.md#errors-and-timing
[Goals]: design-notes.md#goals
[Local Network Access]: design-notes.md#local-network-access
[Motivating use cases]: design-notes.md#motivating-use-cases
[Non-goals]: design-notes.md#non-goals
[Permissions and gating]: design-notes.md#permissions-and-gating
[Privacy considerations]: design-notes.md#privacy-considerations
[Proposed API]: design-notes.md#proposed-api
[Security considerations]: design-notes.md#security-considerations
[Sender consent document]: design-notes.md#sender-consent-document
[The Isolated Contexts questions]: design-notes.md#the-isolated-contexts-questions
[Untrusted input and the Rule of 2]: design-notes.md#untrusted-input-and-the-rule-of-2
[What TLS provides and what this profile provides]: design-notes.md#what-tls-provides-and-what-this-profile-provides
