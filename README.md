# Infrastructure observability lab

Host L01 used no CPU for six minutes. Container C01 ended the same six minutes with four samples between 92 and 97 percent, after a minute in which its collector was down. A dashboard that averages the two, or draws the lost minute as zero, can hide both facts. This offline Python lab reads such a window and reports what the samples support, how much of the window was observed and where the counters cannot be compared.

Version 0.1.0. Every source, sample and threshold is invented. The program reads one JSON document and prints one line. It observes no live system and changes nothing.

## Quick start

Python 3.11 to 3.13, no packages to install. From the repository root in a POSIX shell or `cmd` (on Windows, use `python` if `python3` is not found):

```
python3 -B observe.py < examples/quiet-host-busy-container.json
```

Output, exit code 1:

```
{"decision":"PRESSURE","sources":[{"delta":11,"down":1,"expected":6,"gaps":2,"id":"C01","incidents":1,"intervals":2,"kind":"CONTAINER","observed":5,"resets":1,"state":"PRESSURE"},{"delta":4,"down":0,"expected":6,"gaps":0,"id":"L01","incidents":0,"intervals":5,"kind":"LINUX","observed":6,"resets":0,"state":"IDLE"}]}
```

## Worked case: a quiet host and a busy container

The input holds one sample per minute for each source, oldest first:

```json
{"version": 1, "slots": 6, "sources": [
 {"id": "L01", "kind": "LINUX", "samples": [
  {"collector": "UP", "cpu": 0, "counter": 100},
  {"collector": "UP", "cpu": 0, "counter": 100},
  {"collector": "UP", "cpu": 0, "counter": 104},
  {"collector": "UP", "cpu": 0, "counter": 104},
  {"collector": "UP", "cpu": 0, "counter": 104},
  {"collector": "UP", "cpu": 0, "counter": 104}
 ]},
 {"id": "C01", "kind": "CONTAINER", "samples": [
  {"collector": "UP", "cpu": 40, "counter": 10},
  {"collector": "DOWN", "cpu": null, "counter": null},
  {"collector": "UP", "cpu": 92, "counter": 25},
  {"collector": "UP", "cpu": 95, "counter": 3},
  {"collector": "UP", "cpu": 97, "counter": 9},
  {"collector": "UP", "cpu": 96, "counter": 14}
 ]}
]}
```

| | L01, a Linux host | C01, a container |
|---|---|---|
| CPU by minute | 0, 0, 0, 0, 0, 0 | 40, collector down, 92, 95, 97, 96 |
| CPU samples observed | 6 of 6 | 5 of 6 |
| Incidents | 0 | 1 |
| State | IDLE | PRESSURE |
| Counter by minute | 100, 100, 104, 104, 104, 104 | 10, none, 25, 3, 9, 14 |
| Intervals, resets, gaps | 5, 0, 0 | 2, 1, 2 |
| Delta | 4 | 11 |

The lost minute costs C01 two pairs of counter samples, the one before it and the one after it. The drop from 25 to 3 is a reset. Two pairs remain, 3 to 9 and 9 to 14, and they add up to 11.

L01 is idle because six zeros were measured. The idle host does not soften the result for the container, and the decision is PRESSURE.

## Missing is not zero

A sample can lack a reading in two ways. The collector is DOWN and neither reading exists, or it is UP and one or both of its readings did not arrive. Either way the sample holds a `null`. The lab never turns a `null` into a number.

`examples/collector-outage.json` has zeros in four minutes and a stopped collector in two:

```
python3 -B observe.py < examples/collector-outage.json
```

Output, exit code 1:

```
{"decision":"INCOMPLETE","sources":[{"delta":0,"down":2,"expected":6,"gaps":3,"id":"L01","incidents":0,"intervals":2,"kind":"LINUX","observed":4,"resets":0,"state":"UNKNOWN"}]}
```

The state is UNKNOWN and the decision INCOMPLETE. In the `outage-filled-with-zeros` scenario somebody has replaced the two missing CPU readings with zeros and carried the counter forward. The same host is then IDLE and the window CLEAR.

## CPU states

An incident is a run of at least three samples in a row at 90 percent or more. A lower or missing sample ends the run. The first row that applies gives the state.

| State | When |
|---|---|
| PRESSURE | the window ends with such a run |
| UNKNOWN | any CPU sample is missing |
| IDLE | all CPU samples are zero |
| NORMAL | otherwise |

`incidents` counts every such run, including one that is over or still in progress. `examples/recovery.json` shows a container with one incident that has recovered:

```
python3 -B observe.py < examples/recovery.json
```

Output, exit code 0:

```
{"decision":"CLEAR","sources":[{"delta":13,"down":0,"expected":6,"gaps":0,"id":"C01","incidents":1,"intervals":5,"kind":"CONTAINER","observed":6,"resets":0,"state":"NORMAL"}]}
```

