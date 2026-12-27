"""Shared helpers: the module under test, small document builders and a runner for the real command."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OBSERVE = ROOT / "observe.py"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


observe = load("observe_under_test", OBSERVE)
INVALID = b'{"error":"INVALID"}\n'
USAGE = b'{"error":"USAGE"}\n'
IO_ERROR = b'{"error":"IO_ERROR"}\n'


def samples(cpu, counter=None):
    """Samples from text with one token per minute: a number, - for a missing reading, x for a stopped collector."""
    cpu = cpu.split()
    counter = counter.split() if counter else ["x" if token == "x" else "0" for token in cpu]
    assert len(cpu) == len(counter) and [t == "x" for t in cpu] == [t == "x" for t in counter]
    return [{"collector": "DOWN" if a == "x" else "UP", "cpu": None if a in "-x" else int(a),
             "counter": None if b in "-x" else int(b)} for a, b in zip(cpu, counter)]


def source(cpu="0 5 9 3", counter=None, name="L01"):
    return {"id": name, "kind": {"L": "LINUX", "C": "CONTAINER"}[name[0]], "samples": samples(cpu, counter)}


def window(*sources, **changes):
    """A valid window. Without arguments it holds one Linux source with four complete samples."""
    sources = list(sources) or [source()]
    value = {"version": 1, "slots": len(sources[0]["samples"]), "sources": sources}
    value.update(changes)
    return value


def encode(value):
    return json.dumps(value).encode("utf-8")


def report(value):
    """The report for a window that must be valid."""
    observe.validate(value)
    return observe.analyze(value)


def row(cpu="0 5 9 3", counter=None):
    """The report row of one source with these readings."""
    return report(window(source(cpu, counter)))["sources"][0]


def run_cli(data=b"", args=(), **options):
    proc = subprocess.run([sys.executable, "-B", str(OBSERVE), *args], input=data, capture_output=True, timeout=60,
                          **options)
    return proc.returncode, proc.stdout, proc.stderr
