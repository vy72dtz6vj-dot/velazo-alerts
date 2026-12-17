"""
Velazo Alerts v4 - Usa Finnhub API (gratis)
Trae eventos con hora, forecast, previous, etc.
"""

import requests
import os
from datetime import datetime, timedelta

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
FINNHUB_API_KEY = os.environ.get("FINNHUB_API_KEY", "ctdm4d9r01qjb9b4dag0ctdm4d9r01qjb9b4dagg")  # Free API key

# VPI Database
EVENTS_VPI = {
    "nonfarm payrolls": 9, "non-farm payrolls": 9, "nfp": 9,
    "fomc": 9, "federal funds rate": 9, "fed interest rate": 9,
    "cpi": 8, "consumer price index": 8, "inflation rate": 8,
    "core cpi": 8, "cpi m/m": 8, "cpi y/y": 8,
    "interest rate decision": 8, "rate decision": 8,
    "retail sales": 7, "gdp": 7, "gross domestic product": 7,
    "unemployment rate": 7, "unemployment": 7,
    "initial jobless claims": 7, "jobless claims": 7,
    "ppi": 6, "producer price index": 6,
    "ism manufacturing": 6, "ism services": 6,
    "trade balance": 5, "housing starts": 5,
}

COUNTRY_PAIRS = {
    "US": ("EURUSD", "🇺🇸"),
    "GB": ("GBPUSD", "🇬🇧"),
    "EU": ("EURUSD", "🇪🇺"),
    "DE": ("EURUSD", "🇩🇪"),
    "JP": ("USDJPY", "🇯🇵"),
    "AU": ("AUDUSD", "🇦🇺"),
    "CA": ("USDCAD", "🇨🇦"),
    "CH": ("USDCHF", "🇨🇭"),
    "NZ": ("NZDUSD", "🇳🇿"),
    "CN": ("USDCNH", "🇨🇳"),
}

def get_vpi_score(event_name):
    """Calcula VPI score basado en nombre del evento"""
    name_lower = event_name.lower()
    for key, score in EVENTS_VPI.items():
        if key in name_lower:
            return score
    return 5  # Default

def get_pair_and_flag(country_code):
    """Obtiene par y bandera por código de país"""
    return COUNTRY_PAIRS.get(country_code, ("EURUSD", "🌐"))

