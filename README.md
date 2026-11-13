# Multicast Receive for the Open Web

Status: private editor's draft, proposed for WICG incubation; a WICG/proposals issue is not yet filed.

Licence: the W3C Software and Document License for the documents, and the W3C CLA for
contributions to the specification; see [LICENSE.md](LICENSE.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

## Summary

Direct Sockets gives Isolated Web Apps (IWAs) TCP, UDP and source-specific multicast. The explainer
answers the question that Chrome's Isolated Contexts specification asks of every IWA-only API:
"Can the scope of the API be reduced such that it no longer poses an unacceptable risk if exposed
to an average web page?" For one Direct Sockets capability the answer is yes.

A page that only receives a source-specific multicast stream (S, G), the datagrams that source
address S sends to group address G, which the sender has explicitly published for that origin,
with per-datagram authenticity enforced by the browser and hard resource caps, cannot address an
application byte to a page-chosen host. The one unicast request it makes to a page-chosen address,
the consent fetch to the source IP, is an ordinary Fetch-spec fetch with the document as client.
On networks without native multicast the user agent's AMT gateway also sends RFC 7450 control
messages, but only to global-unicast relays on port 2268 that the AMTRELAY record (RFC 8777) in
S's reverse DNS zone names, or that a Relay Advertisement from such a relay names, never to a
page-chosen host.

The explainer proposes a new, purpose-built `MulticastReceiver` interface exposed to secure
contexts. Direct Sockets' behaviour in Isolated Web Apps is unchanged.

## Contents

- [explainer.md](explainer.md): the explainer, the full text of the proposal.
- [index.bs](index.bs): the Bikeshed source of the specification draft. It carries the
  explainer's IDL and points to the explainer for behaviour and for security and privacy.
- [security-privacy-questionnaire.md](security-privacy-questionnaire.md): answers to the W3C TAG
  "Self-Review Questionnaire: Security and Privacy", drawn from the explainer.

## Related IETF Internet-Drafts

As the explainer's References name them:

- draft-ramadan-mboned-mcast-manifest-01 (normative home: wire formats, consent document, well-known URI)
- draft-ramadan-moq-multicast-02 (section 7.2, the MoQ profile)
- draft-ietf-mboned-multicast-security-02 (2026-10-26)
- draft-ietf-mboned-dorms-08
- draft-ietf-mboned-ambi-05
- draft-jholland-quic-multicast-09

## Building the spec

```sh
pipx install bikeshed
bikeshed spec index.bs
```

This writes index.html, which git ignores.

## If the proposal moves to the WICG

The proposal is for WICG incubation; a WICG/proposals issue is not yet filed. This repository
follows the layout of WICG proposal repositories such as WICG/local-network-access, without three
of their files: .pr-preview.json, .github/workflows/auto-publish.yml and .github/dependabot.yml. A
WICG repository would have them, and its index.bs would take the WICG Status, Repository and URL
metadata. LICENSE.md, CONTRIBUTING.md and w3c.json already use the WICG terms.
