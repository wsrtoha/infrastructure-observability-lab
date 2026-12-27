# Demonstration results

Each scenario ran the real command once. PASS means the answer matched the expected one.

## A quiet host and a busy container

Scenario `quiet-host-busy-container`: exit 1, PASS.

The host used no CPU in any of its six samples. The container ended the window with four high samples in a row. Its collector was down in the second minute, and its counter dropped once.

Decision: PRESSURE.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C01 | CONTAINER | 6 | 5 | 1 | 1 | PRESSURE | 2 | 1 | 2 | 11 | 4 | THROTTLED |
| L01 | LINUX | 6 | 6 | 0 | 0 | IDLE | 5 | 0 | 0 | 4 | 0 | n/a |

## Six measured zeros

Scenario `all-zero`: exit 0, PASS.

Every sample arrived and every one is zero. The unchanged counter gives a known delta of zero.

Decision: CLEAR.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L01 | LINUX | 6 | 6 | 0 | 0 | IDLE | 5 | 0 | 0 | 0 | 0 | n/a |

## Two CPU readings are missing

Scenario `cpu-missing`: exit 1, PASS.

The collector worked and the counter is complete, yet two CPU readings never arrived. Four zeros do not make the host idle.

Decision: INCOMPLETE.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L01 | LINUX | 6 | 4 | 0 | 0 | UNKNOWN | 5 | 0 | 0 | 0 | 0 | n/a |

## A stopped collector

Scenario `collector-outage`: exit 1, PASS.

The collector was down for two minutes. Both readings are missing there, so three pairs of counter samples cannot be compared.

Decision: INCOMPLETE.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L01 | LINUX | 6 | 4 | 2 | 0 | UNKNOWN | 2 | 0 | 3 | 0 | 0 | n/a |

## The same outage after a dashboard filled the gaps

Scenario `outage-filled-with-zeros`: exit 0, PASS.

Somebody replaced the two missing CPU readings with zeros and carried the counter forward. The program cannot know that and reports an idle host.

Decision: CLEAR.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L01 | LINUX | 6 | 6 | 0 | 0 | IDLE | 5 | 0 | 0 | 0 | 0 | n/a |

## One counter reading is missing

Scenario `counter-gap`: exit 1, PASS.

CPU coverage is complete. One missing counter reading spoils the pair before it and the pair after it.

Decision: INCOMPLETE.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L01 | LINUX | 6 | 6 | 0 | 0 | NORMAL | 3 | 0 | 2 | 3 | 0 | n/a |

## A counter that drops

Scenario `counter-reset`: exit 1, PASS.

The drop from 510 to 4 adds nothing to the delta. The next pair rises from 4 to 9, so the last interval shows throttling.

Decision: THROTTLED.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C01 | CONTAINER | 4 | 4 | 0 | 0 | NORMAL | 2 | 1 | 0 | 15 | 0 | THROTTLED |

## No usable pair of counter readings

Scenario `unknown-delta`: exit 1, PASS.

Every pair has a missing side. The delta is unknown, which is not the same as zero.

Decision: INCOMPLETE.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L01 | LINUX | 4 | 4 | 0 | 0 | NORMAL | 0 | 0 | 3 | unknown | 0 | n/a |

## Two high samples

Scenario `short-burst`: exit 0, PASS.

Two minutes at 95 percent do not make an incident. It takes three in a row.

Decision: CLEAR.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C01 | CONTAINER | 6 | 6 | 0 | 0 | NORMAL | 5 | 0 | 0 | 0 | 2 | NO_INCREASE |

## Pressure at the end of the window

Scenario `pressure`: exit 1, PASS.

The last three samples are at or above 90 percent, the first of them at exactly 90.

Decision: PRESSURE.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C01 | CONTAINER | 6 | 6 | 0 | 1 | PRESSURE | 5 | 0 | 0 | 31 | 3 | THROTTLED |

## Pressure that ended

Scenario `recovery`: exit 0, PASS.

