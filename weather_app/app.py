import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from flask import Flask, render_template, request

app = Flask(__name__)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


class WeatherServiceError(Exception):
    pass


def fetch_json(url: str, params: dict[str, str]) -> dict[str, Any]:
    request_url = f"{url}?{urlencode(params)}"
    try:
        with urlopen(request_url, timeout=8) as response:
            data = json.load(response)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
        raise WeatherServiceError(
            "The weather service is unavailable right now. Please try again."
        ) from error

    if not isinstance(data, dict):
        raise WeatherServiceError("The weather service returned an invalid response.")
    return data


def describe_weather(code: int, is_day: bool) -> tuple[str, str]:
    descriptions = {
        0: ("Clear sky", "☀️" if is_day else "🌙"),
        1: ("Mainly clear", "🌤️" if is_day else "🌙"),
        2: ("Partly cloudy", "⛅"),
        3: ("Overcast", "☁️"),
        45: ("Fog", "🌫️"),
        48: ("Depositing rime fog", "🌫️"),
        51: ("Light drizzle", "🌦️"),
        53: ("Moderate drizzle", "🌦️"),
        55: ("Dense drizzle", "🌧️"),
        56: ("Light freezing drizzle", "🌧️"),
        57: ("Dense freezing drizzle", "🌧️"),
        61: ("Slight rain", "🌦️"),
        63: ("Moderate rain", "🌧️"),
        65: ("Heavy rain", "🌧️"),
        66: ("Light freezing rain", "🌧️"),
        67: ("Heavy freezing rain", "🌧️"),
        71: ("Slight snow", "🌨️"),
        73: ("Moderate snow", "🌨️"),
        75: ("Heavy snow", "❄️"),
        77: ("Snow grains", "🌨️"),
        80: ("Slight rain showers", "🌦️"),
        81: ("Moderate rain showers", "🌧️"),
        82: ("Violent rain showers", "🌧️"),
        85: ("Slight snow showers", "🌨️"),
        86: ("Heavy snow showers", "❄️"),
        95: ("Thunderstorm", "⛈️"),
        96: ("Thunderstorm with slight hail", "⛈️"),
        99: ("Thunderstorm with heavy hail", "⛈️"),
    }
    return descriptions.get(code, ("Weather conditions unavailable", "❔"))


def get_current_weather(city: str) -> dict[str, Any]:
    locations = fetch_json(
        GEOCODING_URL,
        {"name": city, "count": "1", "language": "en", "format": "json"},
    ).get("results")
    if not locations:
        raise ValueError(f"We couldn't find “{city}”. Check the spelling and try again.")

    location = locations[0]
    latitude = location.get("latitude")
    longitude = location.get("longitude")
    if latitude is None or longitude is None:
        raise WeatherServiceError("The location service returned incomplete information.")

    current = fetch_json(
        FORECAST_URL,
        {
            "latitude": str(latitude),
            "longitude": str(longitude),
            "current": (
                "temperature_2m,apparent_temperature,relative_humidity_2m,"
                "is_day,precipitation,wind_speed_10m,weather_code"
            ),
            "temperature_unit": "celsius",
            "wind_speed_unit": "kmh",
            "timezone": "auto",
        },
    ).get("current")
    if not isinstance(current, dict):
        raise WeatherServiceError("The weather service returned incomplete conditions.")

    try:
        description, icon = describe_weather(
            int(current["weather_code"]), bool(current["is_day"])
        )
        display_name = ", ".join(
            part
            for part in (
                location.get("name"),
                location.get("admin1"),
                location.get("country"),
            )
            if part
        )
        return {
            "city": display_name,
            "temperature": round(float(current["temperature_2m"])),
            "feels_like": round(float(current["apparent_temperature"])),
            "humidity": int(current["relative_humidity_2m"]),
            "wind_speed": round(float(current["wind_speed_10m"])),
            "description": description,
            "icon": icon,
        }
    except (KeyError, TypeError, ValueError) as error:
        raise WeatherServiceError(
            "The weather service returned incomplete conditions."
        ) from error


@app.route("/", methods=["GET", "POST"])
def index():
    city = ""
    weather = None
    error = None

    if request.method == "POST":
        city = request.form.get("city", "").strip()
        if not city:
            error = "Enter a city to see its current weather."
        elif len(city) > 100:
            error = "City names must be 100 characters or fewer."
        else:
            try:
                weather = get_current_weather(city)
            except ValueError as service_error:
                error = str(service_error)
            except WeatherServiceError as service_error:
                error = str(service_error)

    return render_template("index.html", city=city, weather=weather, error=error)


if __name__ == "__main__":
    app.run(debug=True)
