import sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import manifest_negative_vectors as m
except ImportError:  # no `cryptography`
    m = None


@unittest.skipIf(m is None, "cryptography not installed")
class NegativeVectors(unittest.TestCase):
    def test_documents_are_current_and_every_verdict_holds(self):
        # render() asserts each vector's verdict against the reference checker
        self.assertEqual((HERE / "mcast-manifest-03-negative-vectors.md").read_text(), m.render())
        self.assertEqual((HERE / "vectors.json").read_text(), m.render_json())

    def test_control_is_the_appendix_record(self):
        self.assertEqual(m.POS.hex()[:32], "4d484d32000000010000001100000000")
        self.assertEqual(m.POS[-64:].hex()[:32], "b7bffcf63fc764c87438b55e521dccaf")


if __name__ == "__main__":
    unittest.main()
