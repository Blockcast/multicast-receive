# Multicast Receive for the Open Web

Status: private editor's draft, proposed for WICG incubation; a WICG/proposals issue is not yet filed.

Licence: the W3C Software and Document License for the documents, and the W3C CLA for
contributions to the specification; see [LICENSE.md](LICENSE.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

## Summary

`MulticastReceiver` is a native, receive-only, source-specific multicast API for ordinary HTTPS
pages. The browser asks the user, checks that the sender published the channel for the page's
origin, joins the group (through its own AMT gateway where the network has no multicast),
authenticates every datagram against the sender's key, and hands the page a `ReadableStream` of
authenticated payloads. A page cannot send through it or choose a destination, port or relay. It
needs no install, no Isolated Web App and no Direct Sockets.

## Contents

- [explainer.md](explainer.md): the explainer, a short reader-facing summary of the proposal.
- [design-notes.md](design-notes.md): the longer design record the explainer was cut from.
- [index.bs](index.bs): the Bikeshed source of the specification draft. It carries the
  explainer's IDL and points to design-notes.md for behaviour and for security and privacy.
- [security-privacy-questionnaire.md](security-privacy-questionnaire.md): answers to the W3C TAG
  "Self-Review Questionnaire: Security and Privacy", drawn from design-notes.md.

The explainer, the design notes and the questionnaire are informative. The mechanisms they
describe are defined in the IETF drafts below, and those drafts govern.

## Related IETF Internet-Drafts

As the explainer's References name them:

- draft-ramadan-mboned-mcast-manifest-01 (normative home: wire formats, consent document, well-known URI)
- draft-ramadan-moq-multicast-02 (section 5.1, ECN; section 7.2, the MoQ profile)
- draft-ramadan-moq-fec-core-00, -fec-multicast-00, -fec-block-codes-00 and -fec-catalog-00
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
