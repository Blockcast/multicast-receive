# Multicast Receive for the Open Web

A native, receive-only, source-specific multicast API for ordinary HTTPS pages.

## Author:

- Omar Ramadan (Blockcast)

## Participate

- Issue tracker: https://github.com/Blockcast/multicast-receive/issues
- Discussion forum: none yet. The proposal is for WICG incubation, and a WICG/proposals issue is not yet filed.

The specification draft is [index.bs](index.bs). [design-notes.md](design-notes.md) is the longer design record this explainer was cut from.

> **About this document.** This explainer is informative. The wire formats, the sender consent document and its well-known URI, manifest verification, AMT, ECN handling, forward error correction and QUIC multicast are defined in the IETF documents it cites, and those documents govern. This explainer names them and does not restate them. design-notes.md is informative too, and where it restates an IETF mechanism, the cited document governs.

## Table of Contents

- [Introduction](#introduction)
- [User-Facing Problem](#user-facing-problem)
- [Proposed Approach](#proposed-approach)
- [Key scenarios](#key-scenarios)
- [Alternatives considered](#alternatives-considered)
- [Accessibility, Internationalization, Privacy, and Security Considerations](#accessibility-internationalization-privacy-and-security-considerations)
- [Hard open problems](#hard-open-problems)
- [Stakeholder Feedback / Opposition](#stakeholder-feedback--opposition)
- [References & acknowledgements](#references--acknowledgements)
- [Appendix: WebIDL](#appendix-webidl)

## Introduction

`MulticastReceiver` lets an ordinary HTTPS page receive a source-specific multicast (SSM) stream: the datagrams that one source address S sends to one group address G (RFC 4607). The browser does the work: it asks the user, checks that the sender published the channel for this origin, joins the group (through its own AMT tunnel where the network has no multicast), authenticates every datagram against the sender's key, and hands the page a `ReadableStream` of authenticated payloads.

It is not a socket, and it is not an Isolated Web App feature. A page cannot send a byte through it, cannot choose a destination, relay, or consent endpoint, cannot receive on a port the sender did not publish for its origin, and never sees a datagram the named sender did not sign. The user agent performs only the bounded consent discovery required by an authenticated transport profile. It needs no install, no Direct Sockets and no isolated context: it is exposed to secure contexts as W3C Secure Contexts defines them, which means any page served over HTTPS.

### Implementation status

No browser implements the complete proposal. The proposal does not require Direct Sockets,
Chromium networking, a particular browser process model, or a particular operating-system socket
API. Implementations may use native SSM, AMT, another authenticated tunnel, or reject an open when
no viable path exists. Implementation status and platform test evidence belong in the project
tracker, not in the API contract.

## User-Facing Problem

Live sport, news and software updates reach many people at once, but on today's web every viewer gets a unicast copy. Where a network delivers multicast, a broadcaster sends one stream and the network copies it. A web page has no way to receive it.

The workarounds show the gap. Blockcast runs a multicast CDN and reaches browsers today through an extension, an Isolated Web App and a local WebTransport server that hands multicast bytes to the page. That needs a developer-mode flag and a broker window and has no mobile version, so most visitors fall back to unicast. Akamai's Multicast Receive API (2019 to 2021) proposed an API of the same shape, and Chromium declined it; [Relationship to earlier work](#relationship-to-earlier-work) says what this proposal changes.

The end-user need: receive a live one-to-many stream in a page the user simply navigates to, with the efficiency of multicast where the network offers it, and without installing anything.

### Goals

- Let an HTTPS page receive an SSM stream that the sender has published for that page's origin.
- Reach networks without native SSM through an AMT gateway in the user agent (RFC 7450), without letting the page choose a relay or a path.
- Authenticate every datagram in the user agent, so a page only ever sees bytes the named sender signed.
- Bound what a page can cost the user and the network: memberships, join rate, bitrate, packet rate and sources.
- Add no way to send application bytes to any host.

### Non-goals

- Sending to a group, any-source multicast, TCP and unicast UDP. This proposal neither changes nor extends Direct Sockets.
- Payload confidentiality. A stream delivered identically to every receiver has no per-receiver secret; an application that needs confidentiality encrypts at the application layer with keys fetched over HTTPS.
- Loopback and link-local groups and sources.
- Shared and service workers, and dedicated workers: v1 exposes `MulticastReceiver` to Window only, and dedicated workers are future work.
- A tuner API. A page cannot scan, tune, list services or name a frequency, and a broadcast whose sender has published no consent for the page's origin stays unreadable.
- A general "sockets for the web" argument.

## User research

None formal. The evidence is operational: Blockcast's extension and Isolated Web App path asks too much of visitors, and most end up on unicast.

## Proposed Approach

A page constructs a `MulticastReceiver` with three values: the group G, the source S and the destination port. The WebIDL is in the [appendix](#appendix-webidl); [index.bs](index.bs) carries the same text.

### Consent caching examples

An unauthenticated DNS answer is never consent, and any DNS data that a consent profile relies on
must be DNSSEC-validated. Whatever the profile, the user agent requires the exact page origin and the
exact `(S, G, port)` tuple. The proposed DNSSEC locator profile uses the earlier of its HTTP
freshness deadline and the validated locator's remaining TTL, including aliases, and never past the
earliest RRSIG expiration. A revalidated locator that names the same resource sets a new deadline
without a new fetch. A positive response may be reused while both deadlines remain valid, but origin
and tuple checks still run for every open.

- **Direct source profile.** For `S = 198.51.100.7`, `G = 232.10.20.30`, and port `5004`, the
  user agent can fetch `https://198.51.100.7/.well-known/multicast-receive` when the certificate
  has an `iPAddress` SAN for `198.51.100.7`. A response with `Cache-Control: max-age=60` may be
  cached for that bounded interval. A document that lists only port `5050` for that group does not
  authorize an open for port `5004`.
- **DNSSEC locator profile (optional profile specified in this revision; locator record type pending
  IETF standardization).** A DNSSEC-validated locator in S's reverse zone could name
  `https://consent.example.net/mcast.json`. The locator and every alias are validated before use, and
  the certificate authenticates the delegated host. With a locator TTL of 300 seconds and
  `Cache-Control: max-age=60`, the consent is usable for at most 60 seconds. A user agent SHOULD ask
  for one channel at a time. A delegated response is bounded to 16 KiB, still names the requesting
  origin, and authorizes the exact `(S, G, port)` tuple. The source may be implicit in the locator, but
  the user agent restores S from that authenticated binding and never infers the port from G.
- **Rejected shortcuts.** An unsigned CNAME or A/AAAA answer, a page-provided consent URL, or a
  cached document whose locator TTL has expired is not sufficient, even if the resulting HTTPS
  request succeeds. A changed locator causes a fetch of the newly named document. A validated answer
  that removes the locator closes an active membership with `consent-withdrawn`, and a locator that
  cannot be revalidated (expired, insecure, bogus, indeterminate, or a resolver failure) closes it
  with `network`.

An open runs in this order:

1. **Arguments.** The constructor throws `TypeError` for a group outside the global SSM ranges (RFC 4607), a loopback or link-local source, a source and group of different address families, or a port below 1024. This happens before any permission or network step.
2. **Policy and permission.** The user agent checks the API's multicast capability and any
local-network capability required by the selected path. A user agent may combine these checks in
one prompt or present separate prompts, but the result is origin-scoped, profile-scoped, revocable,
accessible browser UI. v1 exposes `MulticastReceiver` to Window only; dedicated workers are future work.
3. **Sender consent.** The user agent discovers a consent resource through an authenticated
transport profile; page script cannot choose the endpoint. Whatever the profile, the response must
name the page's origin, and a wildcard or `null` authorization is not consent. The resource must
authorize the exact `(source, group, port)` tuple and list the channel's declared bitrate and signing
keys. The source-IP profile, the one current profile, uses `https://<S>/.well-known/multicast-receive`
and fetches it at open as a CORS request with the page as client, so CSP, mixed-content rules and Local
Network Access apply as they do to that fetch. The re-fetch that a live membership makes when the
document's lifetime ends applies no CSP `connect-src` and replaces the CORS check with an exact
comparison of `Access-Control-Allow-Origin` with the page's origin. For that profile the user agent uses credentials
omitted, cache mode `reload` and redirect `error`, bounds response size and fetch duration, and never exposes the consent
body to script. Any other profile defines its own authentication, freshness, error mapping and CSP
treatment, and meets the same exact origin and `(source, group, port)` rules. A DNSSEC locator
profile is specified here as an optional profile, while its locator record type remains pending
standardization and the source-IP profile remains the current required
profile. The consent document format is defined by
draft-ramadan-mboned-mcast-manifest-02 (§8.2, §8.3 and §11.1).
For the optional DNSSEC locator profile, the user agent relies on the document only until the earlier
of the HTTP freshness deadline and the validated locator's TTL deadline, including aliases, and never
past the earliest RRSIG expiration. A revalidated locator that names the same resource sets a new
deadline without a new fetch. A changed locator causes a fetch of the new URI; a validated answer
that removes the locator closes the membership with `"consent-withdrawn"`, and a locator that cannot
be revalidated before that deadline closes it with `"network"`.
4. **Join.** The user agent joins (S, G) natively. Where no authenticated datagram arrives, or loss against the sender's signed manifests stays high, its own AMT gateway joins through a relay found by anycast discovery (RFC 7450 §7) or, failing that, named by the AMTRELAY record (RFC 8777) in S's reverse DNS zone when DNSSEC validates it, under the conditions of draft-ramadan-mboned-mcast-manifest-02 §8.4, which keep AMT off when a proxy applies to the relay or policy rules out non-proxied UDP. The page never names a relay, and the API does not say which path is in use.
5. **Authentication.** The user agent delivers a datagram only after admitting it under the receiver rules of draft-ramadan-mboned-mcast-manifest-02 §7 for the `manifest-ed25519-2` scheme (§11.2). In outline, the sender signs records that list its datagrams' digests and sends them in band on the same flow; the draft defines the records, their verification and replay handling. A datagram that fails never reaches the page's process. draft-ramadan-moq-multicast-03 §7.2 uses the same records for native Media over QUIC receivers, so one sender serves both.
6. **Delivery.** `opened` resolves with the first delivered datagram, after the 1 to 3 s hold, and gives the `readable` stream, the sender's declared `maxBitrate` and the integrity scheme. Each chunk holds 1 to 64 authenticated datagrams that share one buffer. Each datagram carries its payload, its sequence number and epoch as the manifest draft defines them (§5.2), its arrival time, coarsened as `performance.now()` is, and the ECN field as received (RFC 3168; on the AMT path, after decapsulation per RFC 6040).
7. **Limits.** Caps on memberships per document and per site, a join budget, bitrate ceilings and two circuit breakers bound what a grant can cost. The ceilings and breakers are the browser profile in draft-ramadan-mboned-mcast-manifest-02 §8.4. A tripped breaker closes the membership with `"oversubscribed"`.

The payload is the sender's UDP payload, unchanged, and the page brings its own decoder: RTP, ROUTE, NORM, MMT, or Media over QUIC objects protected by forward error correction (draft-ramadan-moq-fec-core-01 and draft-ramadan-moq-fec-multicast-01). `ecn` gives such a page a congestion signal without a generic return channel: draft-ramadan-moq-multicast-03 §5.1 says how a receiver treats a CE mark. For QUIC multicast, the user agent counts ECN codepoints on authenticated packets and sends cumulative counts in the profile's `MC_ACK`/`MC_ACK_ECN` frame over the authenticated unicast control connection (draft-jholland-quic-multicast-09 §10.6); this is profile traffic, not a page callback. A non-QUIC page may summarize marks to its own server.

### Example

```js
async function startLive() {
  playUnicast();   // play at once: opened stays pending while the prompt is unanswered, possibly for good
  if (!('MulticastReceiver' in self)) return;

  const rx = new MulticastReceiver({
    groupAddress: '232.10.20.30',
    sourceAddress: '198.51.100.7',
    localPort: 5004,
  });

  try {
    const { readable, maxBitrate, integrityScheme } = await rx.opened;
    console.log(`joined; sender declares ${maxBitrate} bit/s, scheme ${integrityScheme}`);
    playMulticast(decoder);   // unicast plays on until the decoder can take over
    for await (const chunk of readable) {   // 1 to 64 datagrams per chunk
      for (const { data, ecn } of chunk) {
        if (ecn === 'ce') abr.congestionMark();   // counted as a loss: a router marked where it would have dropped
        // Only datagrams that verified under the sender's key. A chunk's datagrams share one
        // buffer, so decoder.push copies data (data.slice()) before keeping or transferring it.
        decoder.push(data);
      }
    }
  } catch (e) {
    if (e.name === 'AbortError') return;   // the page called close() before the open settled
    // NotAllowedError: permission, policy, no matching channel or limits.
    // NetworkError: consent fetch (including a CORS refusal or CSP block), bind or OS failure,
    // or, while reading, any close other than close(); rx.closed names the reason.
    playUnicast();   // stay on unicast, or return to it
  }
}

// The first open requires browser-owned permission UI. A user agent may require
// a user gesture for that prompt; a persisted grant opens without another prompt.
liveButton.addEventListener('click', startLive);
```

### Errors and lifecycle

- `opened` rejects with `NotAllowedError` for permission, policy, limits, the feature switched off, or no matching channel in a document that names the origin. Every consent-fetch failure (a CORS refusal or CSP block included) and every bind or join failure rejects with `NetworkError`, never earlier than 2 s after the consent fetch starts, as does an open where no path delivers a datagram by the fallback deadline (AMT is off, no anycast relay answers and no validated AMTRELAY record exists, a proxy or the WebRTC IP-handling policy rules out the relay, or the source is IPv6 and IPv6 AMT is unavailable); `opened` stays pending until the first delivered datagram, and no membership is left after a rejection, so a page learns no more about a host that did not consent than `fetch()` of the same URL tells it. `close()` before the open settles rejects `opened` with `AbortError`.
- After a successful open, `closed` resolves (never rejects) with a reason: `"closed"` after `close()`; `"oversubscribed"` when a breaker trips or a metered link puts the membership over its ceiling; `"consent-withdrawn"` when the user revokes the permission or the sender's re-fetched document drops the channel or the origin; `"network"` when the membership is lost. A page treats these outcomes as its cue to fall back to unicast. Before the first authenticated datagram, the browser may use two seconds of silence to attempt AMT; after authenticated data arrives, silence alone does not close the native membership.
- Cancelling `readable` closes the membership. A prerendered page does not prompt, fetch or join before activation. Destroying the document leaves the group. The full rules are in design-notes.md, [Errors and timing](design-notes.md#errors-and-timing).

### Dependencies on non-stable features

- **Local Network Access** (WICG). The proposal uses an abstract local-network capability for paths
  that need access to the local link. A user agent maps that capability to its platform permission
  model. The exact permission name and UI are not part of this proposal.
- **draft-ramadan-mboned-mcast-manifest-02**, an individual Internet-Draft in MBONED. It defines the consent document, its well-known URI and the `manifest-ed25519-2` scheme, and no working group has adopted it. Its browser profile (§8.4) is informative in -02, so a WICG specification cannot yet cite that section normatively.

RFC 4607 (SSM), RFC 7450 (AMT), RFC 8777 (DRIAD) and RFC 6040 are stable.

## Key scenarios

### Live delivery from a CDN or broadcaster

A sports site serves its player over HTTPS. When the viewer presses play, the page opens a `MulticastReceiver` for the broadcaster's channel and keeps its unicast stream ready. If the network delivers SSM or an AMT relay answers on it, or the sender publishes relays in a signed reverse zone that the browser can validate, the stream arrives by multicast; otherwise the page stays on unicast. The broadcaster serves the consent document from its source address and signs its flow (draft-ramadan-mboned-mcast-manifest-02 §6). When a CDN delivers the channel for the broadcaster, the CDN is the sender; [Provisioning from CDN metadata](design-notes.md#provisioning-from-cdn-metadata) shows how CDN interconnection metadata can fill its consent document.

### Devices on the local network

On a managed device whose trust store holds an enterprise root, an HTTPS control page for a camera, media server or set-top box receives the device's SSM event or media stream directly, instead of polling or relaying through a cloud. Publicly trusted CAs do not issue certificates for private addresses, so this scenario needs such a root.

### Fan-out for games and conferencing

Games and conferencing services that already distribute state or media over multicast inside an ISP or enterprise network deliver the downstream fan-out to browsers without a unicast copy per client. The page keeps WebRTC or WebTransport for its upstream and control traffic.

### The same channel over the air

A broadcaster that sends a channel by multicast can also put it in an ATSC 3.0 or 5G Broadcast emission that carries it unchanged, on the same (S, G) and port (draft-ramadan-mboned-mcast-manifest-02 §4). The page is the same, and consent is still fetched over HTTPS from S. Scans of ATSC 3.0 emissions in Las Vegas, an unpublished field observation, found private addresses. ATSC A/331 §6.1 allows a destination in a local-scope range, and a flow in that range is no channel of this API.

Without the page driving a tuner, a broadcast could reach the user agent in three ways, none of them specified: a gateway on the home network, whose multicast the ordinary native join receives; a network interface that a phone's modem presents; or the receiver stack of a television or set-top box, read by the maker's own browser. In none does the page supply anything about the broadcast: an ATSC 3.0 emission's own signalling says which flows it carries (ATSC A/330 §7.1.1; A/331 §6.3). No browser has a broadcast path for this API. Of the ATSC 3.0 tuners read for this proposal, only the developer editions and commercial models of one family of network tuners document a mode that forwards an emission's multicast packets to the LAN, and nothing read says that the addresses are kept or that a join starts it (design-notes.md, [Broadcast receivers: the same channel over the air](design-notes.md#broadcast-receivers-the-same-channel-over-the-air)).

## Alternatives considered

### Stay IWA-only

Direct Sockets already gives Isolated Web Apps SSM receive in Chrome.

- Pros: no new API; the install step is the mitigation Chrome relies on.
- Cons: it reaches only installed, allowlisted apps, never a page the user navigates to, and has no Android path. Mozilla's position on Isolated Web Apps is negative (mozilla/standards-positions#799) and WebKit's request is labelled blocked (WebKit/standards-positions#184), so it has no path to interoperability today.
- Reason for rejection: Chrome's Isolated Contexts specification asks of every IWA-only API whether its scope can be reduced until it is safe for an average page, and the TAG asked the IWA effort to document that mismatch for each API (w3ctag/design-reviews#842). This proposal is that reduced scope for one capability.

### Expose `UDPSocket` from Direct Sockets to ordinary pages

- Pros: a small IDL change.
- Cons: a raw socket in every secure context. The page would choose destinations and payloads, which is where SSRF, port scanning and DNS rebinding come from, and what Mozilla's negative position on raw sockets (mozilla/standards-positions#431) and the TAG's Direct Sockets review (w3ctag/design-reviews#548) object to.
- Reason for rejection: `MulticastReceiver` is the purpose-built, higher-level API that review asked for, and it cannot send.

### QUIC multicast (complementary)

draft-jholland-quic-multicast-09 (Holland, Pardue, Franke and Rose) adds multicast channels to QUIC. Channel data "can only be consumed in conjunction with a unicast QUIC connection" (§1), over which the server gives authorized receivers the channel keys (§4.2).

- Pros: payload confidentiality against observers who are not receivers. In a browser it would live in the browser's own QUIC stack, exposing no raw socket.
- Cons: it needs a server connection per viewer and QUIC framing at the sender.
- Not rejected: it is complementary. QUIC multicast serves QUIC-framed delivery where every viewer has a server connection; `MulticastReceiver` serves SSM senders of any payload format with no connection per viewer. This proposal neither defines nor depends on QUIC multicast, which its authors are specifying at the IETF, and a browser could implement both.

### Unicast only: WebTransport, WebRTC or HTTP

Works everywhere but sends one copy per viewer. Not rejected: it is the fallback every page using `MulticastReceiver` keeps.

### Browser extension or native application

- Cons: extensions have no UDP socket API. A native application is per platform, reaches only users who install it, and cannot hand datagrams to a page.
- Reason for rejection: reach. Only a web platform API delivers a stream to a page the user navigates to.

### A tuner API for pages, or a tuner driven over WebUSB

- Cons: the W3C TV Control API exposed television sources, scanning and television channels to pages. W3C closed its group in 2017 when a review found "no intention among respondents to build products based on the API at this time". A page can already drive a USB tuner over WebUSB as an application, as a page of ours does in Chrome, but WebUSB ships only in Chromium-based browsers, and a tuner that the page drives gets none of this API's guarantees.
- Reason for rejection: neither is needed. A broadcast that carries the channel unchanged is one more way the channel reaches the device, and the sender's consent document says which origins may receive it. See design-notes.md, [Broadcast receivers: the same channel over the air](design-notes.md#broadcast-receivers-the-same-channel-over-the-air).

### Page-verified integrity

- Cons: script would see unauthenticated network bytes, the "mixed content" objection Chromium raised against the earlier design in 2021.
- Reason for rejection: the user agent verifies, so the page sees only signed bytes.

## Consent dialog and status indicator

The browser, rather than the page, presents an origin-scoped dialog before the first join. It names the page origin and sender, says that multicast data is authenticated but shared and therefore not confidential, and describes bandwidth and network-observability costs. The choices are Allow once, Allow for this site, or Block. Dismissing the dialog leaves the join pending, as if it were never answered; only Block refuses it. Incognito, Guest, private-browsing, ephemeral, and other non-persistent secure profiles do not show a prompt or retain a grant, so a prompt-required open stays pending, as if the prompt were never answered.

Desktop and mobile browsers show a persistent browser-owned indicator while a membership is active. It names the origin, channel state, and whether native multicast or AMT is carrying the stream, and it provides revocation. Page content cannot draw this indicator or select a relay.

The multicast grant does not suppress or repurpose the ordinary HTTPS secure-context indicator. That
indicator continues to describe the authenticated HTTPS connection. A site that needs its root
domain's secure-context treatment to remain unambiguous should use a dedicated origin or subdomain
for multicast-authorized content and keep security-sensitive surfaces on an origin that does not
request multicast.

The browser judges the native path only by authenticated datagrams, against what the sender's signed manifests account for. `maxBitrate` is an admission ceiling, not an expected receive rate, and plays no part. Two seconds of silence before the first authenticated datagram starts an AMT attempt. After authenticated data has arrived, silence alone never changes path. Proposed, and not in the prototype yet: sustained loss against the manifests on the native path, the form that poor Wi-Fi multicast delivery takes (RFC 9119 §3.1.1), starts an AMT attempt beside the native join after a random delay (RFC 8777 §3.3.4.2), at a threshold below the loss breaker's; the membership moves once the tunnel delivers, and stays native if no relay answers. A path change restarts the loss breaker's count, so the breaker applies to whichever path is in use. A CE mark is a rate signal, not a path signal: the page reads `ecn` on every datagram and steps down a rung, a QUIC multicast sender learns cumulative ECN counts through `MC_ACK`/`MC_ACK_ECN` (draft-jholland-quic-multicast-09 §10.6), and the browser adds no generic report of its own.

Relay discovery tries the anycast relay addresses of RFC 7450 §7 first, which need no DNS query and reach the nearest relay that advertises them. If none answers, or the one that answers delivers nothing from the sender, it uses the relay record in the sender's reverse DNS zone (RFC 8777), and only when DNSSEC validates it: the browser validates the record itself, or relies on a resolver that its vendor lists as validating, over an authenticated channel (RFC 4035 §4.9.3). An insecure, bogus or indeterminate answer is treated as no record. DNSSEC keeps a forged DNS answer from naming a relay; it does not authenticate a relay that answers the anycast address. No relay is trusted for more than carriage, because the consent profile's authentication (today, the certificate for S's IP address) and the signed manifests authenticate every datagram. A page cannot name a relay or a resolver.

## Accessibility, Internationalization, Privacy, and Security Considerations

**Accessibility and internationalization.** The browser-owned permission dialog and active-membership indicator are localized browser UI and exposed to assistive technologies. Addresses are IP literals, so the API adds no page text to localize.

**Security.**

- The page cannot send. Apart from the consent fetch, bounded as `fetch()` of the same URL is, it causes no packet to a host it chose: the user agent's other traffic is IGMP or MLD reports on the local link and, on the AMT path, RFC 7450 messages to the anycast relay discovery addresses (RFC 7450 §7), to a relay that a DNSSEC-validated record in S's reverse zone names, and to the address in the Relay Advertisement that answers. SSRF, cross-protocol attacks and DNS rebinding need a page-chosen destination, and there is none.
- No injected byte reaches script. Every delivered datagram matches the sender's signature under a key obtained through the consent profile's authentication (today, the certificate for S's IP address).
- The user agent authenticates before it interprets any variable-length structure in a datagram, and the page parses the payload in its own sandbox.
- An injector who reaches the group can cause gaps but cannot add data.

**Privacy.**

- On the native path, a join is visible on the local link and to the ISP's access router. On the AMT path, the relay and observers of the relay leg see the receiver's IP address and (S, G) in cleartext. The sender learns IP address and origin from consent fetches, as any CORS fetch reveals them (draft-ramadan-mboned-mcast-manifest-02 §10.5).
- Where a broadcast receiver delivers a channel, whether and when it arrives can show a granted page the device's location to within that broadcast's coverage.
- Every new membership holds its first delivery for a random 1 to 3 s, which hides whether another page already receives the group. That timing attack was raised against the earlier design (GrumpyOldTroll/wicg-multicast-receiver-api#3).
- A granted page can learn a few bits of network fingerprint: whether the network delivers native multicast, ECN marks, and arrival-time dispersion.
- In private browsing, an open that would prompt shows no prompt and stays pending, as if the prompt were never answered, and no grant is stored. Grants are cleared with site data.

**Pointers.** In design-notes.md: [Security considerations](design-notes.md#security-considerations) (the threat table), [Privacy considerations](design-notes.md#privacy-considerations), [Consent model](design-notes.md#consent-model), [Untrusted input and the Rule of 2](design-notes.md#untrusted-input-and-the-rule-of-2) and [What TLS provides and what this profile provides](design-notes.md#what-tls-provides-and-what-this-profile-provides). Also [security-privacy-questionnaire.md](security-privacy-questionnaire.md) and draft-ramadan-mboned-mcast-manifest-02 §10.

## Hard open problems

1. **Who receives a channel is visible.** Joins name a channel, which is finer than DNS or SNI exposure, and v1 has no encrypted form of them. AMT over QUIC, presented in MBONED at IETF 126, would encrypt the AMT leg but is not yet an Internet-Draft.
2. **The prompt.** Martin Thomson called the Local Network Access prompt "almost exactly the wrong thing to be asking people to decide" (w3ctag/design-reviews#1116). This prompt carries that grant, so the critique applies. Its multicast half asks only about the user's own bandwidth and CPU. Whether a better consent model exists is open.
3. **Is global SSM "local"?** The user agent requires `local-network` only where the selected path needs it. Treating global SSM as local would over-ask for public sources and would also give the origin Local Network Access for fetches. The LNA owners decide this in WICG/local-network-access#6.
4. **Other applications on the same host.** A native join makes the operating system accept everything S sends to G, on every port, and on Linux, ChromeOS and Android another local socket bound to that port receives it too. The browser cannot filter for other applications.
5. **Sender deployability.** A direct source URL needs a certificate for S's IP address (Let's Encrypt issues them). For the DNSSEC locator profile, its document would need an ordinary certificate for the locator's DNS name. Every flow must be signed. Anycast, CDN and cloud source addresses, which often cannot publish AMTRELAY records in their reverse zone, are harder to serve.
6. **Network reach.** Native inter-domain SSM is rare on consumer networks, and AMT relays carry the rest at unicast cost to the relay operator. A relay is found by anycast discovery, which reaches the nearest relay that advertises the RFC 7450 §7 addresses, or through an AMTRELAY record that DNSSEC validates; a sender whose reverse zone is unsigned, or a browser that cannot validate, gets no DNS-located relay, and the page falls back to unicast. A forged DNS answer is never used; a forged Relay Advertisement or a hostile anycast relay can carry or drop a stream, and no relay can inject into one.
7. **Shared airtime.** On Wi-Fi a membership uses airtime that other devices share. The ceilings and the loss breaker bound this but do not remove it.
8. **Implementer interest.** No engine has signalled support, and Chromium declined the earlier design in 2021.
9. **Broadcast receivers.** A channel is on a broadcast only where an emission carries it on the channel's own addresses, and that is for the broadcast standards body and the broadcaster to arrange. A modem or tuner that presents a network interface inside the device is not reached by the native join by default: on Linux the join follows the routing table, and a host's reverse-path check can drop S's datagrams there. And reception through any broadcast receiver depends on where the device is, so delivery and its timing can show a granted page the device's location, which the prompt does not name.

## Stakeholder Feedback / Opposition

- **Chromium:** no signal on this proposal. On the Intent to Ship of SSM for Isolated Web Apps, Reilly Grant wrote: "The previous justification for why multicast would create a privacy issues for the web platform (see also threads on net-dev@) still applies." (2026-10-19, https://www.mail-archive.com/blink-dev@chromium.org/msg17787.html). We read that as the confidentiality point of [Hard open problems](#hard-open-problems) 1. design-notes.md answers the 2021 net-dev objections to the earlier design.
- **Gecko:** no signal on this proposal. On raw sockets Mozilla is negative: browsers must avoid "being used as a platform to attack others", and "Providing a web site with access to TCP or UDP creates the opportunity to do just that" (Martin Thomson, 2020-09-11, https://github.com/mozilla/standards-positions/issues/431#issuecomment-690860040). The same comment lets services that can be updated "provide signals that indicate a willingness to interact with web sites". That is this design: the sender publishes its consent over HTTPS, the page cannot send, and the prompt covers costs that fall on the user. On Isolated Web Apps Mozilla is negative (mozilla/standards-positions#799); this proposal neither uses nor requires them. Firefox has implemented most of Local Network Access (mozilla/standards-positions#1260).
- **WebKit:** no signal. The Isolated Web Apps request is labelled blocked (WebKit/standards-positions#184), and the Local Network Access permission request "concerns: venue" (WebKit/standards-positions#520).
- **TAG:** on Direct Sockets, "A better approach would be to expose higher-level APIs encompassing the real user needs" (w3ctag/design-reviews#548). `MulticastReceiver` is such an API. On Isolated Web Apps, the TAG asked the effort to "document the mismatch for each IWA-only API" (w3ctag/design-reviews#842).
- **WebTransport WG:** closed the multicast use case because "Chrome has stated that they have no intent to support multicast" (w3c/webtransport#371, 2022-01-05). This proposal is not a WebTransport extension.
- **Web developers:** Blockcast, the author's employer, would use it. There are no other public signals yet.

## References & acknowledgements

### Relationship to earlier work

This proposal descends from Akamai's Multicast Receive API (Jake Holland, 2019 to 2021). It keeps that API's interface name, SSM-only receive-only scope, stream of datagrams and per-origin CORS consent. It differs where Chromium found that design short: consent is anchored by a certificate for S's IP address, not a metadata host found through unsigned DNS; the user agent verifies in-band authenticity; there is an explicit permission; and the bounds need nothing from the network. Detail: [design-notes.md](design-notes.md#relationship-to-the-multicast-receive-api-proposal).

Thanks to the proposals and projects that shaped this one: Akamai's Multicast Receive API; AMBI, DORMS and the multicast security analysis in MBONED; QUIC multicast; Direct Sockets; Local Network Access; and the W3C Multicast Community Group (2021 to 2023).

### IETF documents that define the mechanisms

- draft-ramadan-mboned-mcast-manifest-02, "Signed Digest Manifests for Multicast Datagram Authentication": the consent document, its well-known URI, `manifest-ed25519-2`, receiver rules and the browser profile.
- draft-ramadan-moq-multicast-03, "Multicast Delivery and Endpoint Discovery for Media over QUIC": §5.1 (ECN) and §7.2 (the same records for Media over QUIC).
- draft-ramadan-moq-fec-core-01, draft-ramadan-moq-fec-multicast-01, draft-ramadan-moq-fec-block-codes-01 and draft-ramadan-moq-fec-catalog-01: forward error correction for Media over QUIC.
- draft-jholland-quic-multicast-09, "Multicast Extension for QUIC".
- draft-ietf-mboned-ambi-05, draft-ietf-mboned-dorms-08 and draft-ietf-mboned-multicast-security-02.
- RFC 4607 (SSM), RFC 7450 (AMT), RFC 8777 (DRIAD), RFC 3168 and RFC 6040 (ECN), RFC 4035 (DNSSEC) and RFC 9119 (multicast over IEEE 802 wireless media).

### Broadcast systems

- ATSC (Advanced Television Systems Committee) A/330 and A/331 for ATSC 3.0; ETSI (European Telecommunications Standards Institute) TS 103 720 for 5G Broadcast.

### Web platform

- W3C Secure Contexts, Permissions, Permissions Policy, Fetch and Streams.
- Local Network Access: https://github.com/WICG/local-network-access
- Direct Sockets: https://github.com/WICG/direct-sockets
- Isolated Contexts: https://github.com/WICG/isolated-web-apps/blob/main/isolated-contexts.bs
- Akamai Multicast Receive API: https://github.com/GrumpyOldTroll/wicg-multicast-receiver-api
- W3C TV Control API: https://www.w3.org/TR/tvcontrol-api/ ; WebUSB: https://wicg.github.io/webusb/

### Positions and reviews

- Mozilla: https://github.com/mozilla/standards-positions/issues/431, https://github.com/mozilla/standards-positions/issues/799, https://github.com/mozilla/standards-positions/issues/1260
- WebKit: https://github.com/WebKit/standards-positions/issues/184, https://github.com/WebKit/standards-positions/issues/520
- TAG: https://github.com/w3ctag/design-reviews/issues/548, https://github.com/w3ctag/design-reviews/issues/842, https://github.com/w3ctag/design-reviews/issues/1116
- Chromium net-dev review of the earlier design (2021): https://groups.google.com/a/chromium.org/g/net-dev/c/TjbMyPKuRHs
- WebTransport: https://github.com/w3c/webtransport/issues/371

design-notes.md, [References](design-notes.md#references), has the full list.

## Appendix: WebIDL

The same IDL is in [index.bs](index.bs). Script sees `_sequence` as `sequence`.

```webidl
[Exposed=Window, SecureContext]
interface MulticastReceiver {
  constructor(MulticastReceiverOptions options);
  readonly attribute Promise<MulticastReceiverOpenInfo> opened;
  readonly attribute Promise<MulticastReceiverCloseInfo> closed;
  Promise<undefined> close();
};

enum MulticastIntegrityScheme { "manifest-ed25519-2" };

enum MulticastCloseReason { "closed", "oversubscribed", "consent-withdrawn", "network" };

enum MulticastEcn { "not-ect", "ect0", "ect1", "ce" };

dictionary MulticastReceiverCloseInfo {
  required MulticastCloseReason reason;
};

dictionary MulticastReceiverOptions {
  // 232.0.0.0/8 minus 232.0.0.0/24 and 232.128.0.0/24, or ff3e::8000:0000 to ff3e::ffff:ffff
  required DOMString groupAddress;
  // IP literal of S, without a zone identifier; a loopback or link-local source (0.0.0.0 and :: included),
  // a multicast, limited-broadcast, 0.0.0.0/8, 240.0.0.0/4 or IPv4-mapped source, or one of another address family than
  // groupAddress throws TypeError; every open may also need a user-agent local-network capability
  required DOMString sourceAddress;
  // destination port of the group traffic (the port this profile binds);
  // named as in UDPSocket bound mode
  required [EnforceRange] unsigned short localPort;   // 1024-65535
};

dictionary MulticastDatagram {
  Uint8Array data;           // the UDP payload, unchanged, as a view into the chunk's one ArrayBuffer; only authenticated datagrams are delivered
  unsigned long long _sequence;   // exposed to script as sequence (the leading _ escapes the WebIDL keyword); manifest position within `epoch` (draft-ramadan-mboned-mcast-manifest-02 section 5.2), which restarts it at any value; at most 2^53 - 1, so exact as a JavaScript Number
  unsigned long epoch;        // the `epoch` of the manifest that listed the datagram; `sequence` gives emission order only within one epoch
  DOMHighResTimeStamp receiveTime;   // arrival time as a relative high resolution time given the MulticastReceiver's relevant global object (coarsened as performance.now() is there), taken before the authentication hold
  MulticastEcn ecn;              // ECN field of the IP header as received (RFC 3168); "not-ect" when the sender does not mark; on the AMT path, the RFC 6040 decapsulated value
};

dictionary MulticastReceiverOpenInfo {
  ReadableStream readable;   // each chunk is a sequence<MulticastDatagram> of 1 to 64 authenticated datagrams
  unsigned long long maxBitrate;   // bits/s, from the sender's consent document
  MulticastIntegrityScheme integrityScheme;
};
```
