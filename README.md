# Elsewhere Radio

Elsewhere Radio is a Dash web app for listening to internet radio stations from around the world.
It uses the Radio Browser API (via `pyradios`) to discover stations by country and stream working URLs.

## What The App Does

- Renders a world map with one marker per country that has available stations.
- Lets users start playback by:
  - clicking a country on the map, or
  - selecting a country from a dropdown.
- Automatically finds a working station stream for the selected country.
- Provides a fixed bottom player bar with:
  - `Play/Pause`
  - `Next station`
  - volume slider
  - station name
  - country flag
  - playback status (`Live` / `Unavailable`)
- Updates a shareable URL query string with selected country and station index.

## Stack

- Python 3.13
- [Dash](https://dash.plotly.com/)
- Plotly
- Pandas
- Requests
- Pyradios (Radio Browser API client)

## Project Structure

- `worldradio.py`: Main Dash app, layout, callbacks, stream selection logic.
- `requirements.txt`: Python dependencies.
- `assets/`: Static assets (favicon, etc.).
- `Procfile`: Process entry for deployment environments.

## Run Locally

1. Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the app:

```bash
python worldradio.py
```

4. Open:

`http://127.0.0.1:8050`

## Development Workflow

### 1) Core code path

Most changes happen in `worldradio.py`:

- `layout(...)`: page structure and UI components.
- `play_station(...)`: country selection, station fallback, stream validation.
- clientside callbacks: play/pause and volume behavior for the hidden audio element.

### 2) Typical UI changes

- Add/modify components in `layout(...)`.
- Wire new controls into callbacks using Dash `Input`/`State`/`Output`.
- Keep hidden state fields (`country-code`, `station-num`) in sync when adding new interactions.

### 3) Validate quickly

Run a syntax check before launching:

```bash
python -m py_compile worldradio.py
```

Then run the app and test:

- map click playback
- dropdown playback
- next station
- play/pause
- volume slider
- loading/unavailable states

## Notes And Gotchas

- The app needs network access at runtime to query Radio Browser hosts and station data.
- Some station URLs are dead or unstable; the callback loops until it finds a working stream.
- If port `8050` is already in use, stop the existing process or run Dash on a different port.
- Dash dev tools overlay can interfere with the player bar. Current local run disables UI overlay via:
  - `app.run(debug=True, dev_tools_ui=False)`

## Deployment

`Procfile` currently defines:

`web: gunicorn worldradio:server`

This expects dependencies installed and network access available for the API lookup on startup/runtime.
