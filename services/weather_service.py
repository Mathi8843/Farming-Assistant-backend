"""
Agricultural Weather Service
Uses Open-Meteo (free, no API key needed) for:
  - Geocoding:    https://geocoding-api.open-meteo.com
  - Forecast:     https://api.open-meteo.com
  - Air Quality:  https://air-quality-api.open-meteo.com  (optional)

Returns rich daily + hourly data and evaluates weather alerts for farmers.
"""

import requests
from typing import Optional, List, Dict, Any

# ── Open-Meteo URLs ──────────────────────────────────────────────────────────
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# ── WMO weather code categories ──────────────────────────────────────────────
WMO_LABELS = {
    0:  "Clear Sky",
    1:  "Mainly Clear", 2: "Partly Cloudy", 3: "Overcast",
    45: "Fog", 48: "Icy Fog",
    51: "Light Drizzle", 53: "Moderate Drizzle", 55: "Dense Drizzle",
    61: "Slight Rain", 63: "Moderate Rain", 65: "Heavy Rain",
    71: "Slight Snow", 73: "Moderate Snow", 75: "Heavy Snow", 77: "Snow Grains",
    80: "Slight Showers", 81: "Moderate Showers", 82: "Violent Showers",
    85: "Slight Snow Showers", 86: "Heavy Snow Showers",
    95: "Thunderstorm", 96: "Thunderstorm + Hail", 99: "Thunderstorm + Heavy Hail",
}

def _wmo_label(code: int) -> str:
    return WMO_LABELS.get(code, f"Code {code}")

def _is_severe(code: int) -> bool:
    """True for rain/storm/snow codes that need a farming alert."""
    return code in {65, 75, 77, 82, 86, 95, 96, 99}

def _is_rain(code: int) -> bool:
    return 51 <= code <= 82

def _is_storm(code: int) -> bool:
    return 95 <= code <= 99

# ── Geocoding ────────────────────────────────────────────────────────────────

