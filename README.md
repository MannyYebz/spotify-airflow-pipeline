# Spotify listening analytics

I built this project to get a clearer picture of how I listen to music. It pulls my recent Spotify activity through the Web API, combines it with my extended streaming-history export, and turns the result into a small set of charts and terminal reports.

The useful part is the history pipeline. Spotify's recently played endpoint only returns the latest 50 plays, so each run saves that snapshot and merges it into a cumulative dataset. When an extended-history export is present, those records are imported too. Duplicate events are removed by timestamp and track ID without collapsing legitimate repeat plays.

## What it shows

- Top artists and tracks from Spotify's short-term rankings
- Artists played most often in the collected history
- Listening activity by hour
- Listening time split across morning, afternoon, evening, night, and late night
- Separate outputs for the latest API snapshot and the full history collected so far

## How the data moves

```text
Spotify Web API ─┐
                 ├─> normalize ─> remove duplicate events ─> listening_history.csv
Spotify export ──┘                                      └─> charts
```

The cumulative file is a record of captured history. It should only be treated as complete after all Spotify extended-history files have been imported.

## Stack

- Python 3.13
- pandas
- Matplotlib
- Spotify Web API and OAuth 2.0
- uv

## Setup

Create an app in the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard), add `http://127.0.0.1:9090` as its redirect URI, and place the credentials in a `.env` file:

```env
SPOTIFY_CLIENT_ID=your_client_id
SPOTIFY_CLIENT_SECRET=your_client_secret
SPOTIFY_REDIRECT_URI=http://127.0.0.1:9090
```

Install the dependencies and run the pipeline:

```bash
uv sync
uv run main.py
```

The first run opens a browser for Spotify authorization. After the pipeline
finishes, the generated charts open one at a time in Matplotlib; close each window
to end the program.

## Output

`recent_history/` contains the latest 50-play snapshot and its charts. `analytics_history/` contains the cumulative CSV and charts built from every saved event.

Spotify data is accessed through the official Web API and remains subject to Spotify's developer terms.

## History schema

Stored events keep Spotify timestamps in `played_at_utc`; New York time is derived only for charts and terminal output. `track_duration_ms` is the full track length supplied by the recently played API, while `ms_played` is actual listening time supplied by extended streaming history. A source that does not provide one of those measurements leaves it null—track length is never used as a proxy for listening time.

Older CSVs are normalized when loaded. A legacy `played_at` column is migrated to the canonical timestamp field, while ambiguous `duration_min` values are preserved only in the original file and are not promoted into either duration measurement.
