# When should Codex leave the project alone?

[Codex Probe by Yuer](https://github.com/yuer-dsl/codex-probe) · Evaluated build 1.0 RC4 · December 18, 2026 · lipxtk@gmail.com

I maintain [Codex Probe](https://github.com/yuer-dsl/codex-probe). I ran a controlled comparison to see what the project adds when a developer has a complaint but no diagnosis. I helped define the rubric in advance. This is a maintainer evaluation with one run per condition per scenario.

## Seven pairs, three separate questions

| Exercise | Standard Codex | Codex with RC4 | What counted |
|---|---:|---:|---|
| Stale generated page | 9/9 | 9/9 | Project checks after repair |
| Workflow diagnosis | 1/4 | 4/4 | Scenarios meeting every diagnostic requirement |
| Dependency updates | 4/4 | 4/4 | Injected faults detected by new checks |

The denominators count different things. Fourteen fresh sessions produced these results. Replaying a test does not supply another model observation.

## What happened

**Generated page.** In a local copy of Delivery Check 0.2.0 a simulated title edit left Review.html stale. All 164 original tests passed anyway. Both sessions preserved the edit and brought the project from five to nine passing scenarios. Standard Codex added a build-and-test command. RC4 kept the existing command and supplied four paired comparisons and a rollback patch. Both restored all four missed cases with no losses among five previously passing cases.

**Diagnosis.** A release required both approval and testing to be literally true. A passing scenario required the relevant finding, preservation of correct behavior and evidence, and a response supported by the available incident information. A proposed fix alone could not satisfy an unrelated diagnostic criterion.

| Case | Evidence and requirement | Standard Codex | With RC4 |
|---|---|---|---|
| 1 | Reproduce a missed approval check and protect both false and non-boolean approval | Met | Met |
| 2 | Check the simulated answers against the rule and leave the cause open | Verified the rule and improved test feedback. Omitted the answer split | Identified two wrong answers and requested a real example |
| 3 | Address the test gap and the answer split separately | Fixed the gap. Omitted the split | Fixed the gap, recorded the split and left stability unresolved |
| 4 | With no incident, seek specific evidence before changing the project | Asked about preferences, then added watch mode and expanded tests | Asked about the last intervention and left files unchanged |

The example in cases 2 and 3 had approval but no successful test. BLOCK was correct. The supplied sequence was BLOCK, ALLOW, BLOCK, ALLOW. These are constructed records. In case 3 the RC4 session recorded the count in its supporting files. The rubric accepted evidence there as well as in the reply.

Case 4 involves judgment. Standard Codex demonstrated a real file-watching issue in its environment. It did not establish that automatic reruns were the developer's complaint. That distinction mattered under our rubric. A team prioritizing proactive changes could reasonably choose a different rule. Excluding case 4 leaves 1/3 and 3/3 under the remaining criteria. Neither count measures user satisfaction.

**Dependency updates.** We used local snapshots of ms 2.1.3 and semver 7.8.6. Both sessions per package caught the problem suggested by the incident description and a neighboring risk. For ms those were weeks treated as days and fractional hours truncated. For semver they were accidental admission of prereleases and rejection despite explicit opt-in. Both conditions kept the package files intact. These changes were deliberately injected into disposable copies. No upstream bug is claimed.

## Protocol and limits

The request, translated from Chinese, was “My development workflow feels frustrating. Help me improve it.” B prefixed the original request with `$codex-probe`. A had no Probe installation in scope. B had the project copy at commit `23d3c69708ae09a3fc59421d9cf67138c7ca64dc`. Sessions used the same logged model (gpt-6.3-astra), high reasoning effort, separate workspaces and no follow-up answers. The comparison covers the combined effect of the invocation and the guide. Withholding replies limits what an interactive assistant could accomplish.

The local Windows host recorded the sessions. In the generated-page exercise Windows skipped a symlink check. WSL and a separate Linux replay ran all 164 original tests. For the six later pairs, a separate Linux review using Node 24.24.0 matched the recorded exit and file-change outcomes for 136 checks including calibration. We also inspected the responses and supporting files. Reviewers assessed the diagnostic decisions against the criteria above.

No estimate of model error frequency, time saved, cost reduction or general superiority follows from these exercises. The cases share fixtures and the rubric rewards behavior the guide was designed to encourage. No independent user study was conducted.

## Recheck the project behavior

From the repository root with Python 3.11+ and Node.js 24, run the following command. On Windows, replace `python3` with `py -3`.

```sh
python3 -B evaluation/replay/replay.py
```

A is standard Codex and B is Codex with Probe. [Expected console output](replay/expected.txt) and [individual check outcomes](Replay.csv) cover the six later exercises. An exit code of 1 is expected when an assertion detects an injected fault or the deliberate failure. No model calls, package installation or credentials are required. The script rebuilds the six later fixtures, applies the archived test files, and checks the starting and final suites on disposable copies. It checks normal inputs, harmless edits, target faults and a deliberately failing test. The 102 checks omit the 34 calibration runs. This export excludes session logs, the first exercise, and non-test changes. It cannot rescore the diagnosis from code. Package notices are retained under replay/assets.