def get_coordinates(location_name: str):
    """Get latitude and longitude for a location name using Open-Meteo Geocoding API."""
    try:
        resp = requests.get(
            GEOCODE_URL,
            params={"name": location_name, "count": 1, "language": "en", "format": "json"},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        if not data.get("results"):
            return None, None
        result = data["results"][0]
        return result["latitude"], result["longitude"]
    except Exception as e:
        print(f"Geocoding error: {e}")
        return None, None


# ── Weather Fetch ────────────────────────────────────────────────────────────

def fetch_weather(lat: float, lon: float) -> Optional[Dict]:
    """
    Fetch current + 7-day forecast from Open-Meteo with extended variables:
      - temperature, weather code, wind speed, humidity, precipitation sum,
        UV index, apparent (feels-like) temperature.
    Returns a structured dict ready for the API response.
    """
    try:
        params = {
            "latitude": lat,
            "longitude": lon,
            "current_weather": True,
            "hourly": "relativehumidity_2m,apparent_temperature,windspeed_10m",
            "daily": (
                "temperature_2m_max,temperature_2m_min,"
                "precipitation_sum,precipitation_probability_max,"
                "windspeed_10m_max,uv_index_max,"
                "weathercode"
            ),
            "timezone": "auto",
            "forecast_days": 7,
        }
        resp = requests.get(FORECAST_URL, params=params, timeout=15)
        resp.raise_for_status()
        raw = resp.json()
    except Exception as e:
        print(f"Weather fetch error: {e}")
        return None

    daily   = raw.get("daily", {})
    hourly  = raw.get("hourly", {})
    current = raw.get("current_weather", {})

    # ── Build daily forecast list ────────────────────────────────────────────
    daily_forecast = []
    n_days = len(daily.get("time", []))
    for i in range(n_days):
        code      = daily["weathercode"][i]
        precip    = daily.get("precipitation_sum", [0] * n_days)[i] or 0.0
        precip_p  = daily.get("precipitation_probability_max", [0] * n_days)[i] or 0
        wind_max  = daily.get("windspeed_10m_max", [0] * n_days)[i] or 0.0
        uv        = daily.get("uv_index_max", [0] * n_days)[i] or 0.0
        t_max     = daily["temperature_2m_max"][i]
        t_min     = daily["temperature_2m_min"][i]

        # Farming advisory flags
        advisories = _get_advisories(code, t_max, t_min, precip, precip_p, wind_max, uv)

        daily_forecast.append({
            "date":         daily["time"][i],
            "max_temp":     t_max,
            "min_temp":     t_min,
            "precip_sum":   round(precip, 1),         # mm
            "precip_prob":  precip_p,                 # %
            "wind_max":     round(wind_max, 1),       # km/h
            "uv_index":     round(uv, 1),
            "code":         code,
            "label":        _wmo_label(code),
            "is_severe":    _is_severe(code),
            "advisories":   advisories,
        })

    # ── Derive current humidity from first hourly slot ───────────────────────
    humidity = None
    if hourly.get("relativehumidity_2m"):
        humidity = hourly["relativehumidity_2m"][0]

    return {
        "temperature":    current.get("temperature"),
        "weather_code":   current.get("weathercode"),
        "wind_speed":     current.get("windspeed"),
        "humidity":       humidity,
        "daily_forecast": daily_forecast,
    }


# ── Farming Advisory Logic ───────────────────────────────────────────────────

def _get_advisories(code: int, t_max: float, t_min: float,
                    precip: float, precip_p: int, wind_max: float, uv: float) -> List[str]:
    """Return short advisory strings for a given forecast day."""
    adv = []

    if _is_storm(code):
        adv.append("⛈️ Severe storm expected — avoid outdoor farm work")
    if _is_rain(code) and precip > 20:
        adv.append(f"🌧️ Heavy rain ({precip} mm) — delay pesticide/fertiliser spraying")
    elif precip_p >= 70:
        adv.append(f"🌧️ High rain chance ({precip_p}%) — postpone spraying operations")
    if wind_max > 40:
        adv.append(f"💨 Strong winds ({wind_max} km/h) — avoid aerial spraying")
    elif wind_max > 25:
        adv.append(f"🌬️ Moderate winds ({wind_max} km/h) — reduce spray pressure")
    if t_max >= 40:
        adv.append(f"🥵 Extreme heat ({t_max}°C) — irrigate early morning/evening")
    elif t_max >= 35:
        adv.append(f"☀️ High temperature ({t_max}°C) — irrigate crops, shade sensitive plants")
    if t_min <= 4:
        adv.append(f"🥶 Frost risk ({t_min}°C) — protect frost-sensitive crops tonight")
    if uv >= 8:
        adv.append(f"🔆 Very high UV ({uv}) — protect workers; water crops in the morning")
    if not adv:
        adv.append("✅ Good conditions for most farming activities")

    return adv


# ── Alert Evaluation Engine ──────────────────────────────────────────────────

# Supported alert types and the field they check in daily_forecast
ALERT_TYPE_MAP = {
    "rain_above":       ("precip_sum",   "above"),   # mm > threshold
    "rain_probability": ("precip_prob",  "above"),   # % > threshold
    "heat":             ("max_temp",     "above"),   # °C > threshold
    "cold":             ("min_temp",     "below"),   # °C < threshold
    "wind":             ("wind_max",     "above"),   # km/h > threshold
    "uv":               ("uv_index",    "above"),   # index > threshold
}

ALERT_MESSAGES = {
    "rain_above":       ("🌧️", "rainfall exceeds {val} mm"),
    "rain_probability": ("🌧️", "rain probability exceeds {val}%"),
    "heat":             ("🥵", "temperature exceeds {val}°C"),
    "cold":             ("🥶", "temperature drops below {val}°C"),
    "wind":             ("💨", "wind speed exceeds {val} km/h"),
    "uv":               ("🔆", "UV index exceeds {val}"),
}


def evaluate_weather_alerts(daily_forecast: List[Dict], user_alerts: List[Dict]) -> List[Dict]:
    """
    Compare 7-day forecast against user weather alerts.
    Each user_alert: {id, alert_type, threshold, farmer_id, is_active}
    Returns list of triggered dicts with date, message, severity.
    """
    triggered = []

    for alert in user_alerts:
        a_type    = alert.get("alert_type")
        threshold = float(alert.get("threshold", 0))

        if a_type not in ALERT_TYPE_MAP:
            continue

        field, direction = ALERT_TYPE_MAP[a_type]
        emoji, msg_tmpl  = ALERT_MESSAGES[a_type]

        for day in daily_forecast:
            value = day.get(field)
            if value is None:
                continue

            triggered_flag = (
                (direction == "above" and value > threshold) or
                (direction == "below" and value < threshold)
            )

            if triggered_flag:
                message = f"{emoji} Alert: {msg_tmpl.format(val=threshold)} on {day['date']} ({value})"
                triggered.append({
                    "alert_id":   alert.get("id"),
                    "alert_type": a_type,
                    "threshold":  threshold,
                    "actual":     value,
                    "date":       day["date"],
                    "code":       day.get("code"),
                    "label":      day.get("label"),
                    "advisories": day.get("advisories", []),
                    "message":    message,
                    "severity":   "high" if day.get("is_severe") or abs(value - threshold) > threshold * 0.3 else "medium",
                })

    # De-dup by (alert_id, date)
    seen = set()
    unique = []
    for t in triggered:
        key = (t["alert_id"], t["date"])
        if key not in seen:
            seen.add(key)
            unique.append(t)

    return unique
