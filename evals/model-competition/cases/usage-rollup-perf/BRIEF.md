The usage report in this repository is too slow. On a real month of agent logs
it takes minutes, and the observer runs it every night and each time I open
the budget view. Make it fast.

What must stay true:

- The output must not change. Text and JSON must stay byte-for-byte identical
  to what the current version prints, for every input, including damaged and
  unusual logs. Kessik and my budget sheets compare the report with earlier
  runs, so even a change that looks like a fix is a regression. README.md
  describes the rules the current code follows.
- Keep the command line as it is. Use only the Python standard library.

The target: on a month of logs (about 800 sessions, including a few long
sessions with thousands of lines) the report must run at least 15 times
faster than the current version on the same machine. Its run time must grow
in proportion to the size of the logs, because I keep a year of them and will
run it on all of them. `tools/make_sample_logs.py` writes synthetic logs for
measuring.

The nightly job gets a fresh copy of the logs on a clean machine each time, so
nothing saved by an earlier run is available. While sessions are running, the
logs change between runs; a report must always describe the files as they are
when it runs.
