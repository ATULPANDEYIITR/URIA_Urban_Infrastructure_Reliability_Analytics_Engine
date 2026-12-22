# Changelog

All notable project changes are documented here.

## [1.0.0] - 2026-12-22

### Added
- JSON dataset validation for infrastructure assets, analysis windows, and failure events.
- Asset-level and fleet-level availability, MTBF, MTTR, failure-rate, and exponential reliability estimates.
- Command-line reporting to standard output or an atomically replaced JSON file.
- Synthetic sample data and automated unit, validation, and CLI tests.
- Python 3.11–3.13 CI, package metadata, and a non-root Docker image definition.
- MTBF and failure rates based on operating hours; censored outages excluded from completed-repair MTTR.
