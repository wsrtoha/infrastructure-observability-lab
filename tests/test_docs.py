"""Documents, diagram, examples and version agree with the code, and the workflow keeps its limits."""
import ast
import json
import re
import subprocess
import unittest
import zlib

from support import ROOT, observe, run_cli


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class Documents(unittest.TestCase):
    def test_the_readme_diagram_is_the_component_file(self):
        blocks = re.findall(r"```mermaid\n(.*?)```", read("README.md"), re.S)
        self.assertEqual(blocks, [read("architecture/components.mmd")])

    def test_the_quick_start_output_and_the_exit_codes_named_beside_it(self):
        expected = {"quiet-host-busy-container": 1, "collector-outage": 1, "recovery": 0}
        self.assertEqual({p.stem for p in (ROOT / "examples").iterdir()}, set(expected))
        for name, code in expected.items():
            got = run_cli((ROOT / "examples" / (name + ".json")).read_bytes())
            self.assertEqual((got[0], got[2]), (code, b""))
            if name == "quiet-host-busy-container":
                self.assertIn("```json\n%s```" % read("examples/%s.json" % name), read("README.md"))
                self.assertIn("Output, exit code %d:\n\n```\n%s```" % (code, got[1].decode("ascii")), read("README.md"))

    def test_the_worked_case_table_matches_the_input_and_the_report(self):
        data = (ROOT / "examples" / "quiet-host-busy-container.json").read_bytes()
        inputs = {s["id"]: s["samples"] for s in json.loads(data)["sources"]}
        rows = {r["id"]: r for r in json.loads(run_cli(data)[1])["sources"]}

        def cells(name):
            samples, row = inputs[name], rows[name]
            cpu = ["collector down" if s["collector"] == "DOWN" else str(s["cpu"]) for s in samples]
            counter = ["none" if s["counter"] is None else str(s["counter"]) for s in samples]
            return [", ".join(cpu), "%d of %d" % (row["observed"], row["expected"]), str(row["incidents"]), row["state"],
                    ", ".join(counter), "%d, %d, %d" % (row["intervals"], row["resets"], row["gaps"]), str(row["delta"])]

        labels = ("CPU by minute", "CPU samples observed", "Incidents", "State", "Counter by minute",
                  "Intervals, resets, gaps", "Delta")
        for label, host, container in zip(labels, cells("L01"), cells("C01")):
            self.assertIn("| %s | %s | %s |\n" % (label, host, container), read("README.md"))

    def test_the_results_named_beside_the_other_examples(self):
        outage, recovery = (json.loads(run_cli((ROOT / "examples" / (name + ".json")).read_bytes())[1])
                            for name in ("collector-outage", "recovery"))
        self.assertEqual((outage["decision"], outage["sources"][0]["state"]), ("INCOMPLETE", "UNKNOWN"))
        self.assertIn("The state is UNKNOWN and the decision INCOMPLETE.", read("README.md"))
        for name in ("collector-outage", "recovery"):
            code, out, _ = run_cli((ROOT / "examples" / (name + ".json")).read_bytes())
            self.assertIn("< examples/%s.json\n```\n\nOutput, exit code %d:\n\n```\n%s```" % (
                name, code, out.decode("ascii")), read("README.md"))
        self.assertEqual((recovery["decision"], recovery["sources"][0]["state"], recovery["sources"][0]["incidents"]),
                         ("CLEAR", "NORMAL", 1))
        self.assertIn("Its state is NORMAL, its incident count is 1 and the window is CLEAR.", read("README.md"))

    def test_the_readme_tables_and_rules_are_exact(self):
        for line in (
                "An incident is a run of at least three samples in a row at 90 percent or more. A lower or missing sample "
                "ends the run. The first row that applies gives the state.",
                "| PRESSURE | the window ends with such a run |", "| UNKNOWN | any CPU sample is missing |",
                "| IDLE | all CPU samples are zero |", "| NORMAL | otherwise |",
                "| either reading is missing | `gaps` | nothing |", "| the later reading is lower | `resets` | nothing |",
                "| the later reading is equal or higher | `intervals` | the difference |",
                "| PRESSURE | any source is in state PRESSURE | 1 |",
                "| THROTTLED | otherwise, any container shows THROTTLED in the last interval | 1 |",
                "| INCOMPLETE | otherwise, any source is UNKNOWN or has a reset or a gap | 1 |", "| CLEAR | otherwise | 0 |",
                "| `version` | 1 |",
                "| `slots` | %d to %d, the number of one-minute samples |" % (observe.MIN_SLOTS, observe.MAX_SLOTS),
                "| `sources` | 1 to %d objects with different ids |" % observe.MAX_SOURCES,
                "| source `id` | `L01` to `L99` for `LINUX`, `C01` to `C99` for `CONTAINER` |",
                "| source `kind` | `LINUX` or `CONTAINER` |", "| source `samples` | exactly `slots` objects, oldest first |",
                "| sample `collector` | `UP` or `DOWN` |", "| sample `cpu` | 0 to 100, or `null` |",
                "| sample `counter` | 0 to %d, or `null` |" % observe.MAX_COUNTER,
                "| 0 | the report, with CLEAR |", "| 1 | the report, with PRESSURE, THROTTLED or INCOMPLETE |",
                '| 2 | `{"error":"INVALID"}`, or `{"error":"USAGE"}` if any argument was given |',
                '| 3 | `{"error":"IO_ERROR"}` if standard input failed. If standard output failed, do not rely on any output |',
                "| 130 | interrupted by Ctrl-C. Do not rely on any output |"):
            self.assertIn("\n" + line + "\n", read("README.md"))

    def test_sentences_with_numbers_and_rules_are_exact(self):
        # The numbers were checked by hand or by another test. This keeps an edit from changing them unnoticed.
        for path, sentences in {
                "README.md": (
                    "For a container, 100 percent means its configured CPU limit.",
                    "8 high samples out of 12, zero incidents and CLEAR.",
                    "ended the same six minutes with four samples between 92 and 97 percent",
                    "The drop from 25 to 3 is a reset. Two pairs remain, 3 to 9 and 9 to 14, and they add up to 11.",
                    "has zeros in four minutes and a stopped collector in two", "`delta` is `null` when there is no usable",
                    "A `delta` of 0 means that there was at least one usable interval and none showed an increase.",
                    "With `DOWN`, both readings must be `null`.", "nesting deeper than six levels",
                    "all 15625 six-minute CPU windows over five values and all 4096 six-minute counter windows over four",
                    "six findings on two sources in all 36 ways and in both orders", "Python 3.11 to 3.13"),
                "docs/known-limitations.md": (
                    "Up to 16384 bytes, the program waits", "Byte 16385 is refused at once.", "Exit 3 or 130 is the only",
                    "counts only if the first three samples are high"),
                "docs/requirements-to-tests.md": ("Windows skips four,",)}.items():
            for sentence in sentences:
                self.assertIn(sentence, read(path))

    def test_the_readme_counts_match_the_files(self):
        self.assertEqual(len(json.loads(read("demo/scenarios.json"))), 20)
        self.assertIn("\nTwenty scenarios run", read("README.md"))
        cases = json.loads(read("tests/oracle/acceptance-oracle-v1.0.json"))["cases"]
        self.assertIn("runs %d frozen acceptance cases" % len(cases), read("README.md"))

    def test_the_examples_are_the_scenarios_of_the_same_name(self):
        inputs = {s["id"]: s["input"] for s in json.loads(read("demo/scenarios.json"))}
        for path in (ROOT / "examples").iterdir():
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), inputs[path.stem])

    def test_the_version_is_the_same_everywhere(self):
        self.assertEqual(observe.VERSION, "0.2.0")
        self.assertIn("Version 0.2.0.", read("README.md"))
        self.assertIn("version 0.2.0", read("docs/known-limitations.md"))

    def test_the_documented_limits_match_the_code(self):
        table = dict(re.findall(r"^\| ([^|]+) \| (\d+) \|$", read("docs/assumptions.md"), re.M))
        self.assertEqual(table, {"CPU percent that counts as high": str(observe.HIGH_CPU),
                                 "High samples in a row that make an incident": str(observe.RUN_LENGTH),
                                 "Sources per window": str(observe.MAX_SOURCES)})
        self.assertIn("at most %d bytes" % observe.MAX_BYTES, read("README.md"))
        self.assertIn("at most %d bytes" % (observe.MAX_BYTES + 1), read("SECURITY.md"))

    def test_the_demo_guide_lists_every_scenario_with_its_exit(self):
        listed = re.findall(r"^\| ([a-z-]+) \| [^|]+ \| (\d) \|$", read("docs/demo-guide.md"), re.M)
        scenarios = json.loads(read("demo/scenarios.json"))
        self.assertEqual(listed, [(s["id"], str(s["expect_exit"])) for s in scenarios])

    def test_relative_links_and_the_requirements_map_resolve(self):
        for path in [ROOT / "README.md", ROOT / "SECURITY.md", *(ROOT / "docs").glob("*.md")]:
            for link in re.findall(r"\]\(([^)#]+)\)", path.read_text(encoding="utf-8")):
                self.assertTrue((path.parent / link).is_file(), (path.name, link))
        defined = set()
        for path in (ROOT / "tests").glob("test_*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            defined |= {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")}
        text = read("docs/requirements-to-tests.md")
        self.assertEqual(set(re.findall(r"`(test_\w+)`", text)), defined)
        self.assertIn("%d test methods" % len(defined), text)

    def test_the_license_and_scanners_have_their_original_bytes(self):
        # A checksum that catches an accidental edit. It is no protection against a deliberate one.
        for path, expected in (("LICENSE", (11358, 2263004340)),
                               ("tests/credential_gate.py", (10734, 3849661914)),
                               ("tests/privacy_scan.py", (30111, 2507239988))):
            data = (ROOT / path).read_bytes()
            self.assertEqual((len(data), zlib.crc32(data)), expected, path)

    def test_the_scanner_scripts_are_tracked_as_executable(self):
        listed = subprocess.run(["git", "ls-files", "-s", "LICENSE", "tests/credential_gate.py", "tests/privacy_scan.py"],
                                cwd=ROOT, capture_output=True, text=True, timeout=60)
        if listed.returncode or not listed.stdout:
            self.skipTest("this copy is not a Git checkout")
        self.assertEqual([line.split()[0] for line in listed.stdout.splitlines()], ["100644", "100755", "100755"])

    def test_the_workflow_is_read_only_and_pinned(self):
        text = read(".github/workflows/ci.yml")
        self.assertIn("permissions:\n  contents: read\n", text)
        self.assertNotIn("write", re.sub(r"#.*", "", text))
        for escape in ("continue-on-error", "|| true", "|| :", "set +e"):
            self.assertNotIn(escape, text)
        # A checksum of the reviewed file. Any change to the workflow has to be made here as well.
        self.assertEqual(zlib.crc32(text.encode("utf-8")), 2837019093)
        uses = re.findall(r"uses: (\S+)", text)
        self.assertEqual(len(uses), 7)
        for action in uses:
            self.assertRegex(action, r"^actions/[a-z-]+@[0-9a-f]{40}$")
        self.assertEqual(text.count("persist-credentials: false"), text.count("actions/checkout@"))
        for line in ("python -B -W always::ResourceWarning -m unittest discover -s tests -v 2>&1 | tee unit.log",
                     'test "${PIPESTATUS[0]}" -eq 0', 'if grep -q "ResourceWarning" unit.log; then', "exit 1; fi",
                     "          name: demo-results\n", "for run in demo-results demo-repeat; do",
                     'diff -u demo/results/results.json "${{ runner.temp }}/${run}/results.json"',
                     'diff -u demo/results/summary.md "${{ runner.temp }}/${run}/summary.md"',
                     "sha256sum results.json summary.md provenance.txt > SHA256SUMS.txt",
                     "python3 tests/credential_gate.py --self-test", "python3 tests/credential_gate.py --unfiltered",
                     'for mode in "" "--unfiltered"; do', "run: python tests/privacy_scan.py --self-test",
                     "on:\n  push:\n  pull_request:\n", 'os: ubuntu-24.04\n            python-version: "3.11"',
                     'os: ubuntu-24.04\n            python-version: "3.13"',
                     'os: windows-2025\n            python-version: "3.12"', "detect-secrets==1.5.0",
                     "printf 'contact: someone%sexample.org\\n' '@' >> README.md", "if: runner.os == 'Linux'",
                     'echo "commit: ${GITHUB_SHA}"', 'echo "run: ${GITHUB_RUN_ID} attempt ${GITHUB_RUN_ATTEMPT}"',
                     'echo "python: $(python3 --version)"', 'echo "runner image: ${ImageOS:-unknown}',
                     "path: ${{ runner.temp }}/demo-results"):
            self.assertIn(line, text)


if __name__ == "__main__":
    unittest.main()
