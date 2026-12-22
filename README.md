# URIA: Urban Infrastructure Reliability Analytics Engine

URIA is a dependency-free Python command-line tool for calculating transparent reliability indicators across urban infrastructure assets such as bridges, water pumps, traffic signals, drainage systems, and utility equipment.

The first release accepts a validated JSON dataset and produces a machine-readable JSON report. It is an offline analytics tool. It does not collect live telemetry, control infrastructure, or replace engineering inspections and safety decisions.

## Features

- Asset-level and fleet-level availability, mean time between failures (MTBF), mean time to repair (MTTR), and failures per 1,000 operating hours.
- Constant-rate exponential reliability estimate over a configurable time horizon.
- Explicit analysis windows, commissioning and retirement dates, 24/7 operating defaults, and open-outage handling.
- Strict validation for identifiers, timestamps, criticality/severity, asset references, and overlapping outages.
- JSON output to standard output or an atomically replaced report file.
- Python 3.11–3.13 CI, a standard-library-only runtime, and a non-root Docker image.

## Requirements

- Python 3.11 or later.
- No third-party runtime packages.
- Development checks use pytest and Ruff.

## Quick start

Run directly from a source checkout:

```bash
python main.py analyze --input data/sample_dataset.json
```

Write the report to a file:

```bash
python main.py analyze --input data/sample_dataset.json --output report.json
```

Or install the package and use its console command:

```bash
python -m venv .venv
# Linux/macOS
. .venv/bin/activate
# Windows PowerShell
.venv\Scripts\Activate.ps1
python -m pip install -e .
uria analyze --input data/sample_dataset.json --output report.json
```

Run as a module after installation:

```bash
python -m uria analyze --input data/sample_dataset.json
```

## Input data format

The input is a UTF-8 JSON object. See [data/sample_dataset.json](data/sample_dataset.json) for a complete synthetic example. The schema_version must be 1.

Top-level fields:

| Field | Required | Description |
|---|---:|---|
| schema_version | Yes | Dataset format version; currently 1. |
| analysis_period | Yes | start and end ISO 8601 timestamps with timezone offsets. Start is inclusive and end is exclusive. |
| assets | Yes | Non-empty array of infrastructure assets. |
| failures | No | Array of failure events; defaults to an empty array. |
| reliability_horizon_hours | No | Positive estimate horizon; defaults to 720 hours. |

Each asset requires asset_id, name, asset_type, location, criticality (integer 1–5), and commissioned_at. retired_at is optional. annual_operating_hours is optional and defaults to 8,760; allowed values are greater than zero and at most 8,760.

Each failure requires event_id, asset_id, occurred_at, and severity (integer 1–5). restored_at may be null for an unresolved outage. cause is optional and defaults to unspecified. Failure start times must fall inside the analysis period and the asset's service life. Two outage intervals for the same asset may not overlap.

All timestamps must include a timezone, for example 2025-01-01T00:00:00Z or 2025-01-01T05:30:00+05:30. URIA normalizes timestamps to UTC. Invalid data produces a clear error and a non-zero exit status; a partial report is not written.

## Metrics and assumptions

- **Exposure hours:** time in service during the analysis period, multiplied by annual_operating_hours / 8760.
- **Downtime hours:** failure-to-restoration duration, clipped to the analysis window and service life, with the same operating-hours scaling. An unresolved outage is censored at the analysis-period end.
- **Operating hours:** exposure hours minus observed downtime hours.
- **Availability:** 1 - total downtime hours / exposure hours.
- **MTBF:** operating hours / recorded failure count.
- **MTTR:** completed repair downtime hours / completed repair count. Failures still open at the period end are censored and excluded from MTTR until repaired.
- **Failure rate:** recorded failure count / operating hours * 1000.
- **Reliability at horizon:** exp(-failure rate per operating hour * horizon hours) under a constant-rate exponential model.

MTBF and failure rate use observed operating hours. MTTR uses completed repairs only; when no repairs are completed within the observation window, MTTR is null. MTBF is null when no failures are recorded, and metrics requiring exposure are null when exposure is zero. A zero-failure reliability estimate of 1.0 describes the fitted constant-rate model for the observed sample; it is not evidence that the asset cannot fail. Results depend on data completeness and the stated observation window. The model does not adjust for age, load, weather, maintenance quality, common-cause failures, or changing hazard rates.

## Output

The report contains the normalized analysis period, horizon, fleet summary, metrics for each asset, and a methodology block. All numeric metrics are rounded to six decimal places. Output is sorted by asset ID for repeatability. Use --output - (the default) for standard output.

## Development and tests

```bash
python -m pip install -e ".[dev]"
ruff check .
pytest
```

The test suite covers data validation, date and service-life boundaries, overlapping failures, censored outages, metric calculations, and CLI output/error behavior.

## Architecture

```text
main.py                   Source-checkout entry point
src/uria/
  analytics.py            Exposure, downtime, fleet, and asset calculations
  cli.py                  Argument parsing and atomic JSON report output
  dataset.py              JSON parsing and input validation
  errors.py               Domain validation exception
  models.py               Immutable domain data models
  __main__.py              python -m uria entry point
data/
  sample_dataset.json     Synthetic demonstration dataset
tests/                    Unit, validation, and CLI tests
.github/workflows/ci.yml  Python 3.11–3.13 lint and test matrix
```

## Container use

Build and run the sample analysis:

```bash
docker build -t uria:local .
docker run --rm uria:local
```

Mount your input directory and write the report to a mounted output directory:

```bash
docker run --rm \
  -v "$PWD/data:/data:ro" \
  -v "$PWD/reports:/reports" \
  uria:local analyze --input /data/sample_dataset.json --output /reports/report.json
```

The image runs as a non-root user. Create the host report directory first and ensure it is writable by the container's configured user (UID 10001).

## Configuration

URIA does not need environment variables, API keys, database credentials, or a network connection. Dataset parameters are supplied in the JSON file. .env.example records that no environment variables are required.

## Troubleshooting

- **schema_version must be 1:** set the top-level version to 1.
- **Timezone validation errors:** add Z or an explicit UTC offset to every timestamp.
- **Unknown asset reference:** ensure every failure's asset_id matches an asset entry.
- **Failure outside the analysis period:** keep each occurred_at within [analysis_period.start, analysis_period.end).
- **Overlapping failure intervals:** correct duplicate or overlapping outage records for the same asset.
- **Cannot write report:** check that the destination directory exists and is writable.
- **Null reliability indicators:** verify that the asset has positive exposure in the selected analysis window.

## Deployment and operational limits

URIA is packaged as a CLI and can run from a Python environment or the supplied Docker image. No cloud service, web server, database, or infrastructure-control integration is configured or required. Production use should establish data ownership, timestamp conventions, asset identity governance, independent validation of source records, and engineering review of thresholds before operational decisions are based on outputs.

## License

No license is declared by this repository. Do not assume the project is licensed for redistribution or commercial reuse until its owner selects and adds a license.