Its state is NORMAL, its incident count is 1 and the window is CLEAR.

## Counters

A cumulative counter rises or stands still until it restarts or wraps around. In this lab it stands for disk operations on a Linux source and for throttling events on a container. The two units differ, so the report never adds them together.

Each pair of neighboring samples is one of three things.

| Pair | Counted in | Added to `delta` |
|---|---|---|
| either reading is missing | `gaps` | nothing |
| the later reading is lower | `resets` | nothing |
| the later reading is equal or higher | `intervals` | the difference |

A reset may come from a restart, a replaced container or a counter that wrapped around. The samples do not say which, so the report does not guess and adds no negative or corrected amount.

`delta` is `null` when there is no usable interval. A `delta` of 0 means that there was at least one usable interval and none showed an increase.

## Decision

| Decision | When | Exit |
|---|---|---|
| PRESSURE | any source is in state PRESSURE | 1 |
| INCOMPLETE | otherwise, any source is UNKNOWN or has a reset or a gap | 1 |
| CLEAR | otherwise | 0 |

Every source keeps its row, whatever the decision. A large `delta` alone raises no alarm. CLEAR describes this window under these rules. It says nothing about uptime, capacity or the cause of anything.

## Input

One JSON object of at most 16384 bytes, with exactly these fields. All limits are inclusive.

| Field | Value |
|---|---|
| `version` | 1 |
| `slots` | 4 to 12, the number of one-minute samples |
| `sources` | 1 to 8 objects with different ids |
| source `id` | `L01` to `L99` for `LINUX`, `C01` to `C99` for `CONTAINER` |
| source `kind` | `LINUX` or `CONTAINER` |
| source `samples` | exactly `slots` objects, oldest first |
| sample `collector` | `UP` or `DOWN` |
| sample `cpu` | 0 to 100, or `null` |
| sample `counter` | 0 to 4294967295, or `null` |

Numbers must be plain integers, so `5.0` and `1e1` are refused. With `DOWN`, both readings must be `null`. A duplicate key, a byte order mark, nesting deeper than six levels or one bad sample rejects the whole document. The error message never repeats the input.

| Exit | Output |
|---|---|
| 0 | the report, with CLEAR |
| 1 | the report, with PRESSURE or INCOMPLETE |
| 2 | `{"error":"INVALID"}`, or `{"error":"USAGE"}` if any argument was given |
| 3 | `{"error":"IO_ERROR"}` if standard input failed. If standard output failed, do not rely on any output |
| 130 | interrupted by Ctrl-C. Do not rely on any output |

## Safety boundary

The lab has no probe, agent, exporter or container access, and it gives no repair advice. Nothing in the report should start an automatic action.

## Architecture

```mermaid
flowchart LR
    input["one window as JSON"] --> parse["parse: strict JSON, 16384 bytes"]
    parse --> validate["validate: fields, ids and sample counts"]
    validate --> cpu["cpu: runs at or above 90 and missing readings"]
    validate --> counter["counter: intervals, resets and gaps"]
    cpu --> row["row: evidence for one source"]
    counter --> row
    row --> decision["decision: PRESSURE, INCOMPLETE or CLEAR"]
    decision --> person["report for a reader"]
    parse -->|refused| invalid["INVALID, exit 2"]
    validate -->|refused| invalid
```

`parse`, `validate` and `analyze` in `observe.py` are pure functions.

## Demonstration

```
python3 -B demo/run_demo.py
```

Eighteen scenarios run through the real command and are compared with literal expected answers. The committed output is in [demo/results/summary.md](demo/results/summary.md), and [docs/demo-guide.md](docs/demo-guide.md) explains how to reproduce it.

## Testing

```
python3 -B -W always::ResourceWarning -m unittest discover -s tests
python3 tests/privacy_scan.py
```

The suite runs 133 frozen acceptance cases through the command. It checks all 15625 six-minute CPU windows over five values and all 4096 six-minute counter windows over four values against separate calculations. It also combines six findings on two sources in all 36 ways and in both orders. [docs/requirements-to-tests.md](docs/requirements-to-tests.md) maps each requirement to its tests.

Run `python3 tests/privacy_scan.py --self-test` on Linux, because it checks Unix permissions and named pipes. The credential gate needs `detect-secrets` 1.5.0: `python3 tests/credential_gate.py`, then the same with `--unfiltered`.

## Provenance

This is personal work with invented data. The implementation is AI-assisted: AI models wrote the code, tests and documents from a written specification, and the author directed the work. No real telemetry, host name or dashboard was used. [docs/review-history.md](docs/review-history.md) records what was checked, [docs/assumptions.md](docs/assumptions.md) explains the rules and [docs/known-limitations.md](docs/known-limitations.md) lists what the tool cannot tell you.

## License

Apache License 2.0. See `LICENSE`.
