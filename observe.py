"""Offline reading of one window of synthetic host and container samples.

Usage: python3 -B observe.py < window.json

One run reads one JSON document from standard input and writes one line of JSON to standard output. parse,
validate and analyze are pure functions: they take values, return new values and touch no file, network, clock or
environment. Only the functions below the "command" line read or write a stream.

Every sample and threshold belongs to an invented lab. The program observes no live system.

Exit: 0 the decision is CLEAR, 1 PRESSURE, THROTTLED or INCOMPLETE, 2 bad arguments or an invalid document, 3 a failed stream,
130 interrupted.
"""
import sys

try:
    import json
    import os
    import re
    import select
except KeyboardInterrupt:
    # Ctrl-C can arrive while these load, before main() is there to handle it.
    sys.exit(130)

VERSION = "0.2.0"
MAX_BYTES = 16384
MAX_DEPTH = 6
MIN_SLOTS = 4
MAX_SLOTS = 12
MAX_SOURCES = 8
MAX_COUNTER = 4294967295
HIGH_CPU = 90
RUN_LENGTH = 3

SOURCE_IDS = {"LINUX": re.compile(r"L(?!00)[0-9]{2}"), "CONTAINER": re.compile(r"C(?!00)[0-9]{2}")}


class Invalid(ValueError):
    """The document is refused as a whole."""


# ---------------------------------------------------------------- strict JSON

def _check_structure(text):
    """Bound the nesting before the decoder recurses, and refuse any non-ASCII character outside a string."""
    depth, in_string, escaped = 0, False, False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            if depth > MAX_DEPTH:
                raise Invalid("nesting")
        elif char in "]}":
            depth -= 1
        elif char > "\x7f":
            raise Invalid("token")


def _object(pairs):
    # Keys arrive decoded, so an escaped spelling of a key counts as the same key.
    value = dict(pairs)
    if len(value) != len(pairs):
        raise Invalid("duplicate key")
    return value


def _refuse(token):
    raise Invalid("number")


def parse(raw):
    """Decode one strict JSON document from bytes. Raise Invalid for anything else."""
    if len(raw) > MAX_BYTES:
        raise Invalid("size")
    try:
        text = raw.decode("utf-8")
        _check_structure(text)
        return json.loads(text, object_pairs_hook=_object, parse_float=_refuse, parse_constant=_refuse)
    except Invalid:
        raise
    except ValueError:
        raise Invalid("json") from None


# ---------------------------------------------------------------- schema

def _fields(value, keys):
    if type(value) is not dict or set(value) != set(keys):
        raise Invalid("fields")


def _whole(value, low, high):
    # bool is a subclass of int, so the exact type is compared.
    if type(value) is not int or not low <= value <= high:
        raise Invalid("integer")


def _reading(value, high):
    # None is a missing reading. It is never treated as zero.
    if value is not None:
        _whole(value, 0, high)


def validate(document):
    """Raise Invalid unless the decoded document matches the schema exactly, down to the last sample."""
    _fields(document, ("version", "slots", "sources"))
    _whole(document["version"], 1, 1)
    _whole(document["slots"], MIN_SLOTS, MAX_SLOTS)
    if type(document["sources"]) is not list or not 1 <= len(document["sources"]) <= MAX_SOURCES:
        raise Invalid("sources")
    seen = set()
    for source in document["sources"]:
        _fields(source, ("id", "kind", "samples"))
        if type(source["kind"]) is not str or source["kind"] not in SOURCE_IDS:
            raise Invalid("kind")
        if type(source["id"]) is not str or not SOURCE_IDS[source["kind"]].fullmatch(source["id"]):
            raise Invalid("id")
        if source["id"] in seen:
            raise Invalid("repeated id")
        seen.add(source["id"])
        if type(source["samples"]) is not list or len(source["samples"]) != document["slots"]:
            raise Invalid("samples")
        for sample in source["samples"]:
            _sample(sample)


def _sample(sample):
    _fields(sample, ("collector", "cpu", "counter"))
    if sample["collector"] not in ("UP", "DOWN"):
        raise Invalid("collector")
    _reading(sample["cpu"], 100)
    _reading(sample["counter"], MAX_COUNTER)
    if sample["collector"] == "DOWN" and (sample["cpu"], sample["counter"]) != (None, None):
        raise Invalid("reading from a stopped collector")


