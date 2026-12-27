# Rules and assumptions

The thresholds are invented for this lab. They come from no product, standard or service agreement, and they suit no real host in particular.

| Limit | Value |
|---|---|
| CPU percent that counts as high | 90 |
| High samples in a row that make an incident | 3 |
| Sources per window | 8 |

## Assumptions about the window

- Samples are one minute apart and all sources cover the same minutes.
- Percentages use total logical CPU capacity for a host and the configured CPU limit for a container. Without a known limit the container CPU reading is missing.
- A reading belongs to its minute. The program cannot see a delayed or repeated sample.
- `collector` tells the truth about the collector. A collector that is UP and sends stale values looks healthy.
- Sources are independent. The input does not say which container runs on which host.

## Why a missing sample breaks a run

Two high samples, a gap and two more high samples may be one incident of five minutes or two short bursts. Counting them as one would claim something about the lost minute. The run starts again after the gap, and `observed` shows that coverage was incomplete.

## Why pressure outranks missing samples

Three high samples at the end of the window are evidence on their own. A gap earlier in the window cannot undo them. The gap stays visible in `observed`, and in `down` if the collector was stopped.

## Why recovery keeps its incident

A window that ends well can still contain an incident. PRESSURE describes only the end of the window, while `incidents` counts over all of it.

## Why a reset is not repaired

Some tools treat a lower counter as a restart from zero and add the new value. That is a guess about the cause, and it can be wrong, for example when the counter wrapped around. The lab drops the pair and counts it instead.

## Why the CPU state ignores the counter

The two readings answer different questions. A host with a broken counter can still be idle, and a missing counter says nothing about CPU pressure. The decision brings them together, and the row keeps them apart.
