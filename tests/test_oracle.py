"""The frozen acceptance oracle: its exact bytes, every case through the real command, and proof that a miss fails."""
import hashlib
import json
import unittest
import zlib

from support import ROOT, run_cli

SHA256 = "ac5d394318e545fc4059e558366538d83030a0e3b9c941be7f1c12d6753eb162"
ORACLE = ROOT / "tests" / "oracle" / "acceptance-oracle-v1.0.json"
# Only the new row fields live in the supplement, in the original output order.
EXTRA = ORACLE.with_name("report-fields-v0.2.json")
FIELDS = ('high_samples', 'throttling')


def matches(case, answer):
    return answer == (case["exit"], case["stdout"].encode("ascii"), case["stderr"].encode("ascii"))


class Oracle(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads(ORACLE.read_bytes())["cases"]
        data = EXTRA.read_bytes()
        self.assertEqual(zlib.crc32(data), 16327700)
        fields = json.loads(data)
        for case in self.cases:
            if case["exit"] == 2:
                continue
            expected = json.loads(case["stdout"])
            for row, values in zip(expected["sources"], fields.pop(case["id"]), strict=True):
                self.assertTrue(row.keys().isdisjoint(FIELDS))
                row.update(zip(FIELDS, values, strict=True))
            case["stdout"] = json.dumps(expected, sort_keys=True, separators=(",", ":")) + "\n"
        self.assertEqual(fields, {})

    def test_the_oracle_is_the_frozen_file(self):
        self.assertEqual(hashlib.sha256(ORACLE.read_bytes()).hexdigest(), SHA256)
        self.assertEqual([c["id"] for c in self.cases], ["C%03d" % n for n in range(1, 134)])

    def test_every_case_matches_exit_stdout_and_stderr(self):
        for case in self.cases:
            with self.subTest(case["id"]):
                answer = run_cli(bytes(case["stdin_bytes"]), case["argv"])
                self.assertTrue(matches(case, answer), answer)

    def test_a_wrong_exit_output_or_error_text_is_rejected(self):
        case = self.cases[0]
        code, out, err = good = run_cli(bytes(case["stdin_bytes"]), case["argv"])
        self.assertTrue(matches(case, good))
        for wrong in ((1, out, err), (code, out[:-1], err), (code, out + b"\n", err), (code, out[:-1] + b"\r\n", err),
                      (code, out.replace(b"L01", b"L02"), err), (code, out, b"\n")):
            self.assertFalse(matches(case, wrong), wrong)


if __name__ == "__main__":
    unittest.main()