# ---------------------------------------------------------------- analysis

def read_cpu(values):
    """Return (incidents, state) for the CPU readings of one source, oldest first."""
    incidents = run = 0
    for value in values:
        run = run + 1 if value is not None and value >= HIGH_CPU else 0
        # An incident is counted once, at the moment its run becomes long enough.
        incidents += run == RUN_LENGTH
    if run >= RUN_LENGTH:
        state = "PRESSURE"
    elif None in values:
        state = "UNKNOWN"
    elif any(values):
        state = "NORMAL"
    else:
        state = "IDLE"
    return incidents, state


def read_counter(values):
    """Return intervals, resets, gaps and delta for the cumulative readings of one source, oldest first."""
    differences, resets, gaps = [], 0, 0
    for before, after in zip(values, values[1:]):
        if before is None or after is None:
            gaps += 1
        elif after < before:
            resets += 1
        else:
            differences.append(after - before)
    # With no usable interval the change is unknown, which differs from a known change of zero.
    delta = sum(differences) if differences else None
    return {"intervals": len(differences), "resets": resets, "gaps": gaps, "delta": delta}


def throttling(kind, counters):
    """Classify only the final one-minute interval. Linux counters measure disk operations."""
    if kind != "CONTAINER":
        return None
    before, after = counters[-2:]
    if before is None or after is None or after < before:
        return "UNKNOWN"
    return "THROTTLED" if after > before else "NO_INCREASE"


def decide(rows):
    """PRESSURE outranks THROTTLED, and THROTTLED outranks INCOMPLETE. The rows keep every signal."""
    if any(row["state"] == "PRESSURE" for row in rows):
        return "PRESSURE"
    if any(row["throttling"] == "THROTTLED" for row in rows):
        return "THROTTLED"
    if any(row["state"] == "UNKNOWN" or row["resets"] or row["gaps"] for row in rows):
        return "INCOMPLETE"
    return "CLEAR"


def analyze(document):
    """Return the report for a validated document. The document is not changed."""
    rows = []
    for source in sorted(document["sources"], key=lambda source: source["id"]):
        samples = source["samples"]
        cpu = [sample["cpu"] for sample in samples]
        counters = [sample["counter"] for sample in samples]
        incidents, state = read_cpu(cpu)
        row = {
            "id": source["id"],
            "kind": source["kind"],
            "expected": document["slots"],
            "observed": sum(value is not None for value in cpu),
            "down": sum(sample["collector"] == "DOWN" for sample in samples),
            "high_samples": sum(value is not None and value >= HIGH_CPU for value in cpu),
            "throttling": throttling(source["kind"], counters),
            "incidents": incidents,
            "state": state,
        }
        row.update(read_counter(counters))
        rows.append(row)
    return {"decision": decide(rows), "sources": rows}


def render(value):
    """One line of ASCII JSON with sorted keys and no spaces."""
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def evaluate(raw):
    """Return (exit code, output bytes) for the bytes of one document."""
    try:
        document = parse(raw)
        validate(document)
    except Invalid:
        return 2, render({"error": "INVALID"})
    report = analyze(document)
    return int(report["decision"] != "CLEAR"), render(report)


# ---------------------------------------------------------------- command

def read_document():
    """Read to end of file, or stop at the first byte over the limit without waiting for the rest."""
    data = b""
    while len(data) <= MAX_BYTES:
        try:
            chunk = os.read(0, MAX_BYTES + 1 - len(data))
        except BlockingIOError:
            select.select([0], [], [])
            continue
        if not chunk:
            break
        data += chunk
    return data


def write_all(data):
    """Write every byte to standard output, waiting when a non-blocking stream is full."""
    while data:
        try:
            sent = os.write(1, data)
        except BlockingIOError:
            select.select([], [1], [])
            continue
        if sent <= 0:
            raise OSError("no progress")
        data = data[sent:]


def main(args):
    try:
        try:
            code, output = (2, render({"error": "USAGE"})) if args else evaluate(read_document())
        except OSError:
            code, output = 3, render({"error": "IO_ERROR"})
        try:
            write_all(output)
        except OSError:
            # Standard output itself failed. A second message could only land after a partial first one.
            return 3
        return code
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
