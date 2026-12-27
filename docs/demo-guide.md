# Demonstration guide

## Run it

From the repository root:

```
python3 -B demo/run_demo.py
python3 -B demo/run_demo.py --output demo-results
```

The second form also writes `results.json` and `summary.md` into a new directory. That path must not exist, contain `..` or pass through a symbolic link. Compare the files with the committed copies:

```
diff -u demo/results/results.json demo-results/results.json
diff -u demo/results/summary.md demo-results/summary.md
```

## Scenarios

| Scenario | What it shows | Exit |
|---|---|---|
| quiet-host-busy-container | two kinds of source, one outage, one reset and pressure | 1 |
| all-zero | six measured zeros are IDLE | 0 |
| cpu-missing | missing CPU readings are not zeros | 1 |
| collector-outage | a stopped collector leaves this host's state unknown | 1 |
| outage-filled-with-zeros | the same outage hidden by zeros, which the program cannot detect | 0 |
| counter-gap | one missing counter reading spoils two pairs | 1 |
| counter-reset | a falling pair adds nothing to the delta | 1 |
| unknown-delta | no usable pair, so the delta is unknown | 1 |
| short-burst | two high samples are no incident | 0 |
| pressure | three high samples at the end, the first at exactly 90 | 1 |
| recovery | an incident that is over stays in the count | 0 |
| two-incidents | two runs in one window | 1 |
| gap-breaks-run | a missing reading breaks a run | 1 |
| pressure-after-outage | an earlier outage does not hide pressure | 1 |
| busy-counter | disk activity alone raises no CPU alarm | 0 |
| mixed-sources | four findings side by side, all rows kept | 1 |
| outage-with-reading | a stopped collector cannot report a value | 2 |
| malformed | text that stops in the middle | 2 |
| interrupted-highs | eight high readings with no three in a row | 0 |
| throttled | a rising container counter at 60 percent CPU | 1 |

Inputs, explanations and expected answers are literal values in `demo/scenarios.json`. The runner never works out an expected answer.

## Read the result

PASS means that the exit code, the output bytes and the empty standard error all matched. Exit 1 or 2 from a scenario can therefore be a PASS. The runner itself exits 0 when every scenario passes and 1 when any fails.

If a write fails, or you press Ctrl-C while it writes, the runner removes the files it created. It leaves the directory in place when something else has written there. When several runs use the same new directory, the first to create it wins and the others exit 2. A killed run cannot clean up. Choose a parent directory that other users cannot change.
