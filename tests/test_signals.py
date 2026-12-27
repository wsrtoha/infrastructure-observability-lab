"""Sustained CPU use, isolated high samples and the last container interval."""
import json
import unittest

from support import encode, report, run_cli, source, window


class Signals(unittest.TestCase):
    def test_dips_break_incidents_but_keep_high_samples(self):
        result = report(window(source("99 99 89 " * 4)))
        row = result["sources"][0]
        self.assertEqual((result["decision"], row["high_samples"], row["incidents"]), ("CLEAR", 8, 0))

    def test_throttling_at_sixty_percent(self):
        data = window(source("60 " * 12, " ".join(str(i * 5000) for i in range(12)), "C01"))
        code, raw, err = run_cli(encode(data))
        result = json.loads(raw)
        row = result["sources"][0]
        self.assertEqual((code, err, result["decision"]), (1, b"", "THROTTLED"))
        self.assertEqual((row["state"], row["high_samples"], row["delta"], row["throttling"]),
                         ("NORMAL", 0, 55000, "THROTTLED"))

    def test_only_the_latest_comparable_pair_can_signal_throttling(self):
        for values, signal, decision in (("0 5 5 5", "NO_INCREASE", "CLEAR"),
                                         ("0 5 5 6", "THROTTLED", "THROTTLED"),
                                         ("0 5 5 1", "UNKNOWN", "INCOMPLETE"),
                                         ("0 5 - 8", "UNKNOWN", "INCOMPLETE"),
                                         ("0 5 8 -", "UNKNOWN", "INCOMPLETE"),
                                         ("0 - 8 9", "THROTTLED", "THROTTLED")):
            result = report(window(source("60 " * 4, values, "C01")))
            self.assertEqual((result["sources"][0]["throttling"], result["decision"]), (signal, decision))

    def test_pressure_keeps_the_throttling_signal(self):
        result = report(window(source("- 90 91 92", "0 1 2 3", "C01")))
        row = result["sources"][0]
        self.assertEqual((result["decision"], row["throttling"], row["high_samples"], row["observed"]),
                         ("PRESSURE", "THROTTLED", 3, 3))
