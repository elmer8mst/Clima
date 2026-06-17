from dataclasses import dataclass
from datetime import datetime
from urllib.parse import quote

from flask import Flask, render_template_string, request
import requests


app = Flask(__name__)
APP_PORT = 8000

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
REQUEST_TIMEOUT = 12

WEATHER_CODE_MAP = {
    0: "Despejado",
    1: "Principalmente despejado",
    2: "Parcialmente nublado",
    3: "Nublado",
    45: "Niebla",
    48: "Niebla con escarcha",
    51: "Llovizna ligera",
    53: "Llovizna moderada",
    55: "Llovizna densa",
    56: "Llovizna helada ligera",
    57: "Llovizna helada densa",
    61: "Lluvia ligera",
    63: "Lluvia moderada",
    65: "Lluvia intensa",
    66: "Lluvia helada ligera",
    67: "Lluvia helada intensa",
    71: "Nieve ligera",
    73: "Nieve moderada",
    75: "Nieve intensa",
    77: "Copos de nieve",
    80: "Chubascos ligeros",
    81: "Chubascos moderados",
    82: "Chubascos intensos",
    85: "Chubascos de nieve ligeros",
    86: "Chubascos de nieve intensos",
    95: "Tormenta",
    96: "Tormenta con granizo leve",
    99: "Tormenta con granizo fuerte",
}


@dataclass
class WeatherDetails:
    city: str
    country: str
    admin1: str | None
    latitude: float
    longitude: float
    temperature: float
    feels_like: float
    humidity: float | None
    wind_speed: float | None
    weather_code: int
    weather_description: str
    updated_at: str
    temp_min: float | None
    temp_max: float | None
    icon: str
    art_uri: str
    hourly_forecast: list[tuple[str, float, str]]
    daily_forecast: list[tuple[str, float, float, str]]


def _request_json(url: str, params: dict) -> dict:
    response = requests.get(
        url,
        params=params,
        timeout=REQUEST_TIMEOUT,
        headers={"User-Agent": "weather-flask-app/1.0"},
    )
    response.raise_for_status()
    return response.json()


def geocode_city(city_name: str) -> dict:
    data = _request_json(
        GEOCODING_URL,
        {
            "name": city_name,
            "count": 1,
            "language": "es",
            "format": "json",
        },
    )
    results = data.get("results") or []
    if not results:
        raise ValueError("No se encontró la ciudad indicada.")
    return results[0]


def weather_icon(weather_code: int) -> str:
    if weather_code == 0:
        return "☀"
    if weather_code in {1, 2}:
        return "⛅"
    if weather_code == 3:
        return "☁"
    if weather_code in {45, 48}:
        return "🌫"
    if weather_code in {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82}:
        return "🌧"
    if weather_code in {71, 73, 75, 77, 85, 86}:
        return "❄"
    if weather_code in {95, 96, 99}:
        return "⛈"
    return "🌡"


