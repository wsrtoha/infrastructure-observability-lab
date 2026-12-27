"""Two kinds of source in all 36 combinations, priority, order, what the report keeps and what it cannot see."""
import copy
import itertools
import json
import random
import unittest

from support import encode, observe, report, run_cli, source, window

# For each finding: CPU and counter readings, the row they give without id and kind, and the decision for it alone.
FINDINGS = {
    "idle": ("0 0 0 0", "5 5 5 5", (4, 4, 0, 0, "IDLE", 3, 0, 0, 0), "CLEAR"),
    "normal": ("10 20 30 20", "5 6 7 8", (4, 4, 0, 0, "NORMAL", 3, 0, 0, 3), "CLEAR"),
    "pressure": ("10 90 95 100", "5 6 7 8", (4, 4, 0, 1, "PRESSURE", 3, 0, 0, 3), "PRESSURE"),
    "unknown": ("10 - 30 20", "5 6 7 8", (4, 3, 0, 0, "UNKNOWN", 3, 0, 0, 3), "INCOMPLETE"),
    "reset": ("10 20 30 20", "5 6 2 8", (4, 4, 0, 0, "NORMAL", 2, 1, 0, 7), "INCOMPLETE"),
    "gap": ("10 20 30 20", "- 6 7 8", (4, 4, 0, 0, "NORMAL", 2, 0, 1, 2), "INCOMPLETE"),
}
KEYS = ("expected", "observed", "down", "incidents", "state", "intervals", "resets", "gaps", "delta")
RANK = ("CLEAR", "INCOMPLETE", "THROTTLED", "PRESSURE")


def expected_row(name, finding):
    host = name.startswith("L")
    signal = "NO_INCREASE" if finding == "idle" else "THROTTLED"
    return dict(zip(KEYS, FINDINGS[finding][2]), id=name, kind="LINUX" if host else "CONTAINER",
                high_samples=3 if finding == "pressure" else 0, throttling=None if host else signal)


class Report(unittest.TestCase):
    def test_36_pairs_of_findings_in_both_orders(self):
        count = 0
        for linux, container in itertools.product(FINDINGS, repeat=2):
            pair = [source(*FINDINGS[linux][:2], name="L01"), source(*FINDINGS[container][:2], name="C01")]
            status = {"idle": "CLEAR", "pressure": "PRESSURE"}.get(container, "THROTTLED")
            decision = max((FINDINGS[linux][3], status), key=RANK.index)
            for order in (pair, pair[::-1]):
                self.assertEqual(report(window(*order)), {
                    "decision": decision, "sources": [expected_row("C01", container), expected_row("L01", linux)]})
            count += 1
        self.assertEqual(count, 36)

    def test_eight_sources_are_sorted_by_id(self):
        names = ["L10", "C02", "L02", "C10", "L01", "C99", "C01", "L99"]
        got = report(window(*(source(name=name) for name in names)))
        self.assertEqual([r["id"] for r in got["sources"]], ["C01", "C02", "C10", "C99", "L01", "L02", "L10", "L99"])

    def test_one_source_among_eight_decides_the_window(self):
        for finding, (cpu, counter, _, decision) in FINDINGS.items():
            for position in range(8):
                sources = [source("0 0 0 0", "5 5 5 5", "L%02d" % (n + 1)) for n in range(8)]
                sources[position] = source(cpu, counter, "L%02d" % (position + 1))
                got = report(window(*sources))
                self.assertEqual(got["decision"], decision, (finding, position))
                self.assertEqual(got["sources"][position], expected_row("L%02d" % (position + 1), finding))

    def test_a_gap_filled_with_zero_cannot_be_detected(self):
        self.assertEqual(report(window(source("0 0 x 0", "7 7 x 7")))["decision"], "INCOMPLETE")
        self.assertEqual(report(window(source("0 0 0 0", "7 7 7 7")))["decision"], "CLEAR")

    def test_the_report_has_exactly_the_specified_fields(self):
        got = report(window())
        self.assertEqual(set(got), {"decision", "sources"})
        self.assertEqual(set(got["sources"][0]), {"id", "kind", "high_samples", "throttling", *KEYS})

    def test_order_of_sources_and_keys_does_not_change_the_bytes_or_the_input(self):
        pick = random.Random(5)
        value = window(*(source(cpu, counter, name) for name, (cpu, counter, _, _) in
                         zip(("L03", "C07", "L01", "C01", "C02", "L09"), FINDINGS.values())))
        answer = observe.evaluate(encode(value))
        self.assertEqual(run_cli(encode(value))[:2], answer)
        for _ in range(100):
            pick.shuffle(value["sources"])
            value = dict(pick.sample(sorted(value.items()), len(value)))
            before = copy.deepcopy(value)
            observe.analyze(value)
            self.assertEqual(value, before)
            self.assertEqual(observe.evaluate(json.dumps(value, indent=1).encode()), answer)

    def test_only_clear_exits_0(self):
        for finding, (cpu, counter, _, decision) in FINDINGS.items():
            code, out, _ = run_cli(encode(window(source(cpu, counter))))
            self.assertEqual((code, json.loads(out)["decision"]), (0 if decision == "CLEAR" else 1, decision), finding)


if __name__ == "__main__":
    unittest.main()
