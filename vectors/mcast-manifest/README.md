# mcast-manifest negative test vectors (proposed for -03)

Negative vectors N0-N28 for draft-ramadan-mboned-mcast-manifest (manifest-ed25519-2, MHM2), derived from the
positive record in the -02 Test Vectors appendix. The generator is the provenance: when -03 text is drafted
upstream, copy these files into the draft source and keep the generator. N16-N22 hold receiver state
(replay floor, key range, epoch end, grace period); N17, N22 and N24 are controls that verify.

- `manifest_negative_vectors.py`: generator and reference verifier (needs `cryptography`; the test fails without it)
- `mcast-manifest-03-negative-vectors.md`: rendered vectors (draft appendix text)
- `vectors.json`: the same vectors, machine-readable, for WPT negatives and other implementations
- `test_manifest_negative_vectors.py`: checks both outputs are current and every verdict holds

Regenerate: `python3 manifest_negative_vectors.py --write-md mcast-manifest-03-negative-vectors.md --write-json vectors.json`
Test: `python3 -m unittest test_manifest_negative_vectors`

Drafted by an AI agent (Claude, Anthropic, Paperclip MulticastEngineer lane); a human reviews before use.