def weather_art_uri(weather_code: int) -> str:
    if weather_code == 0:
        svg = """
        <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 120'>
          <defs>
            <linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>
              <stop offset='0%' stop-color='#fde68a' stop-opacity='.75'/>
              <stop offset='100%' stop-color='#f59e0b' stop-opacity='.18'/>
            </linearGradient>
          </defs>
          <rect width='120' height='120' fill='url(#g)'/>
          <circle cx='65' cy='42' r='19' fill='#f59e0b' fill-opacity='.9'/>
          <g stroke='#f59e0b' stroke-width='5' stroke-linecap='round' opacity='.95'>
            <line x1='65' y1='12' x2='65' y2='24'/><line x1='65' y1='60' x2='65' y2='72'/>
            <line x1='35' y1='42' x2='47' y2='42'/><line x1='83' y1='42' x2='95' y2='42'/>
            <line x1='45' y1='22' x2='53' y2='30'/><line x1='77' y1='54' x2='85' y2='62'/>
          </g>
          <circle cx='25' cy='90' r='8' fill='#ffffff' fill-opacity='.12'/>
          <circle cx='94' cy='86' r='12' fill='#ffffff' fill-opacity='.08'/>
        </svg>
        """
    elif weather_code in {1, 2}:
        svg = """
        <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 120'>
          <rect width='120' height='120' fill='#ffffff' fill-opacity='.06'/>
          <circle cx='34' cy='34' r='15' fill='#fbbf24' fill-opacity='.92'/>
          <g fill='#e2e8f0' fill-opacity='.94'>
            <circle cx='60' cy='58' r='18'/><circle cx='44' cy='62' r='14'/><circle cx='78' cy='60' r='12'/>
            <rect x='28' y='60' width='54' height='16' rx='8'/>
          </g>
        </svg>
        """
    elif weather_code == 3:
        svg = """
        <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 120'>
          <rect width='120' height='120' fill='#ffffff' fill-opacity='.05'/>
          <g fill='#cbd5e1' fill-opacity='.96'>
            <circle cx='42' cy='50' r='14'/><circle cx='60' cy='44' r='18'/><circle cx='78' cy='54' r='13'/>
            <rect x='28' y='54' width='60' height='18' rx='9'/>
          </g>
        </svg>
        """
    elif weather_code in {45, 48}:
        svg = """
        <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 120'>
          <rect width='120' height='120' fill='#0f172a' fill-opacity='.06'/>
          <g fill='#cbd5e1' fill-opacity='.94'>
            <circle cx='42' cy='46' r='14'/><circle cx='60' cy='40' r='18'/><circle cx='78' cy='52' r='13'/>
            <rect x='28' y='52' width='60' height='18' rx='9'/>
          </g>
          <g stroke='#94a3b8' stroke-width='5' stroke-linecap='round' opacity='.45'>
            <line x1='22' y1='82' x2='98' y2='82'/><line x1='30' y1='94' x2='88' y2='94'/>
          </g>
        </svg>
        """
    elif weather_code in {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82}:
        svg = """
        <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 120'>
          <rect width='120' height='120' fill='#0f172a' fill-opacity='.08'/>
          <g fill='#cbd5e1' fill-opacity='.95'>
            <circle cx='42' cy='44' r='14'/><circle cx='60' cy='38' r='18'/><circle cx='78' cy='50' r='13'/>
            <rect x='28' y='50' width='60' height='18' rx='9'/>
          </g>
          <g fill='#38bdf8' fill-opacity='.78'>
            <path d='M36 78 C33 82, 32 85, 32 89 C32 93, 35 96, 39 96 C43 96, 46 93, 46 89 C46 85, 44 82, 41 78 Z'/>
            <path d='M58 78 C55 82, 54 85, 54 89 C54 93, 57 96, 61 96 C65 96, 68 93, 68 89 C68 85, 66 82, 63 78 Z'/>
            <path d='M80 78 C77 82, 76 85, 76 89 C76 93, 79 96, 83 96 C87 96, 90 93, 90 89 C90 85, 88 82, 85 78 Z'/>
          </g>
        </svg>
        """
    elif weather_code in {71, 73, 75, 77, 85, 86}:
        svg = """
        <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 120'>
          <rect width='120' height='120' fill='#ffffff' fill-opacity='.04'/>
          <g fill='#cbd5e1' fill-opacity='.94'>
            <circle cx='42' cy='44' r='14'/><circle cx='60' cy='38' r='18'/><circle cx='78' cy='50' r='13'/>
            <rect x='28' y='50' width='60' height='18' rx='9'/>
          </g>
          <g stroke='#60a5fa' stroke-width='5' stroke-linecap='round' opacity='.72'>
            <line x1='36' y1='82' x2='36' y2='100'/><line x1='28' y1='91' x2='44' y2='91'/>
            <line x1='60' y1='82' x2='60' y2='100'/><line x1='52' y1='91' x2='68' y2='91'/>
            <line x1='84' y1='82' x2='84' y2='100'/><line x1='76' y1='91' x2='92' y2='91'/>
          </g>
        </svg>
        """
    elif weather_code in {95, 96, 99}:
        svg = """
        <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 120'>
          <rect width='120' height='120' fill='#0f172a' fill-opacity='.1'/>
          <g fill='#cbd5e1' fill-opacity='.95'>
            <circle cx='42' cy='44' r='14'/><circle cx='60' cy='38' r='18'/><circle cx='78' cy='50' r='13'/>
            <rect x='28' y='50' width='60' height='18' rx='9'/>
          </g>
          <path d='M56 72 L46 90 L58 90 L52 106 L72 82 L60 82 L66 72 Z' fill='#f59e0b' fill-opacity='.95'/>
        </svg>
        """
    else:
        svg = """
        <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 120'>
          <rect width='120' height='120' fill='#94a3b8' fill-opacity='.08'/>
          <circle cx='60' cy='60' r='20' fill='#94a3b8' fill-opacity='.35'/>
        </svg>
        """
    return f"data:image/svg+xml;charset=UTF-8,{quote(svg)}"


def _format_hour_label(time_value: str) -> str:
    parsed = datetime.fromisoformat(time_value.replace("Z", "+00:00"))
    return parsed.strftime("%H:%M")


