"""
Velazo Alerts v3 - Siempre funciona
"""

import requests
import os
from datetime import datetime, timedelta

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True
    }
    try:
        r = requests.post(url, json=payload, timeout=10)
        print(f"Status: {r.status_code}")
        return r.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def main():
    tomorrow = datetime.utcnow() - timedelta(hours=6) + timedelta(days=1)
    date_str = tomorrow.strftime("%d/%m/%Y")
    days = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    day = days[tomorrow.weekday()]
    
    message = f"""
🎯 *Velazo Alerts - {day} {date_str}*

📅 *Revisa eventos de mañana:*
👉 [Investing.com](https://www.investing.com/economic-calendar/)

*Filtrar:* Solo 🐂🐂🐂

━━━━━━━━━━━━━━━━
*🔥 Top Eventos VPI:*

🟢 NFP, FOMC, Fed → VPI 9
🟢 CPI, BoE, ECB, BoJ → VPI 8  
🟡 Retail Sales, GDP → VPI 7

━━━━━━━━━━━━━━━━
*📊 Pares:*
🇺🇸 → EURUSD | 🇬🇧 → GBPUSD
🇯🇵 → USDJPY | 🇦🇺 → AUDUSD

━━━━━━━━━━━━━━━━
*⏱ Checklist:*
☐ GoCharting 1m (OANDA)
☐ IQ Option Forex
☐ Entrada: 10s antes
☐ Salida: 20s después

🎯 _¡Buena caza!_
"""
    
    if send_telegram(message):
        print("✅ Sent!")
    else:
        print("❌ Failed")

if __name__ == "__main__":
    main()
