# Offline checks

Use Python 3.11 or later. Run `python3 probe.py test` or `py -3 probe.py test` on Windows. The tests run without model credentials and do not submit tasks.

- Compare all 24 worked examples with expected results.
- Check first-response counting, missing cases, distinct task IDs, boundary conditions and paired comparisons.
- Test agreement and changes after feedback across 4,096 binary ballot combinations, 360 majority cases and 729 combinations of service labels.
- Exercise the seven supported plan formats and simulated transport, including invalid replies, interruptions, budget checks and retries.
- Check example exports and the warehouse comparison.

The Linux checks cover Python 3.12 and 3.13. A Windows launcher and automation configuration are included. Native Windows and live model evaluation remain unverified. Software tests measure the scoring behavior on known examples. They do not establish a model's suitability for a particular workflow.
