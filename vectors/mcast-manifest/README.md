# mcast-manifest negative test vectors (proposed for -03)

Negative vectors N0-N31 for draft-ramadan-mboned-mcast-manifest (manifest-ed25519-2, MHM2), derived from the
positive record in the -02 Test Vectors appendix. The generator is the provenance: when -03 text is drafted
upstream, copy these files into the draft source and keep the generator. N6, N14, N16-N22 and N29-N31
hold receiver state (minEpoch, duplicates, replay floor, key range, epoch end, grace period); N0, N17, N22, N24 and
N29 are controls that verify. N30 and N31 each trip two checks and name the earlier one in the order of step 1.

- `manifest_negative_vectors.py`: generator and reference verifier (needs `cryptography`; the test fails without it)
- `mcast-manifest-03-negative-vectors.md`: rendered vectors (draft appendix text)
- `vectors.json`: the same vectors, machine-readable, for WPT negatives and other implementations
- `test_manifest_negative_vectors.py`: checks both outputs are current and every verdict holds

Regenerate: `python3 manifest_negative_vectors.py --write-md mcast-manifest-03-negative-vectors.md --write-json vectors.json`
Test: `python3 -m unittest test_manifest_negative_vectors`

Drafted by an AI agent (Claude, Anthropic, Paperclip MulticastEngineer lane); a human reviews before use.
