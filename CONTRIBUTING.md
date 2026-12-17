# Contribute one observation

One useful example can be enough. No code or live model run is required.

1. Search the offline guide or run `python3 probe.py find first response`.
2. Choose an ID with the same event and counting rule. Choose NEW if an existing metric would treat two meaningfully different cases as equivalent.
3. Record what you asked, what should have happened, what the first response did, and one comparison. Retain missing responses. Label synthetic examples clearly.
4. Use the [issue form](.github/ISSUE_TEMPLATE/observation.md) or the offline page. Inspect the text before sharing it.

For an offline draft, run the following commands from the project root. Replace the example values in your own copy first.

```sh
python3 probe.py check templates/report.json
python3 probe.py issue templates/report.json draft.md
```

Use `templates/proposal.json` for a proposed measurement. Explain the business decision, observable event, eligible cases, direction of improvement and one example that should fail. Keep examples minimal and remove sensitive information. No one needs your customer records, login, raw conversation, run log, internal links or unpublished implementation.

## Submit a case

The [amount example](community/P11/amount-units) contains a report, paired tasks and illustrative scores. Use the folder pattern `community/METRIC/CASE-ID/` and keep IDs consistent. Submit JSON and Markdown only. Check the files locally with `python3 tools/check_contributions.py`.

## Maintain a metric

Document the unit, denominator, comparison and handling of missing cases. Favor a new example under an existing ID when only the business domain changes. Discuss changes to formulas and record formats before replacing existing definitions. Provide independent expected values and both a passing and a failing case.

Run `python3 probe.py test`, `python3 tools/build_guide.py` and `python3 tools/bundle.py` after updating source files. Verify the result with `python3 tools/bundle.py --check`. Contributions use the [MIT License](LICENSE).

## Keep reviews local

Place working records under an ignored private directory. Run the bundle check on a clean release tree. The public skill includes a fixed list of scripts, templates, examples and guides. Review any change to the examples before updating the fixture digest in the bundler. Never replace a bundled example with a team report.
