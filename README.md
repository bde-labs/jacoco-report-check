# jacoco-report-check

A JaCoCo XML report has its own element shape, and a Cobertura checker cannot read it.

[![Checks](https://github.com/bde-labs/jacoco-report-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/jacoco-report-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

Run the sample commands below from a checkout of the project directory:

```sh
git clone https://github.com/bde-labs/jacoco-report-check.git
cd jacoco-report-check

uvx --from git+https://github.com/bde-labs/jacoco-report-check jacoco-report-check samples/clean.xml
pipx install git+https://github.com/bde-labs/jacoco-report-check
python3 -B -m jacoco_report_check samples/clean.xml
```

A valid report prints:

```text
ok
```

## What it checks

The command checks the XML and the allowed elements, attributes, ordering, counter types, and integer values of a JaCoCo Report 1.1 document. It prints one failure code when a report fails.

## Scope and non-goals

The command reads one saved report offline. It does not calculate coverage, compare counter sums, fetch a DTD, or modify the report.

## Contributing

Issues, fixtures, and pull requests are welcome. Please use the [issue tracker](https://github.com/bde-labs/jacoco-report-check/issues). Run `bash check` from a checkout.

Questions and ideas are welcome in [Discussions](https://github.com/bde-labs/jacoco-report-check/discussions). Report bugs in [Issues](https://github.com/bde-labs/jacoco-report-check/issues).
