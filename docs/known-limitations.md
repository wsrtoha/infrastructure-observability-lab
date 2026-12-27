# Known limitations

These limits apply to version 0.2.0.

| ID | Limitation |
|---|---|
| L-1 | All data is synthetic. The thresholds have not been tested against any real host or container. |
| L-2 | CLEAR is no statement about uptime, health, capacity or cause. |
| L-3 | A gap that somebody filled with zero looks like a measured zero. A wrong reading in range is accepted as it is. |
| L-4 | A burst entirely between two samples can go unseen. |
| L-5 | An incident that was under way before the window counts only if the first three samples are high. |
| L-6 | A counter that resets and then reaches or passes its old value between two samples looks like a normal interval. |
| L-7 | `delta` covers only the usable intervals. With resets or gaps it is not the change over the whole window. |
| L-8 | No history is kept. Each run sees only the window it is given. |
| L-9 | If standard output fails partway, the reader may hold an incomplete line. The same can happen after Ctrl-C during the write. Exit 3 or 130 is the only reliable sign. |
| L-10 | Python can fail before `observe.py` starts, for example when standard input is a directory. Python then prints its own message and exit code. Ctrl-C behaves the same way while Python starts, while it compiles and loads `observe.py`, or while it shuts down. |
| L-11 | Up to 16384 bytes, the program waits until the sender closes the stream. It has no timeout. Byte 16385 is refused at once. If the output pipe is full and nobody reads it, the program waits as well. |
| L-12 | The demonstration runner trusts the parent of its output directory. Another user who can change that parent during the run could redirect the files. |
| L-13 | A killed demonstration run can leave partial output behind. Ctrl-C after the runner's final interrupt check leaves the complete output. While Python starts or shuts down, Ctrl-C can end the runner with Python's own message and exit code. |
| L-14 | Brief dips below 90 can hide frequent high CPU use from the incident rule. Check `high_samples` against `observed` even when the decision is CLEAR. |
| L-15 | The lab cannot verify the CPU limit. Synthetic throttling events say nothing about duration, performance loss or the cause of a slowdown. |
