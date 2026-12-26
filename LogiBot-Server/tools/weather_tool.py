"""Weather via Open-Meteo (no API key needed)."""
import httpx

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# WMO weather interpretation codes -> short descriptions.
_WMO = {
    0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "fog", 48: "depositing rime fog", 51: "light drizzle", 53: "drizzle",
    55: "dense drizzle", 56: "light freezing drizzle", 57: "dense freezing drizzle",
    61: "slight rain", 63: "moderate rain", 65: "heavy rain",
    66: "light freezing rain", 67: "heavy freezing rain",
    71: "slight snow", 73: "moderate snow", 75: "heavy snow",
    77: "snow grains", 80: "slight rain showers", 81: "moderate rain showers",
    82: "violent rain showers", 85: "slight snow showers", 86: "heavy snow showers",
    95: "thunderstorm", 96: "thunderstorm with slight hail", 99: "thunderstorm with heavy hail",
}


def _geocode(location: str) -> dict | None:
    resp = httpx.get(
        GEOCODE_URL,
        params={"name": location, "count": 1, "language": "en", "format": "json"},
        timeout=15,
    )
    resp.raise_for_status()
    results = resp.json().get("results") or []
    return results[0] if results else None


def get_weather(location: str = "Lagos", days: int = 1) -> dict:
    """Current weather and a short daily forecast for a city."""
    try:
        place = _geocode(location)
        if not place:
            return {"error": f"Could not find location '{location}'."}

        safe_days = max(1, min(days, 7))
        resp = httpx.get(
            FORECAST_URL,
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                "timezone": "auto",
                "forecast_days": safe_days,
            },
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        current = data.get("current", {})
        daily = data.get("daily", {})

        def _desc(code):
            return _WMO.get(code, "unknown")

        forecast = []
        dates = daily.get("time", [])
        for i, d in enumerate(dates):
            forecast.append(
                {
                    "date": d,
                    "condition": _desc(daily.get("weather_code", [None])[i]),
                    "min_c": daily.get("temperature_2m_min", [None])[i],
                    "max_c": daily.get("temperature_2m_max", [None])[i],
                    "precip_chance": daily.get("precipitation_probability_max", [None])[i],
                }
            )

        return {
            "location": f"{place.get('name')}, {place.get('country', '')}".strip(", "),
            "current": {
                "temperature_c": current.get("temperature_2m"),
                "feels_like_c": current.get("apparent_temperature"),
                "humidity": current.get("relative_humidity_2m"),
                "wind_kmh": current.get("wind_speed_10m"),
                "condition": _desc(current.get("weather_code")),
            },
            "forecast": forecast,
        }
    except Exception as exc:
        return {"error": f"Weather lookup failed: {exc}"}
