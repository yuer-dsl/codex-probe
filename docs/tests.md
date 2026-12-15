# Offline checks

Use Python 3.11 or later. Run `python3 probe.py test` or `py -3 probe.py test` on Windows. The tests run without model credentials and do not submit tasks.

- Compare all 24 worked examples with expected results.
- Check first-response counting, missing cases, distinct task IDs, boundary conditions and paired comparisons.
- Test agreement and changes after feedback across 4,096 binary ballot combinations, 360 majority cases and 729 combinations of service labels.
- Exercise the seven supported plan formats and simulated transport, including invalid replies, interruptions, budget checks and retries.
- Keep a response that completes within one clock tick. Reject negative, non-integer and malformed durations.
- Check example exports and the warehouse comparison.

The workflow checks Python 3.11 and 3.12 on Windows and Linux. It also runs each platform's offline launcher. A separate local check covers Linux with Python 3.13. These checks do not submit live prompts. Software tests measure the scoring behavior on known examples. They do not establish a model's suitability for a particular workflow.
