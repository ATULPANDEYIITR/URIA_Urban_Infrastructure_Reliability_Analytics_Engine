# URIA delivery plan

## Definition of done

- [x] Establish a recoverable snapshot of the initial default-branch state.
- [x] Define and document the urban infrastructure reliability analytics scope.
- [x] Validate dataset structure, timestamps, asset references, and failure intervals.
- [x] Calculate asset-level and fleet-level reliability indicators with explicit formulas.
- [x] Provide a runnable CLI, sample input, and machine-readable JSON report.
- [x] Add meaningful unit, validation, and CLI tests.
- [x] Add Python 3.11–3.13 CI, package metadata, and container configuration.
- [x] Document setup, data format, formulas, assumptions, architecture, and troubleshooting.
- [x] Verify GitHub Actions lint and tests on Python 3.11, 3.12, and 3.13.
- [x] Verify a clean GitHub Actions checkout, editable package installation, and all documented CLI invocation paths.
- [x] Build a distributable wheel locally and execute the 32-test suite.
- [ ] Build and run the Docker image on a host with Docker available; the controlling runtime has no Docker CLI.
- [ ] Publish a release tag; the connected GitHub integration does not expose tag/release creation.
- [ ] Deploy/publish to a live environment; no existing hosting target or deployment credentials are configured.

## Milestones

1. **Foundation:** validated domain models, dataset loader, and reliability calculations.
2. **Delivery:** CLI, sample input, JSON report, packaging, and container entry point.
3. **Quality:** automated tests, lint rules, and multi-version GitHub Actions workflow.
4. **Operations:** documentation, changelog, environment template, and final CI/release verification.

## Scope decisions

- URIA is a local command-line analytics tool, not a real-time monitoring service or control system.
- The initial implementation uses Python's standard library at runtime; pytest and Ruff are development-only tools.
- Input timestamps must include a timezone and are normalized to UTC.
- The analysis interval is half-open: start inclusive, end exclusive.
- Unresolved outages are censored at the analysis-period end. Failure events must begin in the analysis period.
- The constant-rate exponential reliability estimate is descriptive and must not be treated as a guaranteed forecast.
- Operational hours default to continuous operation (8,760 hours/year). When configured lower, exposure and outage hours are scaled by the same operating fraction.
- A branch snapshot was created as backup-before-agent at the original main commit. It preserves the initial state, but it is not an annotated tag.
- The local runtime cannot resolve github.com for a direct fresh clone. GitHub Actions performs a clean checkout and validates installation, lint, tests, and documented CLI commands.