def _format_day_label(time_value: str) -> str:
    parsed = datetime.fromisoformat(time_value.replace("Z", "+00:00"))
    return parsed.strftime("%a %d")


def fetch_weather(city_name: str) -> WeatherDetails:
    location = geocode_city(city_name)

    weather_data = _request_json(
        WEATHER_URL,
        {
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code",
            "hourly": "temperature_2m,weather_code",
            "daily": "temperature_2m_max,temperature_2m_min,weather_code",
            "forecast_days": 5,
            "timezone": "auto",
        },
    )

    current = weather_data.get("current") or {}
    hourly = weather_data.get("hourly") or {}
    daily = weather_data.get("daily") or {}
    codes = int(current.get("weather_code") or 0)
    description = WEATHER_CODE_MAP.get(codes, "Condición no disponible")

    daily_max = None
    daily_min = None
    if daily.get("temperature_2m_max"):
        daily_max = daily["temperature_2m_max"][0]
    if daily.get("temperature_2m_min"):
        daily_min = daily["temperature_2m_min"][0]

    hourly_forecast: list[tuple[str, float, str]] = []
    hourly_times = hourly.get("time") or []
    hourly_temps = hourly.get("temperature_2m") or []
    hourly_codes = hourly.get("weather_code") or []
    for index, time_value in enumerate(hourly_times[:6]):
        code = int(hourly_codes[index]) if index < len(hourly_codes) else 0
        temp = float(hourly_temps[index]) if index < len(hourly_temps) else 0.0
        hourly_forecast.append((
            _format_hour_label(time_value),
            temp,
            f"{weather_icon(code)} {WEATHER_CODE_MAP.get(code, 'Sin dato')}",
        ))

    daily_forecast: list[tuple[str, float, float, str]] = []
    daily_times = daily.get("time") or []
    daily_max_values = daily.get("temperature_2m_max") or []
    daily_min_values = daily.get("temperature_2m_min") or []
    daily_codes = daily.get("weather_code") or []
    for index, day_value in enumerate(daily_times[:5]):
        code = int(daily_codes[index]) if index < len(daily_codes) else 0
        daily_forecast.append((
            _format_day_label(day_value),
            float(daily_min_values[index]) if index < len(daily_min_values) else 0.0,
            float(daily_max_values[index]) if index < len(daily_max_values) else 0.0,
            f"{weather_icon(code)} {WEATHER_CODE_MAP.get(code, 'Sin dato')}",
        ))

    return WeatherDetails(
        city=location.get("name", city_name),
        country=location.get("country", ""),
        admin1=location.get("admin1"),
        latitude=float(location["latitude"]),
        longitude=float(location["longitude"]),
        temperature=float(current.get("temperature_2m", 0.0)),
        feels_like=float(current.get("apparent_temperature", 0.0)),
        humidity=current.get("relative_humidity_2m"),
        wind_speed=current.get("wind_speed_10m"),
        weather_code=codes,
        weather_description=description,
        updated_at=str(current.get("time", "")),
        temp_min=daily_min,
        temp_max=daily_max,
        icon=weather_icon(codes),
        art_uri=weather_art_uri(codes),
        hourly_forecast=hourly_forecast,
        daily_forecast=daily_forecast,
    )