The container had one incident and then recovered. The incident stays in the count.

Decision: CLEAR.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C01 | CONTAINER | 6 | 6 | 0 | 1 | NORMAL | 5 | 0 | 0 | 13 | 3 | NO_INCREASE |

## Two incidents in one window

Scenario `two-incidents`: exit 1, PASS.

The first run lasts four minutes and ends. The second is still in progress.

Decision: PRESSURE.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C01 | CONTAINER | 8 | 8 | 0 | 2 | PRESSURE | 7 | 0 | 0 | 0 | 7 | NO_INCREASE |

## A missing reading breaks a run

Scenario `gap-breaks-run`: exit 1, PASS.

Four high samples surround one missing reading. Nobody knows what happened in that minute, so there is no incident.

Decision: INCOMPLETE.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C01 | CONTAINER | 6 | 5 | 0 | 0 | UNKNOWN | 5 | 0 | 0 | 0 | 4 | NO_INCREASE |

## Pressure after an outage

Scenario `pressure-after-outage`: exit 1, PASS.

The outage leaves two minutes unknown. The final run is long enough without them.

Decision: PRESSURE.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L01 | LINUX | 6 | 4 | 2 | 1 | PRESSURE | 2 | 0 | 3 | 3 | 3 | n/a |

## A large counter change alone

Scenario `busy-counter`: exit 0, PASS.

The Linux disk counter rose by four billion. Disk operations say nothing about CPU throttling.

Decision: CLEAR.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L01 | LINUX | 4 | 4 | 0 | 0 | NORMAL | 3 | 0 | 0 | 4000000000 | 0 | n/a |

## Four sources with four different findings

Scenario `mixed-sources`: exit 1, PASS.

One source is under pressure, one lacks CPU readings, one had a counter reset and one is idle. Every row stays in the report.

Decision: PRESSURE.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C01 | CONTAINER | 4 | 4 | 0 | 1 | PRESSURE | 3 | 0 | 0 | 6 | 3 | THROTTLED |
| C02 | CONTAINER | 4 | 2 | 0 | 0 | UNKNOWN | 3 | 0 | 0 | 0 | 0 | NO_INCREASE |
| L01 | LINUX | 4 | 4 | 0 | 0 | NORMAL | 2 | 1 | 0 | 1 | 0 | n/a |
| L02 | LINUX | 4 | 4 | 0 | 0 | IDLE | 3 | 0 | 0 | 0 | 0 | n/a |

## A stopped collector that still reports

Scenario `outage-with-reading`: exit 2, PASS.

The last sample is marked DOWN and holds two readings. The whole document is refused.

Output: `{"error": "INVALID"}`

## Text that is not complete JSON

Scenario `malformed`: exit 2, PASS.

The document stops in the middle.

Output: `{"error": "INVALID"}`

## Eight high samples without an incident

Scenario `interrupted-highs`: exit 0, PASS.

Each dip to 89 breaks the run. Eight of twelve readings still reach 90 percent or more.

Decision: CLEAR.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L01 | LINUX | 12 | 12 | 0 | 0 | NORMAL | 11 | 0 | 0 | 0 | 8 | n/a |

## Throttling at 60 percent of the CPU limit

Scenario `throttled`: exit 1, PASS.

Eleven intervals add 5000 synthetic events each. The last interval shows throttling even though CPU use stays at 60 percent.

Decision: THROTTLED.

| Source | Kind | Expected | Observed | Down | Incidents | State | Intervals | Resets | Gaps | Delta | High samples | Throttling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C01 | CONTAINER | 12 | 12 | 0 | 0 | NORMAL | 11 | 0 | 0 | 55000 | 0 | THROTTLED |

## Totals

Scenarios: 20 PASS, 0 FAIL.

## Limits

- Every source, sample and threshold is invented. Nothing here was measured on a live system.
- CLEAR describes this window under this lab's rules. It says nothing about uptime, capacity or a cause.
- The report trusts its input. It cannot tell a measured zero from a gap that somebody filled with zero.
