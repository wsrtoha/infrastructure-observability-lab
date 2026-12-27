# Security

## What a run can do

One run of `observe.py` reads at most 16385 bytes from standard input and writes one line to standard output. It opens no other file for data, starts no process and uses no network. It reads nothing about the machine it runs on. The rules ignore the clock and the environment. Tests check this with a Python audit hook and a review of the source.

`demo/run_demo.py` starts `observe.py` as a child process. With `--output` it also creates one new directory with two files. The parent of that directory must be one that no hostile user can change during the run.

## Untrusted input

- Input is treated as hostile text. Size and nesting are bounded before the JSON decoder runs.
- Any malformed byte, duplicate key, wrong type or value out of range rejects the whole document.
- Error messages are fixed strings. Input never reaches an error message.
- A valid report holds only source ids, integers, `null` and words from fixed lists, so it cannot carry free text.

The Python interpreter and the checkout are trusted. A changed `observe.py` or a hostile interpreter is out of scope.

## The trust boundary of a report

Validation checks the form of a document, not its truth. Anyone who can edit the file can lower a reading, fill a gap with zeros or leave out a source. Protect the samples and their history outside this program.

## Reporting a problem

Open an issue in this repository. Use invented windows like those in `examples/`. Please leave out real host names, metrics, dashboards, credentials and logs.
