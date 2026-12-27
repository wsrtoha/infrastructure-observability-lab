# Review history

## v0.2.0 report changes

A second AI provider wrote this version. In v0.1.0 a rising throttling counter never affected the decision. Now a rise between the last two samples of a container gives the decision THROTTLED, unless a source is under PRESSURE. Each row also counts its high CPU samples. The `counter-reset` demonstration changed from INCOMPLETE to THROTTLED for this reason.

The AI that built v0.1.0 reviewed the change with a separate model of the new fields and the decision and found no mismatch on 80,000 random windows.

The input stays at version 1. The acceptance cases retain their original bytes. The tests combine their expected rows with the new fields in `tests/oracle/report-fields-v0.2.json` and compare the full serialized responses. New scenarios cover the changes in behavior.

## v0.1.0 author checks

These are checks by the author side. None is a second-party review.

- The 133 frozen acceptance cases matched on the first run of the program.
- A separate AI agent with a fresh context audited the candidate. It wrote its own model of the rules and compared 60,000 random windows on each of three Python versions without a mismatch. It reported no functional defect. It did find nine wrong or imprecise statements in the documents and gaps in the documentation tests. The statements were corrected and the tests extended.
- A mutation spot-check ran 59 deliberate faults before those corrections. The tests caught 58. The other one removed a redundant type check, which has since been dropped from the program.

On Linux, the tests ran on Python 3.11, 3.12 and 3.13 as root, and on 3.13 as an unprivileged user without network. One test is skipped in the unprivileged run, because that copy is not a Git checkout.

## Scope of this record

These results cover the implementation at handoff. For hosted Linux and Windows results, see the Actions run for the commit you are reviewing.
