"""
Velazo Alerts v2 - Busca eventos automáticamente
Scraping de Investing.com Economic Calendar
"""

import requests
from datetime import datetime, timedelta
import os
import re

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

# Base de datos VPI
EVENTS_VPI = {
    # USA 🇺🇸 - Score 9
    "nonfarm payrolls": {"score": 9, "pair": "EURUSD", "flag": "🇺🇸"},
    "non-farm employment": {"score": 9, "pair": "EURUSD", "flag": "🇺🇸"},
    "fomc": {"score": 9, "pair": "EURUSD", "flag": "🇺🇸"},
    "federal funds rate": {"score": 9, "pair": "EURUSD", "flag": "🇺🇸"},
    "fed interest rate": {"score": 9, "pair": "EURUSD", "flag": "🇺🇸"},
    "interest rate decision": {"score": 9, "pair": "EURUSD", "flag": "🇺🇸"},

    # USA 🇺🇸 - Score 8
    "cpi m/m": {"score": 8, "pair": "EURUSD", "flag": "🇺🇸"},
    "core cpi": {"score": 8, "pair": "EURUSD", "flag": "🇺🇸"},
    "inflation rate": {"score": 8, "pair": "EURUSD", "flag": "🇺🇸"},

    # USA 🇺🇸 - Score 7
    "retail sales": {"score": 7, "pair": "EURUSD", "flag": "🇺🇸"},
    "gdp growth": {"score": 7, "pair": "EURUSD", "flag": "🇺🇸"},
    "gdp q/q": {"score": 7, "pair": "EURUSD", "flag": "🇺🇸"},
    "unemployment rate": {"score": 7, "pair": "EURUSD", "flag": "🇺🇸"},
    "initial jobless": {"score": 7, "pair": "EURUSD", "flag": "🇺🇸"},

    # UK 🇬🇧
    "boe interest": {"score": 8, "pair": "GBPUSD", "flag": "🇬🇧"},
    "bank of england": {"score": 8, "pair": "GBPUSD", "flag": "🇬🇧"},
    "mpc official": {"score": 8, "pair": "GBPUSD", "flag": "🇬🇧"},

    # Eurozone 🇪🇺
    "ecb interest": {"score": 8, "pair": "EURUSD", "flag": "🇪🇺"},
    "ecb monetary": {"score": 8, "pair": "EURUSD", "flag": "🇪🇺"},
    "european central": {"score": 8, "pair": "EURUSD", "flag": "🇪🇺"},
    "deposit facility": {"score": 8, "pair": "EURUSD", "flag": "🇪🇺"},

    # Japan 🇯🇵
    "boj interest": {"score": 8, "pair": "USDJPY", "flag": "🇯🇵"},
    "bank of japan": {"score": 8, "pair": "USDJPY", "flag": "🇯🇵"},

    # Australia 🇦🇺
    "rba interest": {"score": 8, "pair": "AUDUSD", "flag": "🇦🇺"},
    "reserve bank of australia": {"score": 8, "pair": "AUDUSD", "flag": "🇦🇺"},

    # Canada 🇨🇦
    "boc interest": {"score": 8, "pair": "USDCAD", "flag": "🇨🇦"},
    "bank of canada": {"score": 8, "pair": "USDCAD", "flag": "🇨🇦"},

    # Switzerland 🇨🇭
    "snb interest": {"score": 8, "pair": "USDCHF", "flag": "🇨🇭"},
    "swiss national": {"score": 8, "pair": "USDCHF", "flag": "🇨🇭"},

    # New Zealand 🇳🇿
    "rbnz interest": {"score": 8, "pair": "NZDUSD", "flag": "🇳🇿"},
}

# Mapeo país -> par default
COUNTRY_PAIRS = {
    "united states": ("EURUSD", "🇺🇸"),
    "united kingdom": ("GBPUSD", "🇬🇧"),
    "euro zone": ("EURUSD", "🇪🇺"),
    "eurozone": ("EURUSD", "🇪🇺"),
    "germany": ("EURUSD", "🇩🇪"),
    "france": ("EURUSD", "🇫🇷"),
    "japan": ("USDJPY", "🇯🇵"),
    "australia": ("AUDUSD", "🇦🇺"),
    "canada": ("USDCAD", "🇨🇦"),
    "switzerland": ("USDCHF", "🇨🇭"),
    "new zealand": ("NZDUSD", "🇳🇿"),
    "china": ("USDCNH", "🇨🇳"),
}

