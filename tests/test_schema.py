"""Exact fields, types, bounds, source identities, sample counts and refusal of the whole document."""
import copy
import itertools
import unittest

from support import INVALID, encode, observe, run_cli, samples, source, window

WRONG = [True, False, 1.5, "", "x", "1", [], {}, [1], {"cpu": 1}]


def near(word):
    """Spellings that must not pass for the word: case, padding, lookalike letters and doubling."""
    return [word.lower(), word.title(), word + " ", " " + word, word + "\n", word + "\u0000", "\uff30" + word[1:],
            word + word]


def with_sample(position=1, **changes):
    value = window()
    value["sources"][0]["samples"][position].update(changes)
    return value


class Schema(unittest.TestCase):
    def ok(self, value):
        observe.validate(value)

    def bad(self, value, note=None):
        with self.assertRaises(observe.Invalid, msg=note):
            observe.validate(value)

    def test_the_version_is_the_integer_1(self):
        self.ok(window(version=1))
        for value in [0, 2, -1, None, 10 ** 400, *WRONG]:
            self.bad(window(version=value), repr(value)[:20])

    def test_4_to_12_slots_and_exactly_that_many_samples(self):
        for slots in range(4, 13):
            self.ok(window(source("1 " * slots)))
            for count in (slots - 1, slots + 1):
                self.bad(window(source("1 " * count), slots=slots), (slots, count))
        for slots in (0, 1, 3, 13):
            self.bad(window(dict(source(), samples=samples("1 " * slots)), slots=slots), slots)
        for value in [None, 4.0, *WRONG]:
            self.bad(window(slots=value), repr(value))

    def test_one_to_eight_sources(self):
        for count, check in ((0, self.bad), (1, self.ok), (8, self.ok), (9, self.bad)):
            check(window(slots=4, sources=[source(name="L%02d" % n) for n in range(1, count + 1)]))

    def test_source_ids_match_their_kind(self):
        for name in ("L01", "L09", "L10", "L99", "C01", "C99"):
            self.ok(window(source(name=name)))
        for kind, letter, other in (("LINUX", "L", "C"), ("CONTAINER", "C", "L")):
            for value in [letter + t for t in ("00", "1", "001", "100", "01 ", "01\n", "-1", "+1", "0\u0661", "\uff10\uff11")] + [
                    other + "01", letter.lower() + "01", " " + letter + "01", "X01", 1, None, *WRONG]:
                self.bad(window(dict(source(), kind=kind, id=value)), (kind, repr(value)))

    def test_kinds_and_collector_words(self):
        for value in near("LINUX") + near("CONTAINER") + [None, 1, "HOST", *WRONG]:
            self.bad(window(dict(source(), kind=value)), repr(value))
        for value in near("UP") + near("DOWN") + [None, 1, "ON", *WRONG]:
            self.bad(with_sample(collector=value), repr(value))

    def test_a_repeated_source_is_refused_and_equal_numbers_of_two_kinds_are_not(self):
        self.bad(window(source(), source()))
        self.bad(window(source(), source(name="C01"), source("9 9 9 9")))
        self.ok(window(source(), source(name="C01")))

    def test_readings_at_and_past_their_bounds(self):
        for field, high in (("cpu", 100), ("counter", 4294967295)):
            for value in (0, 1, high, None):
                self.ok(with_sample(**{field: value}))
            for value in [-1, high + 1, 10 ** 400, float(high), *WRONG]:
                self.bad(with_sample(**{field: value}), (field, repr(value)[:20]))

    def test_a_working_collector_may_miss_either_reading_and_a_stopped_one_has_none(self):
        for cpu, counter in itertools.product((None, 0, 7), repeat=2):
            self.ok(with_sample(collector="UP", cpu=cpu, counter=counter))
            check = self.ok if cpu is None and counter is None else self.bad
            check(with_sample(collector="DOWN", cpu=cpu, counter=counter))

    def test_one_bad_sample_anywhere_refuses_the_document(self):
        for name, position in itertools.product(range(3), range(4)):
            value = window(source(), source(name="C01"), source(name="L02"))
            value["sources"][name]["samples"][position]["cpu"] = 101
            self.bad(value, (name, position))
        self.assertEqual(run_cli(encode(value)), (2, INVALID, b""))

    def test_containers_of_the_wrong_kind(self):
        for value in [None, 1, *WRONG]:
            self.bad(value)
            self.bad(window(sources=value, slots=4))
            self.bad(window(sources=[value], slots=4))
            self.bad(window(sources=[dict(source(), samples=value)]))
            self.bad(window(dict(source(), samples=samples("1 1 1") + [value]), slots=4))

    def test_missing_extra_and_misspelled_fields_at_every_level(self):
        for place in (lambda d: d, lambda d: d["sources"][0], lambda d: d["sources"][0]["samples"][2]):
            for field in list(place(window())):
                value = copy.deepcopy(window())
                kept = place(value).pop(field)
                self.bad(value, field)
                place(value)[field.upper()] = kept
                self.bad(value, field)
            value = copy.deepcopy(window())
            place(value)["note"] = 1
            self.bad(value)


if __name__ == "__main__":
    unittest.main()
