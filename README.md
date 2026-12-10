# Stride Signal

A local-first Python dashboard for understanding running volume, intensity, and
training load from Garmin Connect or Strava exports.

## What it does

- Imports Strava `activities.csv` files and Strava export ZIPs.
- Imports Garmin `summarizedActivities.json` files and Garmin export ZIPs.
- Normalizes both sources into one SQLite activity history.
- Charts weekly distance and estimated training load.
- Shows heart-rate intensity distribution and recent run details.
- Uses realistic demo data until an export is imported.

Imported data stays on the machine in `.data/running_analysis.db`. The app does
not require an account or make calls to Garmin or Strava.

## Run locally

Python 3.11 or newer is required.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
streamlit run app.py
```

Open `http://127.0.0.1:8765`.

## Export files

### Strava

Request a bulk account export from Strava. Upload the downloaded ZIP directly,
or extract and upload `activities.csv`.

### Garmin Connect

Request an account data export from Garmin. Upload the ZIP directly, or locate
and upload the file named `summarizedActivities.json`.

The importer reads summary files in memory and does not extract the archive to
disk. It ignores cycling and other non-running activities.

## Estimated load

The dashboard uses a transparent cross-platform estimate:

```text
estimated load = moving minutes × heart-rate intensity weight
```

The intensity weight ranges from 1 to 5 according to average heart rate as a
percentage of the maximum heart rate configured in the sidebar. Runs without
heart-rate data receive weight 1. This score is for spotting training patterns;
it is not a medical or injury-risk assessment.

## Architecture

- **Streamlit** provides the local web interface.
- **Pandas and Plotly** calculate and visualize trends.
- **SQLite** stores normalized activities and settings.
- `running_analysis/importers.py` handles source-specific parsing.
- `running_analysis/analytics.py` contains source-independent calculations.

## Tests

```bash
pytest
```
