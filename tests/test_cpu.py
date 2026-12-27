"""All 15625 six-minute CPU windows and longer ones, with incidents found again from where each run starts."""
import itertools
import random
import unittest

from support import observe, row


def expected(values):
    """(incidents, state) worked out from the starts of runs, without the module under test."""
    high = [value in range(90, 101) for value in values] + [False, False]
    starts = [n for n in range(len(values)) if high[n] and (n == 0 or not high[n - 1])]
    incidents = len([n for n in starts if high[n + 1] and high[n + 2]])
    if high[len(values) - 3:len(values)] == [True] * 3:
        return incidents, "PRESSURE"
    if values.count(None):
        return incidents, "UNKNOWN"
    return incidents, "IDLE" if set(values) == {0} else "NORMAL"


def up(values, counter=5):
    return [{"collector": "UP", "cpu": value, "counter": counter} for value in values]


class Windows(unittest.TestCase):
    def test_all_15625_windows_of_six_minutes(self):
        count, states = 0, set()
        for values in itertools.product((None, 0, 89, 90, 100), repeat=6):
            document = {"version": 1, "slots": 6, "sources": [{"id": "L01", "kind": "LINUX", "samples": up(values)}]}
            observe.validate(document)
            got = observe.analyze(document)
            incidents, state = expected(list(values))
            self.assertEqual(got["sources"], [{
                "id": "L01", "kind": "LINUX", "expected": 6, "observed": 6 - values.count(None), "down": 0,
                "high_samples": values.count(90) + values.count(100), "throttling": None,
                "incidents": incidents, "state": state, "intervals": 5, "resets": 0, "gaps": 0, "delta": 0}], values)
            self.assertEqual(got["decision"], {"PRESSURE": "PRESSURE", "UNKNOWN": "INCOMPLETE"}.get(state, "CLEAR"))
            states.add((incidents, state))
            count += 1
        self.assertEqual(count, 15625)
        self.assertEqual(states, {(0, "IDLE"), (0, "NORMAL"), (1, "NORMAL"), (0, "UNKNOWN"), (1, "UNKNOWN"),
                                  (1, "PRESSURE")})

    def test_random_windows_of_twelve_minutes(self):
        pick, most = random.Random(23), 0
        for _ in range(4000):
            values = [pick.choice((None, 0, 1, 50, 89, 90, 91, 95, 99, 100, 100, 95)) for _ in range(12)]
            self.assertEqual(observe.read_cpu(values), expected(values), values)
            most = max(most, expected(values)[0])
        self.assertEqual(most, 3)


class Cases(unittest.TestCase):
    def check(self, cpu, incidents, state, observed, down=0):
        got = row(cpu)
        self.assertEqual((got["incidents"], got["state"], got["observed"], got["down"]),
                         (incidents, state, observed, down), cpu)

    def test_several_long_runs_in_twelve_minutes(self):
        self.check("90 90 90 0 90 90 90 90 0 90 90 90", 3, "PRESSURE", 12)
        self.check("90 90 90 90 90 90 90 90 90 90 90 90", 1, "PRESSURE", 12)
        self.check("90 90 90 0 90 90 90 90 90 90 90 0", 2, "NORMAL", 12)

    def test_recovery_keeps_the_earlier_incident(self):
        self.check("95 95 95 89", 1, "NORMAL", 4)
        self.check("95 95 95 0 0 0", 1, "NORMAL", 6)
        self.check("95 95 95 89 95 95", 1, "NORMAL", 6)

    def test_outages_break_runs_and_leave_the_state_unknown(self):
        self.check("95 95 95 x x 20 95 95 95 x 30 30", 2, "UNKNOWN", 9, 3)
        self.check("95 95 x 95 95 x 95 95 x 95 95 x", 0, "UNKNOWN", 8, 4)
        self.check("x x x x x x x x x 95 95 95", 1, "PRESSURE", 3, 9)
        self.check("95 95 95 x", 1, "UNKNOWN", 3, 1)
        self.check("x x x x", 0, "UNKNOWN", 0, 4)

    def test_a_missing_reading_is_neither_an_outage_nor_a_zero(self):
        self.check("0 0 0 0", 0, "IDLE", 4)
        self.check("0 0 - 0", 0, "UNKNOWN", 3)
        self.check("0 0 x 0", 0, "UNKNOWN", 3, 1)
        self.check("0 1 0 0", 0, "NORMAL", 4)

    def test_the_counter_does_not_change_the_cpu_result(self):
        for cpu in ("0 0 0 0", "5 5 5 5", "0 - 0 0", "10 95 95 95"):
            results = [row(cpu, counter) for counter in ("0 0 0 0", "9 1 9 1", "- - - -", "0 1 2 4294967295")]
            self.assertEqual(len({(r["incidents"], r["state"], r["observed"]) for r in results}), 1)


if __name__ == "__main__":
    unittest.main()
