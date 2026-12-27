"""All 4096 six-minute counter windows, compared with a classification of each pair by a literal table."""
import itertools
import json
import random
import unittest

from support import observe, row

TOP = 4294967295
# What each pair of adjacent readings counts as, with the amount it adds. Rows are the earlier reading.
PAIRS = {
    None: {None: "gap", 0: "gap", 1: "gap", TOP: "gap"},
    0: {None: "gap", 0: 0, 1: 1, TOP: 4294967295},
    1: {None: "gap", 0: "reset", 1: 0, TOP: 4294967294},
    TOP: {None: "gap", 0: "reset", 1: "reset", TOP: 0},
}


class Windows(unittest.TestCase):
    def test_all_4096_windows_of_six_minutes(self):
        count, unknown = 0, 0
        for values in itertools.product((None, 0, 1, TOP), repeat=6):
            kinds = [PAIRS[a][b] for a, b in zip(values, values[1:])]
            amounts = [kind for kind in kinds if type(kind) is int]
            expected = {"intervals": len(amounts), "resets": kinds.count("reset"), "gaps": kinds.count("gap"),
                        "delta": sum(amounts) if amounts else None}
            document = {"version": 1, "slots": 6, "sources": [{"id": "C01", "kind": "CONTAINER", "samples": [
                {"collector": "UP", "cpu": 0, "counter": value} for value in values]}]}
            observe.validate(document)
            got = observe.analyze(document)
            found = {key: got["sources"][0][key] for key in expected}
            self.assertEqual(found, expected, values)
            self.assertEqual(found["intervals"] + found["resets"] + found["gaps"], 5)
            last = kinds[-1]
            signal = "UNKNOWN" if type(last) is str else "THROTTLED" if last else "NO_INCREASE"
            self.assertEqual(got["sources"][0]["throttling"], signal)
            decision = "CLEAR" if len(amounts) == 5 else "INCOMPLETE"
            self.assertEqual(got["decision"], "THROTTLED" if signal == "THROTTLED" else decision)
            unknown += found["delta"] is None
            count += 1
        self.assertEqual(count, 4096)
        self.assertGreater(unknown, 0)

    def test_random_windows_follow_the_definition(self):
        pick = random.Random(7)
        for _ in range(3000):
            values = [pick.choice((None, pick.randint(0, 9), pick.randint(0, TOP))) for _ in range(12)]
            pairs = [(values[n], values[n + 1]) for n in range(11)]
            known = [(a, b) for a, b in pairs if None not in (a, b)]
            rising = [b - a for a, b in known if b >= a]
            self.assertEqual(observe.read_counter(values), {
                "intervals": len(rising), "resets": len(known) - len(rising), "gaps": 11 - len(known),
                "delta": sum(rising) if rising else None})


class Cases(unittest.TestCase):
    def check(self, counter, intervals, resets, gaps, delta):
        got = row("5 " * len(counter.split()), counter)
        self.assertEqual((got["intervals"], got["resets"], got["gaps"], got["delta"]),
                         (intervals, resets, gaps, delta), counter)

    def test_a_reset_adds_nothing_and_is_never_a_negative_or_wrapped_amount(self):
        self.check("500 510 4 9", 2, 1, 0, 15)
        self.check("4294967295 0 0 0", 2, 1, 0, 0)
        self.check("9 7 5 3", 0, 3, 0, None)
        self.check("5 9 1 5 0 2", 3, 2, 0, 10)

    def test_a_gap_is_not_bridged(self):
        self.check("10 - 20 25", 1, 0, 2, 5)
        self.check("10 - - 20", 0, 0, 3, None)
        self.check("- 10 20 -", 1, 0, 2, 10)

    def test_a_known_zero_differs_from_an_unknown_delta(self):
        self.check("3 3 3 3", 3, 0, 0, 0)
        self.check("- - - -", 0, 0, 3, None)
        self.check("3 3 - 3", 1, 0, 2, 0)

    def test_the_sum_can_pass_32_bits(self):
        self.check("0 4294967295 0 4294967295 0 4294967295", 3, 2, 0, 12884901885)

    def test_a_large_change_alone_raises_no_alarm(self):
        self.assertEqual(observe.evaluate(json.dumps({"version": 1, "slots": 4, "sources": [
            {"id": "L01", "kind": "LINUX", "samples": [
                {"collector": "UP", "cpu": 1, "counter": value} for value in (0, 1, 2, TOP)]}]}).encode())[0], 0)


if __name__ == "__main__":
    unittest.main()