def get_vpi_data(event_name, country):
    """Obtiene score VPI y par para un evento"""
    name_lower = event_name.lower()

    # Buscar en base de datos específica
    for key, data in EVENTS_VPI.items():
        if key in name_lower:
            return data

    # Si no está en DB, usar país para determinar par
    country_lower = country.lower()
    for c, (pair, flag) in COUNTRY_PAIRS.items():
        if c in country_lower:
            # Score base por importancia (ya filtrado por 3 bulls = alta)
            return {"score": 6, "pair": pair, "flag": flag}

    return None

def fetch_investing_calendar():
    """
    Obtiene eventos de Investing.com usando su API interna
    """
    tomorrow = datetime.utcnow() + timedelta(days=1)
    date_str = tomorrow.strftime("%Y-%m-%d")

    # API interna de Investing.com
    url = "https://www.investing.com/economic-calendar/Service/getCalendarFilteredData"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "X-Requested-With": "XMLHttpRequest",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Content-Type": "application/x-www-form-urlencoded",
        "Origin": "https://www.investing.com",
        "Referer": "https://www.investing.com/economic-calendar/",
    }

    # Filtrar solo alta importancia (importance = 3)
    data = {
        "dateFrom": date_str,
        "dateTo": date_str,
        "importance": "3",  # Solo 3 toros
        "timeZone": "8",    # UTC-6 (Central America)
    }

    try:
        response = requests.post(url, headers=headers, data=data, timeout=15)

        if response.status_code == 200:
            return parse_investing_response(response.text, date_str)
        else:
            print(f"Error {response.status_code}: {response.text[:200]}")
            return []

    except Exception as e:
        print(f"Error fetching calendar: {e}")
        return []

def parse_investing_response(html_content, date_str):
    """Parsea la respuesta HTML de Investing.com"""
    events = []

    # Buscar filas de eventos en el HTML
    # Formato típico: <tr id="eventRowId_123456" ...>

    # Regex para extraer datos básicos
    row_pattern = r'<tr[^>]*id="eventRowId_(\d+)"[^>]*class="[^"]*"[^>]*>'
    time_pattern = r'<td[^>]*class="[^"]*time[^"]*"[^>]*>([^<]+)</td>'
    country_pattern = r'<td[^>]*class="[^"]*flagCur[^"]*"[^>]*>[^<]*<span[^>]*title="([^"]+)"'
    event_pattern = r'<td[^>]*class="[^"]*event[^"]*"[^>]*>.*?<a[^>]*>([^<]+)</a>'

    # Buscar todos los eventos
    rows = re.findall(r'<tr[^>]*id="eventRowId_\d+"[^>]*>.*?</tr>', html_content, re.DOTALL)

    for row in rows:
        try:
            # Extraer tiempo
            time_match = re.search(time_pattern, row)
            time_str = time_match.group(1).strip() if time_match else "TBD"

            # Extraer país
            country_match = re.search(country_pattern, row)
            country = country_match.group(1) if country_match else "Unknown"

            # Extraer nombre del evento
            event_match = re.search(event_pattern, row, re.DOTALL)
            event_name = event_match.group(1).strip() if event_match else "Unknown Event"
            event_name = re.sub(r'\s+', ' ', event_name)  # Limpiar espacios

            # Extraer forecast y previous si existen
            forecast_match = re.search(r'<td[^>]*class="[^"]*fore[^"]*"[^>]*>([^<]*)</td>', row)
            previous_match = re.search(r'<td[^>]*class="[^"]*prev[^"]*"[^>]*>([^<]*)</td>', row)

            forecast = forecast_match.group(1).strip() if forecast_match else "-"
            previous = previous_match.group(1).strip() if previous_match else "-"

            if time_str and event_name != "Unknown Event":
                events.append({
                    "time": time_str,
                    "country": country,
                    "event": event_name,
                    "forecast": forecast,
                    "previous": previous,
                    "date": date_str
                })

        except Exception as e:
            continue

    return events

def fetch_forexfactory():
    """
    Alternativa: ForexFactory calendar
    """
    tomorrow = datetime.utcnow() + timedelta(days=1)

    url = f"https://www.forexfactory.com/calendar?day={tomorrow.strftime('%b%d.%Y').lower()}"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    try:
        response = requests.get(url, headers=headers, timeout=15)
        # Parsear respuesta...
        return []
    except:
        return []

def fetch_tradingeconomics():
    """
    Alternativa: TradingEconomics (requiere parsing)
    """
    tomorrow = datetime.utcnow() + timedelta(days=1)
    date_str = tomorrow.strftime("%Y-%m-%d")

    url = f"https://tradingeconomics.com/calendar?f=importance:3&date={date_str}"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    try:
        response = requests.get(url, headers=headers, timeout=15)
        # Parsear respuesta...
        return []
    except:
        return []

