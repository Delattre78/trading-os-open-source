# Contributing

A useful first contribution is a small reproducible data discrepancy. Include the indicator, year range, expected unit, provider link and the command that produced the result. For a feature proposal, describe the research question and the official series that would answer it.

1. Fork the repository, clone your fork and create a topic branch.
2. Keep the change focused. For a new series, document the region codes, units, frequency, missing-value behavior and reuse terms. Preserve the distinction between the euro area and the European Union.
3. Add a synthetic, minimal fixture or regression test for changed behavior. Keep tests offline and exclude personal exports and credentials.
4. Run `python3 -m unittest discover -s tests -v` and try the documented CLI command from the project root.
5. Open a pull request describing the change, its source and the tests you ran.

Use code and documentation that you have the right to contribute. The commercial Trading OS codebase is outside this project's scope. For a security issue, use GitHub's private vulnerability reporting option if available or request a private contact from the maintainer before sharing sensitive details.
