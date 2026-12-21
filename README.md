# Multicast Receive for the Open Web

Status: public editor's draft, proposed for WICG incubation.

Licence: the W3C Software and Document License for the documents, and the W3C CLA for
contributions to the specification; see [LICENSE.md](LICENSE.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

## Summary

`MulticastReceiver` is a native, receive-only, source-specific multicast API for ordinary HTTPS
pages. The browser asks the user, checks that the sender published the channel for the page's
origin, joins the group (through its own AMT gateway where the network has no multicast),
authenticates every datagram against the sender's key, and hands the page a `ReadableStream` of
authenticated payloads. A page cannot send through it, choose a destination or relay, or receive on a port the sender did not publish for its origin. It
needs no install, no Isolated Web App and no Direct Sockets.

## Contents

- [explainer.md](explainer.md): the explainer, a short reader-facing summary of the proposal.
- [design-notes.md](design-notes.md): the longer design record the explainer was cut from.
- [index.bs](index.bs): the Bikeshed source of the specification draft. It carries the
  explainer's IDL and points to design-notes.md for behaviour and for security and privacy.
- [security-privacy-questionnaire.md](security-privacy-questionnaire.md): answers to the W3C TAG
  "Self-Review Questionnaire: Security and Privacy", drawn from design-notes.md.
- [standards-review.md](standards-review.md): comparison with WICG/W3C review patterns, vendor
  positions, TAG concerns, and remaining standards work.
- [wpt-plan.md](wpt-plan.md): browser-neutral Web Platform Tests plan for permissions, workers,
  authentication, transport families, lifecycle, and privacy behavior.
- [implementation-status.md](implementation-status.md): conservative source, build, and runtime
  evidence by user agent and platform.

The explainer, the design notes and the questionnaire are informative. The mechanisms they
describe are defined in the IETF drafts below, and those drafts govern.

## Related IETF Internet-Drafts

As the explainer's References name them:

- draft-ramadan-mboned-mcast-manifest-02 (normative home: wire formats, consent document, well-known URI)
- draft-ramadan-moq-multicast-03 (section 5.1, ECN; section 7.2, the MoQ profile)
- draft-ramadan-moq-fec-core-01, -fec-multicast-01, -fec-block-codes-01 and -fec-catalog-01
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

## Rendered draft

The Bikeshed source is published automatically from `main` with the W3C `spec-prod` workflow.
The rendered draft is available at
[blockcast.github.io/multicast-receive](https://blockcast.github.io/multicast-receive/).
