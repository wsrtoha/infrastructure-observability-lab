# Infrastructure observability lab

Host L01 used no CPU for six minutes. Container C01 ended the same six minutes with four samples between 92 and 97 percent, after a minute in which its collector was down. A dashboard that averages the two, or draws the lost minute as zero, can hide both facts. This offline Python lab reads such a window and reports what the samples support, how much of the window was observed and where the counters cannot be compared.

Version 0.2.0. Every source, sample and threshold is invented. The program reads one JSON document and prints one line. It observes no live system and changes nothing.

## Quick start

Python 3.11 to 3.13, no packages to install. From the repository root in a POSIX shell or `cmd` (on Windows, use `python` if `python3` is not found):

```
python3 -B observe.py < examples/quiet-host-busy-container.json
```

Output, exit code 1:

```
{"decision":"PRESSURE","sources":[{"delta":11,"down":1,"expected":6,"gaps":2,"high_samples":4,"id":"C01","incidents":1,"intervals":2,"kind":"CONTAINER","observed":5,"resets":1,"state":"PRESSURE","throttling":"THROTTLED"},{"delta":4,"down":0,"expected":6,"gaps":0,"high_samples":0,"id":"L01","incidents":0,"intervals":5,"kind":"LINUX","observed":6,"resets":0,"state":"IDLE","throttling":null}]}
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
| High CPU samples | 0 | 4 |
| Throttling in the last interval | n/a | THROTTLED |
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
{"decision":"INCOMPLETE","sources":[{"delta":0,"down":2,"expected":6,"gaps":3,"high_samples":0,"id":"L01","incidents":0,"intervals":2,"kind":"LINUX","observed":4,"resets":0,"state":"UNKNOWN","throttling":null}]}
```

The state is UNKNOWN and the decision INCOMPLETE. In the `outage-filled-with-zeros` scenario somebody has replaced the two missing CPU readings with zeros and carried the counter forward. The same host is then IDLE and the window CLEAR.

## What 90 percent means

For a Linux host, 100 percent means the combined capacity of all its logical CPUs. For a container, 100 percent means its configured CPU limit. A container using 450 millicores against a limit of 500 millicores reads 90 percent, regardless of host size or CPU request. These are input conventions. The program receives percentages and cannot verify the denominator. Use `null` for container CPU if the limit is absent or unknown.

## CPU states

An incident is a run of at least three samples in a row at 90 percent or more. A lower or missing sample ends the run. The first row that applies gives the state.

| State | When |
|---|---|
| PRESSURE | the window ends with such a run |
| UNKNOWN | any CPU sample is missing |
| IDLE | all CPU samples are zero |
| NORMAL | otherwise |

`incidents` counts every such run, including one that is over or still in progress. The separate `high_samples` count includes every observed value of 90 or more, even in a short run. Missing readings add nothing to either `high_samples` or `observed`.

Repeat 99, 99, 89 four times with a flat counter. Each dip ends a run. The report shows 8 high samples out of 12, zero incidents and CLEAR. The count makes frequent peaks visible without changing the three-sample rule.

`examples/recovery.json` shows a container with one incident that has recovered:

```
python3 -B observe.py < examples/recovery.json
```

Output, exit code 0:

```
{"decision":"CLEAR","sources":[{"delta":13,"down":0,"expected":6,"gaps":0,"high_samples":3,"id":"C01","incidents":1,"intervals":5,"kind":"CONTAINER","observed":6,"resets":0,"state":"NORMAL","throttling":"NO_INCREASE"}]}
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

## Container throttling

The row keeps CPU `state` and `throttling` separate. For a container, compare only the last two counter readings. An increase gives THROTTLED, equal values give NO_INCREASE and a missing value or decrease gives UNKNOWN. The Linux field is `null` because disk operations measure something else.

In the `throttled` demo, CPU holds at 60 percent of the limit. The counter grows by 5000 invented events per interval. Twelve samples span eleven intervals, so `delta` is 55000. The CPU state is NORMAL and the window decision is THROTTLED. Any increase in the last interval counts, even one event. The count gives neither the time lost nor the effect on a workload.

In the recovery example, the last two counters are both 14. Earlier growth stays in `delta`, but the last interval shows NO_INCREASE.

## Decision

| Decision | When | Exit |
|---|---|---|
| PRESSURE | any source is in state PRESSURE | 1 |
| THROTTLED | otherwise, any container shows THROTTLED in the last interval | 1 |
| INCOMPLETE | otherwise, any source is UNKNOWN or has a reset or a gap | 1 |
| CLEAR | otherwise | 0 |

Every source keeps its row, whatever the decision. A large window total alone cannot trigger THROTTLED. A rise from 4 to 9 after a reset still counts because the last pair is usable. CLEAR describes this window under these rules. It says nothing about uptime, capacity or the cause of anything.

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
| 1 | the report, with PRESSURE, THROTTLED or INCOMPLETE |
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
    validate --> cpu["cpu: high samples, runs and gaps"]
    validate --> counter["counter: changes and latest throttling"]
    cpu --> row["row: evidence for one source"]
    counter --> row
    row --> decision["decision: PRESSURE, THROTTLED, INCOMPLETE or CLEAR"]
    decision --> person["report for a reader"]
    parse -->|refused| invalid["INVALID, exit 2"]
    validate -->|refused| invalid
```

`parse`, `validate` and `analyze` in `observe.py` are pure functions.

## Demonstration

```
python3 -B demo/run_demo.py
```

Twenty scenarios run through the real command and are compared with literal expected answers. The committed output is in [demo/results/summary.md](demo/results/summary.md), and [docs/demo-guide.md](docs/demo-guide.md) explains how to reproduce it.

## Testing

```
python3 -B -W always::ResourceWarning -m unittest discover -s tests
python3 tests/privacy_scan.py
```

The suite runs 133 frozen acceptance cases through the command. The original inputs, exit codes and fields stay fixed. A separate fixture supplies the added fields for each valid report. The suite also checks all 15625 six-minute CPU windows over five values and all 4096 six-minute counter windows over four values against separate calculations. It also combines six findings on two sources in all 36 ways and in both orders. [docs/requirements-to-tests.md](docs/requirements-to-tests.md) maps each requirement to its tests.

Run `python3 tests/privacy_scan.py --self-test` on Linux, because it checks Unix permissions and named pipes. The credential gate needs `detect-secrets` 1.5.0: `python3 tests/credential_gate.py`, then the same with `--unfiltered`.

## Provenance

This is personal work with invented data. The implementation is AI-assisted: AI models wrote the code, tests and documents from a written specification, and the author directed the work. No real telemetry, host name or dashboard was used. [docs/review-history.md](docs/review-history.md) records what was checked, [docs/assumptions.md](docs/assumptions.md) explains the rules and [docs/known-limitations.md](docs/known-limitations.md) lists what the tool cannot tell you.

## License

Apache License 2.0. See `LICENSE`.
