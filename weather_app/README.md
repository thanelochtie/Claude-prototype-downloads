# Weather Now

A small Flask app that looks up a city and displays its current weather with an
icon. It uses Open-Meteo's geocoding and forecast APIs; no API key is required.

## Run locally

```bash
cd weather_app
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000> in your browser. The app needs an internet
connection to look up locations and weather.