PAGE_TEMPLATE = """
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Clima en tu ciudad</title>
  <style>
    :root {
      --bg1: #0f172a;
      --bg2: #164e63;
      --bg3: #0f766e;
      --card: rgba(255,255,255,.94);
      --text: #0f172a;
      --muted: #475569;
      --accent: #f59e0b;
      --accent2: #14b8a6;
      --shadow: 0 24px 80px rgba(2, 6, 23, .28);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
      color: #e2e8f0;
      background: radial-gradient(circle at top left, rgba(255,255,255,.14), transparent 25%),
                  linear-gradient(135deg, var(--bg1), var(--bg2) 55%, var(--bg3));
      min-height: 100vh;
    }
    .wrap { max-width: 1200px; margin: 0 auto; padding: 32px 20px 48px; }
    .hero {
      display: grid;
      grid-template-columns: 1.3fr .7fr;
      gap: 18px;
      align-items: stretch;
      margin-bottom: 18px;
    }
    .card {
      background: var(--card);
      color: var(--text);
      border: 1px solid rgba(15, 23, 42, .08);
      border-radius: 24px;
      box-shadow: var(--shadow);
    }
    .weather-card {
      position: relative;
      overflow: hidden;
      background: linear-gradient(135deg, rgba(255,255,255,.90), rgba(255,255,255,.78));
    }
    .dark-card {
      background: #050505;
      color: #ffffff;
    }
    .dark-card .metric {
      background: rgba(255,255,255,.06);
      border-color: rgba(255,255,255,.08);
    }
    .dark-card .metric label,
    .dark-card .metric strong,
    .dark-card .big,
    .dark-card .muted,
    .dark-card h2,
    .dark-card .forecast-row span:last-child {
      color: #ffffff;
    }
    .dark-card .forecast-row {
      background: rgba(255,255,255,.06);
    }
    .weather-card::after {
      content: "";
      position: absolute;
      inset: 0;
      background-image: var(--weather-art);
      background-size: cover;
      background-position: center;
      background-repeat: no-repeat;
      opacity: .62;
      filter: saturate(1.18) contrast(1.06);
      pointer-events: none;
    }
    .weather-card > * {
      position: relative;
      z-index: 1;
    }
    .intro { padding: 28px; }
    .badge {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      font-size: 14px;
      color: #0f766e;
      font-weight: 700;
      letter-spacing: .3px;
      text-transform: uppercase;
    }
    h1 { margin: 12px 0 10px; font-size: clamp(34px, 4vw, 56px); line-height: .98; }
    .lead { margin: 0; color: rgba(226,232,240,.92); font-size: 16px; max-width: 62ch; }
    .intro p { color: #e2e8f0; }
    .search {
      padding: 18px;
      display: flex;
      gap: 12px;
      align-items: center;
      justify-content: center;
      flex-direction: column;
    }
    .search form { width: 100%; display: flex; gap: 12px; }
    input[type=text] {
      flex: 1;
      padding: 16px 18px;
      border-radius: 16px;
      border: 2px solid rgba(15, 23, 42, .12);
      font-size: 16px;
      outline: none;
    }
    input[type=text]:focus { border-color: var(--accent2); }
    button {
      border: none;
      border-radius: 16px;
      padding: 16px 20px;
      background: var(--accent);
      color: #111827;
      font-size: 15px;
      font-weight: 800;
      cursor: pointer;
    }
    button:hover { filter: brightness(1.03); }
    .status {
      margin-top: 14px;
      color: rgba(226,232,240,.92);
      font-weight: 600;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 16px;
      margin-top: 18px;
    }
    .stats { padding: 22px; }
    .big { font-size: 40px; font-weight: 900; margin: 4px 0; }
    .muted { color: var(--muted); }
    .metric {
      background: rgba(248,250,252,.84);
      border-radius: 18px;
      padding: 16px;
      border: 1px solid rgba(15, 23, 42, .07);
    }
    .metric label { display: block; font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .08em; font-weight: 800; }
    .metric strong { display: block; margin-top: 8px; font-size: 15px; }
    .section {
      margin-top: 18px;
      padding: 22px;
    }
    .section h2 {
      margin: 0 0 14px;
      color: var(--text);
      font-size: 20px;
    }
    .forecast { display: grid; gap: 12px; }
    .forecast-row {
      display: grid;
      grid-template-columns: 120px 1fr 1fr;
      gap: 12px;
      padding: 14px 16px;
      border-radius: 16px;
      background: rgba(15, 23, 42, .04);
    }
    .forecast-row span:last-child { color: var(--muted); }
    .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .error {
      background: #fef2f2;
      color: #991b1b;
      border: 1px solid #fecaca;
      padding: 14px 16px;
      border-radius: 16px;
      margin-top: 18px;
    }
    .footer-note { margin-top: 14px; color: rgba(226,232,240,.82); font-size: 14px; }
    @media (max-width: 900px) {
      .hero, .two-col, .grid { grid-template-columns: 1fr; }
      .search form { flex-direction: column; }
      .forecast-row { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <div class="intro">
        <div class="badge">Aplicación web de clima</div>
        <h1>Consulta el clima por ciudad</h1>
        <p class="lead">Escribe el nombre de una ciudad, presiona Obtener detalles clima y verás el estado actual y los detalles principales del clima.</p>
        <div class="footer-note">Servidor local en <strong>localhost:8000</strong>.</div>
      </div>
      <div class="card search">
        <form method="get" action="/">
          <input type="text" name="city" value="{{ city_query }}" placeholder="Ejemplo: Madrid, Bogotá, Buenos Aires" required>
          <button type="submit">Obtener detalles clima</button>
        </form>
        <div class="status">{{ status_message }}</div>
      </div>
    </div>

    {% if error_message %}
    <div class="error">{{ error_message }}</div>
    {% endif %}

    {% if weather %}
    <div class="grid">
      <div class="card dark-card stats">
        <div class="big">{{ weather.temperature|round(1) }} °C</div>
        <div class="muted">{{ weather.weather_description }}</div>
      </div>
      <div class="card dark-card stats">
        <div class="metric">
          <label>Ciudad</label>
          <strong>{{ weather.city }}{% if weather.admin1 %}, {{ weather.admin1 }}{% endif %}{% if weather.country %}, {{ weather.country }}{% endif %}</strong>
        </div>
        <div class="metric" style="margin-top: 12px;">
          <label>Coordenadas</label>
          <strong>{{ '%.4f'|format(weather.latitude) }}, {{ '%.4f'|format(weather.longitude) }}</strong>
        </div>
      </div>
      <div class="card dark-card stats">
        <div class="metric">
          <label>Sensación térmica</label>
          <strong>{{ weather.feels_like|round(1) }} °C</strong>
        </div>
        <div class="metric" style="margin-top: 12px;">
          <label>Actualizado</label>
          <strong>{{ weather.updated_at or 'No disponible' }}</strong>
        </div>
      </div>
    </div>

    <div class="two-col">
      <div class="card dark-card section">
        <h2>Detalles actuales</h2>
        <div class="grid" style="grid-template-columns: repeat(2, minmax(0, 1fr)); margin-top: 0;">
          <div class="metric"><label>Humedad</label><strong>{{ weather.humidity if weather.humidity is not none else 'No disponible' }}{% if weather.humidity is not none %}%{% endif %}</strong></div>
          <div class="metric"><label>Viento</label><strong>{% if weather.wind_speed is not none %}{{ weather.wind_speed|round(1) }} km/h{% else %}No disponible{% endif %}</strong></div>
          <div class="metric"><label>Mínima del día</label><strong>{% if weather.temp_min is not none %}{{ weather.temp_min|round(1) }} °C{% else %}No disponible{% endif %}</strong></div>
          <div class="metric"><label>Máxima del día</label><strong>{% if weather.temp_max is not none %}{{ weather.temp_max|round(1) }} °C{% else %}No disponible{% endif %}</strong></div>
        </div>
      </div>

      <div class="card weather-card section" style="--weather-art: url('{{ weather.art_uri }}');">
        <h2>Resumen rápido</h2>
        <div class="forecast">
          <div class="forecast-row"><span>Ciudad</span><span>{{ weather.city }}</span><span>{{ weather.weather_description }}</span></div>
          <div class="forecast-row"><span>Temp.</span><span>{{ weather.temperature|round(1) }} °C</span><span>{{ weather.feels_like|round(1) }} °C sensación</span></div>
          <div class="forecast-row"><span>Estado</span><span>{{ weather.weather_description }}</span><span>Coordenadas: {{ '%.4f'|format(weather.latitude) }}, {{ '%.4f'|format(weather.longitude) }}</span></div>
        </div>
      </div>
    </div>

    {% endif %}
  </div>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def home():
    city_query = request.args.get("city", "").strip()
    weather = None
    error_message = None
    status_message = "Listo para buscar."

    if city_query:
        try:
            weather = fetch_weather(city_query)
            status_message = f"Clima cargado para {weather.city}."
        except Exception as exc:  # noqa: BLE001
            error_message = str(exc)
            status_message = "No se pudo obtener el clima."

    return render_template_string(
        PAGE_TEMPLATE,
        city_query=city_query,
        weather=weather,
        error_message=error_message,
        status_message=status_message,
    )


@app.route("/api/weather", methods=["GET"])
def api_weather():
    city_query = request.args.get("city", "").strip()
    if not city_query:
        return {"error": "city es requerido"}, 400
    try:
        weather = fetch_weather(city_query)
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}, 400

    return {
        "city": weather.city,
        "country": weather.country,
        "admin1": weather.admin1,
        "latitude": weather.latitude,
        "longitude": weather.longitude,
        "temperature": weather.temperature,
        "feels_like": weather.feels_like,
        "humidity": weather.humidity,
        "wind_speed": weather.wind_speed,
        "weather_code": weather.weather_code,
        "weather_description": weather.weather_description,
        "updated_at": weather.updated_at,
        "temp_min": weather.temp_min,
        "temp_max": weather.temp_max,
        "icon": weather.icon,
        "hourly_forecast": weather.hourly_forecast,
        "daily_forecast": weather.daily_forecast,
    }


if __name__ == "__main__":
  app.run(host="0.0.0.0", port=APP_PORT, debug=True)