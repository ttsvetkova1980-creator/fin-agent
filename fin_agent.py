import requests
import urllib3
import os
import time
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ================= НАСТРОЙКИ =================
# API PlusVibe (читаем из секретов GitHub или используем значения по умолчанию)
PLUSVIBE_KEY = os.environ.get("PLUSVIBE_KEY", "sk-pv-7082573b031fd3c7419f9969ba2ff9cc")
PLUSVIBE_URL = "https://plusvibeapi.ru/v1/chat/completions"
MODEL = "deepseek-v4.1-flash"

# Telegram
TG_BOT_TOKEN = os.environ.get("TG_BOT_TOKEN", "9298319166:AAFDrzZIuy8Gy-qJbdSQoS72t9r290INdmA")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "468140207")
# =============================================

def get_moex_data(ticker: str) -> dict:
    url = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.json"
    try:
        r = requests.get(url, verify=False, timeout=15).json()
        md_c = r['marketdata']['columns']; md_d = r['marketdata']['data'][0]
        sc_c = r['securities']['columns']; sc_d = r['securities']['data'][0]
        return {
            "Тикер": ticker,
            "Компания": sc_d[sc_c.index('SHORTNAME')],
            "Цена (RUB)": md_d[md_c.index('LAST')],
            "Изменение, %": md_d[md_c.index('LASTTOPREVPRICE')],
            "Объем (RUB)": f"{int(md_d[md_c.index('VALTODAY')]):,}"
        }
    except Exception as e:
        return {"Тикер": ticker, "Компания": "Ошибка", "Цена (RUB)": str(e), "Изменение, %": "-", "Объем (RUB)": "-"}

def get_crypto_data(coin_id: str = 'bitcoin') -> dict:
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd&include_24hr_change=true"
    try:
        time.sleep(2)  # Пауза, чтобы не превысить лимит CoinGecko
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        d = response.json()
        if coin_id not in d:
            return {"Актив": coin_id.capitalize(), "Цена (USD)": "N/A", "Изменение 24ч, %": "N/A"}
        return {
            "Актив": coin_id.capitalize(),
            "Цена (USD)": d[coin_id]['usd'],
            "Изменение 24ч, %": round(d[coin_id]['usd_24h_change'], 2)
        }
    except Exception as e:
        return {"Актив": coin_id.capitalize(), "Цена (USD)": "Ошибка", "Изменение 24ч, %": str(e)}

def analyze_with_ai(moex, crypto):
    prompt = f"""Ты опытный финансовый аналитик. Проанализируй данные:
- {moex['Компания']} ({moex['Тикер']}): {moex['Цена (RUB)']} RUB, изменение {moex['Изменение, %']}%, объем {moex['Объем (RUB)']} RUB.
- {crypto['Актив']}: {crypto['Цена (USD)']} USD, изменение {crypto['Изменение 24ч, %']}% за 24ч.

Ответь строго в формате:
1. Настройка рынка (1 предложение).
2. {moex['Тикер']}: [ПОКУПАТЬ/ДЕРЖАТЬ/ПРОДАВАТЬ] + 1 причина.
3. {crypto['Актив']}: [ПОКУПАТЬ/ДЕРЖАТЬ/ПРОДАВАТЬ] + 1 причина.
Будь краток, без воды."""

    headers = {"Authorization": f"Bearer {PLUSVIBE_KEY}", "Content-Type": "application/json"}
    payload = {"model": MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0.3}
    try:
        r = requests.post(PLUSVIBE_URL, headers=headers, json=payload, timeout=60)
        r.raise_for_status()
        return r.json()['choices'][0]['message']['content']
    except Exception as e:
        return f"⚠️ Ошибка ИИ: {e}"

def send_to_telegram(text):
    url = f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "HTML"}
    try:
        r = requests.post(url, json=payload, timeout=15)
        r.raise_for_status()
        print("✅ Отчет отправлен в Telegram!")
    except Exception as e:
        print(f"⚠️ Ошибка отправки в Telegram: {e}")

def generate_report():
    print(f"🤖 Финансовый агент... {datetime.now().strftime('%d.%m.%Y %H:%M')}\n")
    print("📡 Сбор данных...")
    moex = get_moex_data("SBER")
    crypto = get_crypto_data("bitcoin")
    print("🧠 Нейросеть анализирует...")
    analysis = analyze_with_ai(moex, crypto)
    
    # Парсим вердикты из анализа
    sber_verdict = "ДЕРЖАТЬ"
    sber_reason = "анализ недоступен"
    btc_verdict = "ДЕРЖАТЬ"
    btc_reason = "анализ недоступен"
    
    if "SBER:" in analysis:
        sber_line = analysis.split("SBER:")[1].split("\n")[0] if "SBER:" in analysis else ""
        if "ПОКУПАТЬ" in sber_line:
            sber_verdict = "ПОКУПАТЬ"
        elif "ПРОДАВАТЬ" in sber_line:
            sber_verdict = "ПРОДАВАТЬ"
        sber_reason = sber_line.split("—")[1].strip() if "—" in sber_line else sber_line
    
    if "Bitcoin:" in analysis:
        btc_line = analysis.split("Bitcoin:")[1].split("\n")[0] if "Bitcoin:" in analysis else ""
        if "ПОКУПАТЬ" in btc_line:
            btc_verdict = "ПОКУПАТЬ"
        elif "ПРОДАВАТЬ" in btc_line:
            btc_verdict = "ПРОДАВАТЬ"
        btc_reason = btc_line.split("—")[1].strip() if "—" in btc_line else btc_line
    
    # Записываем в CSV
    timestamp = datetime.now().strftime('%d.%m.%Y %H:%M')
    csv_line_sber = f"{timestamp},SBER,{moex['Цена (RUB)']},{sber_verdict},{sber_reason}\n"
    csv_line_btc = f"{timestamp},BTC,{crypto['Цена (USD)']},{btc_verdict},{btc_reason}\n"
    
    try:
        with open("decisions_log.csv", "a", encoding="utf-8") as f:
            f.write(csv_line_sber)
            f.write(csv_line_btc)
        print("✅ Вердикты сохранены в decisions_log.csv")
    except Exception as e:
        print(f"⚠️ Ошибка записи в CSV: {e}")
    
    # Отправляем в Telegram
    message = f"""
🤖 <b>Финансовый отчет</b>
📅 {datetime.now().strftime('%d.%m.%Y %H:%M')}

📈 <b>МОСБИРЖА</b>
• {moex['Компания']} ({moex['Тикер']}): {moex['Цена (RUB)']} RUB
  Изменение: {moex['Изменение, %']}% | Объем: {moex['Объем (RUB)']} RUB

🪙 <b>КРИПТА</b>
• {crypto['Актив']}: {crypto['Цена (USD)']} USD
  Изменение 24ч: {crypto['Изменение 24ч, %']}%

━━━━━━━━━━━━━━━━━━━━
🧠 <b>Анализ ИИ:</b>
{analysis}
━━━━━━━━━━━━━━━━━━━━
"""
    send_to_telegram(message)

if __name__ == "__main__":
    generate_report()