def calculate_entry_exit(time_str):
    """Calcula tiempos de entrada y salida basado en hora del evento"""
    try:
        # Parsear hora (formato: "7:30am" o "14:00")
        time_str = time_str.lower().strip()

        if "am" in time_str or "pm" in time_str:
            # Formato 12h
            time_str = time_str.replace("am", "").replace("pm", "")
            parts = time_str.split(":")
            hour = int(parts[0])
            minute = int(parts[1]) if len(parts) > 1 else 0

            if "pm" in time_str.lower() and hour != 12:
                hour += 12
        else:
            # Formato 24h
            parts = time_str.split(":")
            hour = int(parts[0])
            minute = int(parts[1]) if len(parts) > 1 else 0

        # Calcular entrada (10 seg antes) y salida (10 seg después)
        entry_time = f"{hour:02d}:{minute:02d}:50"
        exit_time = f"{hour:02d}:{minute:02d}:10"

        return entry_time, exit_time

    except:
        return "??:??:50", "??:??:10"

def build_alert_message(events):
    """Construye mensaje con eventos procesados"""

    tomorrow = datetime.utcnow() - timedelta(hours=6) + timedelta(days=1)
    date_str = tomorrow.strftime("%d/%m/%Y")
    day_names = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    day_name = day_names[tomorrow.weekday()]

    if not events:
        return f"""
🎯 *Velazo Alerts - {day_name} {date_str}*

⚠️ No se encontraron eventos de alto impacto para mañana.

📅 Verifica manualmente:
https://www.investing.com/economic-calendar/

_Filtrar por 🐂🐂🐂 (Alta importancia)_
"""

    # Filtrar y ordenar por VPI score
    scored_events = []

    for event in events:
        vpi_data = get_vpi_data(event["event"], event["country"])

        if vpi_data and vpi_data["score"] >= 7:
            event["vpi"] = vpi_data["score"]
            event["pair"] = vpi_data["pair"]
            event["flag"] = vpi_data.get("flag", "🌐")
            scored_events.append(event)

    if not scored_events:
        return f"""
🎯 *Velazo Alerts - {day_name} {date_str}*

📊 Eventos de alta importancia encontrados: {len(events)}
⚠️ Ninguno con VPI ≥ 7

_Los eventos de mañana no son ideales para velazo._

📅 Próxima revisión mañana.
"""

    # Ordenar por score (mayor primero)
    scored_events.sort(key=lambda x: x["vpi"], reverse=True)

    # Construir mensaje
    message = f"🎯 *Velazo Alerts - {day_name} {date_str}*\n\n"
    message += f"📊 *{len(scored_events)} eventos VPI ≥ 7:*\n\n"

    for event in scored_events:
        score = event["vpi"]

        if score >= 8:
            emoji = "🟢"
            action = "OPERAR"
        else:
            emoji = "🟡"
            action = "CONSIDERAR"

        entry, exit_t = calculate_entry_exit(event["time"])

        message += f"{emoji} *{event['time']}* - {event['flag']} {event['event']}\n"
        message += f"   VPI: *{score}/10* ({action})\n"
        message += f"   Par: `{event['pair']}`\n"

        if event.get("forecast") and event["forecast"] != "-":
            message += f"   Forecast: {event['forecast']}"
            if event.get("previous") and event["previous"] != "-":
                message += f" | Anterior: {event['previous']}"
            message += "\n"

        message += f"   ⏱ Entrada: `{entry}` → Salida: `+20s`\n\n"

    message += "━━━━━━━━━━━━━━━━\n"
    message += "*Checklist:*\n"
    message += "☐ GoCharting 1m (OANDA)\n"
    message += "☐ IQ Option Forex mode\n"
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
        return r.status_code == 200
    except Exception as e:
        print(f"Telegram error: {e}")
        return False

def main():
    print("🎯 Velazo Alerts v2 - Starting...")

    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("❌ Missing TELEGRAM credentials!")
        return

    # Intentar obtener eventos
    print("📅 Fetching tomorrow's events...")

    events = fetch_investing_calendar()

    if not events:
        print("⚠️ Investing.com failed, trying alternatives...")
        events = fetch_forexfactory()

    print(f"📊 Found {len(events)} high-impact events")

    # Construir y enviar mensaje
    message = build_alert_message(events)

    if send_telegram(message):
        print("✅ Alert sent to Telegram!")
    else:
        print("❌ Failed to send alert")

if __name__ == "__main__":
    main()