def fetch_finnhub_calendar():
    """Obtiene calendario económico de Finnhub"""
    tomorrow = datetime.utcnow() + timedelta(days=1)
    from_date = tomorrow.strftime("%Y-%m-%d")
    to_date = tomorrow.strftime("%Y-%m-%d")

    url = f"https://finnhub.io/api/v1/calendar/economic"
    params = {
        "from": from_date,
        "to": to_date,
        "token": FINNHUB_API_KEY
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        print(f"Finnhub status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            events = data.get("economicCalendar", [])
            print(f"Found {len(events)} total events")
            return events
        else:
            print(f"Error: {response.text}")
            return []
    except Exception as e:
        print(f"Exception: {e}")
        return []

def filter_high_impact(events):
    """Filtra eventos de alto impacto (VPI >= 7)"""
    filtered = []

    for event in events:
        event_name = event.get("event", "")
        impact = event.get("impact", "").lower()
        country = event.get("country", "")

        vpi_score = get_vpi_score(event_name)

        # Solo eventos VPI >= 7 o marcados como high impact
        if vpi_score >= 7 or impact == "high":
            pair, flag = get_pair_and_flag(country)

            filtered.append({
                "time": event.get("time", "TBD"),
                "country": country,
                "flag": flag,
                "event": event_name,
                "impact": impact,
                "forecast": event.get("estimate", "-"),
                "previous": event.get("prev", "-"),
                "actual": event.get("actual", "-"),
                "unit": event.get("unit", ""),
                "vpi": vpi_score,
                "pair": pair
            })

    # Ordenar por VPI (mayor primero), luego por hora
    filtered.sort(key=lambda x: (-x["vpi"], x["time"]))

    return filtered

def format_value(value, unit=""):
    """Formatea valor con unidad"""
    if value is None or value == "" or value == "-":
        return "-"
    try:
        if unit == "%":
            return f"{float(value):.1f}%"
        elif unit:
            return f"{value}{unit}"
        else:
            return str(value)
    except:
        return str(value)

def convert_to_local_time(utc_time_str):
    """Convierte hora UTC a hora El Salvador (UTC-6)"""
    try:
        # Formato típico: "14:30:00" o "14:30"
        if len(utc_time_str) == 5:
            utc_time_str += ":00"

        utc_hour = int(utc_time_str.split(":")[0])
        utc_min = utc_time_str.split(":")[1]

        # Restar 6 horas para El Salvador
        local_hour = utc_hour - 6
        if local_hour < 0:
            local_hour += 24

        return f"{local_hour:02d}:{utc_min}"
    except:
        return utc_time_str

def build_message(events):
    """Construye mensaje de Telegram con eventos"""
    tomorrow = datetime.utcnow() - timedelta(hours=6) + timedelta(days=1)
    date_str = tomorrow.strftime("%d/%m/%Y")
    days = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    day = days[tomorrow.weekday()]

    if not events:
        return f"""
🎯 *Velazo Alerts - {day} {date_str}*

⚠️ No hay eventos de alto impacto mañana.

📅 Verifica en:
👉 [Investing.com](https://www.investing.com/economic-calendar/)

_Próxima revisión mañana._
"""

    message = f"🎯 *Velazo Alerts - {day} {date_str}*\n\n"
    message += f"📊 *{len(events)} eventos VPI ≥ 7:*\n\n"

    for e in events:
        vpi = e["vpi"]

        if vpi >= 8:
            emoji = "🟢"
            action = "OPERAR"
        else:
            emoji = "🟡"
            action = "CONSIDERAR"

        local_time = convert_to_local_time(e["time"])

        # Calcular tiempo de entrada/salida
        try:
            hour, minute = local_time.split(":")
            entry_time = f"{hour}:{minute}:50"
        except:
            entry_time = "??:??:50"

        message += f"{emoji} *{local_time}* - {e['flag']} *{e['event']}*\n"
        message += f"   VPI: *{vpi}/10* ({action})\n"
        message += f"   Par: `{e['pair']}`\n"

        forecast = format_value(e["forecast"], e.get("unit", ""))
        previous = format_value(e["previous"], e.get("unit", ""))

        if forecast != "-" or previous != "-":
            message += f"   📈 Forecast: *{forecast}* | Anterior: {previous}\n"

        message += f"   ⏱ Entrada: `{entry_time}` → Salida: `+20s`\n"
        message += "\n"

    message += "━━━━━━━━━━━━━━━━\n"
    message += "*Checklist:*\n"
    message += "☐ GoCharting 1m (OANDA)\n"
    message += "☐ IQ Option Forex\n"
    message += "☐ Buy Stop + Sell Stop\n"
    message += "━━━━━━━━━━━━━━━━\n"
    message += "\n🎯 _¡Buena caza!_"

    return message

def send_telegram(message):
    """Envía mensaje a Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True
    }
    try:
        r = requests.post(url, json=payload, timeout=10)
        print(f"Telegram status: {r.status_code}")
        return r.status_code == 200
    except Exception as e:
        print(f"Telegram error: {e}")
        return False

def main():
    print("🎯 Velazo Alerts v4 - Starting...")
    print(f"Finnhub API Key: {FINNHUB_API_KEY[:10]}...")

    # Obtener eventos de Finnhub
    print("📅 Fetching tomorrow's events from Finnhub...")
    all_events = fetch_finnhub_calendar()

    # Filtrar solo alto impacto
    print("🔍 Filtering high-impact events...")
    high_impact = filter_high_impact(all_events)
    print(f"📊 High-impact events: {len(high_impact)}")

    # Construir y enviar mensaje
    message = build_message(high_impact)

    print("📤 Sending to Telegram...")
    if send_telegram(message):
        print("✅ Alert sent successfully!")
    else:
        print("❌ Failed to send alert")

if __name__ == "__main__":
    main()
