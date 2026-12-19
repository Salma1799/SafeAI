"""SafeAI : météo du jour du chantier (Open-Meteo, gratuit et sans clé)."""
import json
from urllib.parse import urlencode
from urllib.request import urlopen

CITIES = {
    "casablanca": (33.5731, -7.5898),
    "bouskoura": (33.4489, -7.6486),
    "rabat": (34.0209, -6.8416),
    "tanger": (35.7595, -5.8340),
}

# Codes météo WMO utilisés par Open-Meteo, regroupés simplement.
WMO = {0: ("Ciel dégagé", "☀️"), 1: ("Peu nuageux", "🌤️"), 2: ("Nuageux", "⛅"), 3: ("Couvert", "☁️"),
       45: ("Brouillard", "🌫️"), 48: ("Brouillard givrant", "🌫️"), 51: ("Bruine", "🌦️"), 53: ("Bruine", "🌦️"),
       55: ("Bruine forte", "🌧️"), 61: ("Pluie faible", "🌦️"), 63: ("Pluie", "🌧️"), 65: ("Forte pluie", "🌧️"),
       80: ("Averses", "🌦️"), 81: ("Averses", "🌧️"), 82: ("Fortes averses", "⛈️"), 95: ("Orage", "⛈️"),
       96: ("Orage et grêle", "⛈️"), 99: ("Orage et grêle", "⛈️")}


def describe(code):
    return WMO.get(int(code), ("Variable", "🌤️"))


def parse(payload):
    d = payload["daily"]
    code = d["weather_code"][0]
    label, icon = describe(code)
    return {
        "temp_max": float(d["temperature_2m_max"][0]),
        "temp_min": float(d["temperature_2m_min"][0]),
        "vent_max": float(d["wind_speed_10m_max"][0]),
        "rafales": float(d.get("wind_gusts_10m_max", [d["wind_speed_10m_max"][0]])[0]),
        "pluie_proba": float((d.get("precipitation_probability_max") or [0])[0] or 0),
        "label": label, "icon": icon,
    }


def today(city, timeout=4):
    """Prévision du jour pour la ville, ou None si le service ne répond pas."""
    lat, lon = CITIES.get(city, CITIES["casablanca"])
    q = urlencode({
        "latitude": lat, "longitude": lon, "timezone": "Africa/Casablanca", "forecast_days": 1,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,wind_speed_10m_max,"
                 "wind_gusts_10m_max,precipitation_probability_max",
    })
    try:
        with urlopen(f"https://api.open-meteo.com/v1/forecast?{q}", timeout=timeout) as r:
            return parse(json.loads(r.read()))
    except Exception:
        return None


def alerts(w):
    """Alertes météo utiles au chantier."""
    out = []
    if not w:
        return out
    if w["temp_max"] >= 35:
        out.append(("critique", "Chaleur forte", f"{w['temp_max']:.0f} °C prévus : pauses, eau et ombre, travaux lourds le matin."))
    elif w["temp_max"] >= 32:
        out.append(("attention", "Chaleur", f"{w['temp_max']:.0f} °C prévus : prévoir de l'eau et des pauses."))
    if w["rafales"] >= 60 or w["vent_max"] >= 45:
        out.append(("critique", "Vent fort", f"Rafales à {w['rafales']:.0f} km/h : vérifier le seuil de la grue avant tout levage."))
    elif w["rafales"] >= 40:
        out.append(("attention", "Vent", f"Rafales à {w['rafales']:.0f} km/h : surveiller les levages et les échafaudages."))
    if w["pluie_proba"] >= 60:
        out.append(("attention", "Pluie", "Sols glissants et fouilles à surveiller : drainage et balisage."))
    return out


def forecast(city, timeout=5):
    """Prévision sur 7 jours + températures heure par heure d'aujourd'hui, ou None hors connexion."""
    lat, lon = CITIES.get(city, CITIES["casablanca"])
    q = urlencode({
        "latitude": lat, "longitude": lon, "timezone": "Africa/Casablanca", "forecast_days": 7,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,wind_speed_10m_max,"
                 "wind_gusts_10m_max,precipitation_probability_max",
        "hourly": "temperature_2m,wind_gusts_10m",
    })
    try:
        with urlopen(f"https://api.open-meteo.com/v1/forecast?{q}", timeout=timeout) as r:
            return parse_forecast(json.loads(r.read()))
    except Exception:
        return None


def parse_forecast(payload):
    d, h = payload["daily"], payload["hourly"]
    days = []
    for i, day in enumerate(d["time"]):
        label, icon = describe(d["weather_code"][i])
        days.append({"date": day, "tmax": d["temperature_2m_max"][i], "tmin": d["temperature_2m_min"][i],
                     "vent": d["wind_speed_10m_max"][i], "rafales": d["wind_gusts_10m_max"][i],
                     "pluie": d["precipitation_probability_max"][i] or 0, "label": label, "icon": icon})
    hours = [{"heure": t[11:16], "temp": tt, "rafales": g}
             for t, tt, g in zip(h["time"][:24], h["temperature_2m"][:24], h["wind_gusts_10m"][:24])]
    today = parse({"daily": {k: [v[0]] for k, v in d.items() if k != "time"}})
    return {"today": today, "days": days, "hours": hours, "source": "Open-Meteo"}
