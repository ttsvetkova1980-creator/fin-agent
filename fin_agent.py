import requests
import urllib3
import os
import time
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ================= НАСТРОЙКИ =================
# Ключи читаются только из GitHub Secrets
PLUSVIBE_KEY = os.environ.get("PLUSVIBE_KEY")
PLUSVIBE_URL = "https://plusvibeapi.ru/v1/chat/completions"
MODEL = "deepseek-v4.1-flash"

TG_BOT_TOKEN = os.environ.get("TG_BOT_TOKEN")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID")
# =============================================


def get_moex_data(ticker: str) -> dict:
    url = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.json"
    try:
        r = requests.get(url, verify=False, timeout=15).json()
        md_c = r['marketdata']['columns']
        md_d = r['marketdata']['data'][0]
        sc_c = r['securities']['columns']
        sc_d = r['securities']['data'][0]
        return {
            "Тикер": ticker,
            "Компания": sc_d[sc_c.index('SHORTNAME')],
            "Цена (RUB)": md_d[md_c.index('LAST')],
            "Изменение, %": md_d[md_c.index('LASTTOPREVPRICE')],
            "Объем (RUB)": f"{int(md_d[md_c.index('VALTODAY')]):,}"
        }
    except Exception as e:
        return {
            "Тикер": ticker,
            "Компания": "Ошибка",
            "Цена (RUB)": str(e),
            "Изменение, %": "-",
            "Объем (RUB)": "-"
        }


def get_crypto_data(coin_id: str = 'bitcoin') -> dict:
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd&include_24hr_change=true"
    try:
        time.sleep(2)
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
2. {moex['Тикер']}: [ПОКУПАТЬ/ДЕРЖАТЬ/ПРОДАВАТЬ] — причина.
3. {crypto['Актив']}: [ПОКУПАТЬ/ДЕРЖАТЬ/ПРОДАВАТЬ] — причина.
Будь краток, без воды."""

    headers = {
        "Authorization": f"Bearer {PLUSVIBE_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3
    }
    try:
        r = requests.post(PLUSVIBE_URL, headers=headers, json=payload, timeout=60)
        r.raise_for_status()
        return r.json()['choices'][0]['message']['content']
    except Exception as e:
        return f"⚠️ Ошибка ИИ: {e}"


def parse_verdicts(analysis):
    """Извлекает вердикты из текста анализа"""
    sber_verdict = "ДЕРЖАТЬ"
    sber_reason = "анализ недоступен"
    btc_verdict = "ДЕРЖАТЬ"
    btc_reason = "анализ недоступен"

    # Ищем строку про SBER
    for line in analysis.split('\n'):
        if 'SBER' in line or 'Сбербанк' in line:
            if 'ПОКУПАТЬ' in line:
                sber_verdict = "ПОКУПАТЬ"
            elif 'ПРОДАВАТЬ' in line:
                sber_verdict = "ПРОДАВАТЬ"
            elif 'ДЕРЖАТЬ' in line:
                sber_verdict = "ДЕРЖАТЬ"
            if '—' in line:
                sber_reason = line.split('—', 1)[1].strip()
            elif '-' in line:
                sber_reason = line.split('-', 1)[1].strip()
            else:
                sber_reason = line.split(':', 1)[1].strip() if ':' in line else line
            break

    # Ищем строку про Bitcoin
    for line in analysis.split('\n'):
        if 'Bitcoin' in line or 'Биткоин' in line or 'BTC' in line:
            if 'ПОКУПАТЬ' in line:
                btc_verdict = "ПОКУПАТЬ"
            elif 'ПРОДАВАТЬ' in line:
                btc_verdict = "ПРОДАВАТЬ"
            elif 'ДЕРЖАТЬ' in line:
                btc_verdict = "ДЕРЖАТЬ"
            if '—' in line:
                btc_reason = line.split('—', 1)[1].strip()
            elif '-' in line:
                btc_reason = line.split('-', 1)[1].strip()
            else:
                btc_reason = line.split(':', 1)[1].strip() if ':' in line else line
            break

    return sber_verdict, sber_reason, btc_verdict, btc_reason


def save_to_csv(moex, crypto, sber_verdict, sber_reason, btc_verdict, btc_reason):
    """Сохраняет вердикты в CSV файл"""
    timestamp = datetime.now().strftime('%d.%m.%Y %H:%M')

    # Экранируем запятые в причинах
    sber_reason_safe = sber_reason.replace(',', ';')
    btc_reason_safe = btc_reason.replace(',', ';')

    csv_line_sber = f"{timestamp},SBER,{moex['Цена (RUB)']},{sber_verdict},{sber_reason_safe}\n"
    csv_line_btc = f"{timestamp},BTC,{crypto['Цена (USD)']},{btc_verdict},{btc_reason_safe}\n"

    try:
        with open("decisions_log.csv", "a", encoding="utf-8") as f:
            f.write(csv_line_sber)
            f.write(csv_line_btc)
        print("✅ Вердикты сохранены в decisions_log.csv")
        print(f"   SBER: {sber_verdict} — {sber_reason_safe}")
        print(f"   BTC:  {btc_verdict} — {btc_reason_safe}")
    except Exception as e:
        print(f"⚠️ Ошибка записи в CSV: {e}")


def send_to_telegram(text):
    url = f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "HTML"}
    try:
        r = requests.post(url, json=payload, timeout=15)
        r.raise_for_status()
        print("✅ Отчет отправлен в Telegram!")
    except Exception as e:
        print(f"⚠️ Ошибка отправки в Telegram: {e}")


def check_access():
    """Проверяет, что скрипт запущен для правильного чата"""
    if not TG_CHAT_ID or not TG_BOT_TOKEN:
        raise ValueError("❌ Telegram токен или chat_id не настроены")
    print(f"🔒 Проверка доступа: chat_id = {TG_CHAT_ID}")

def generate_report():
    print(f"🤖 Финансовый агент... {datetime.now().strftime('%d.%m.%Y %H:%M')}\n")
    check_access()
    print("📡 Сбор данных...")
    moex = get_moex_data("SBER")
    crypto = get_crypto_data("bitcoin")
    print("🧠 Нейросеть анализирует...")
    analysis = analyze_with_ai(moex, crypto)

    # Парсим вердикты
    print("\n📝 Парсинг вердиктов...")
    sber_verdict, sber_reason, btc_verdict, btc_reason = parse_verdicts(analysis)
    print(f"   SBER: {sber_verdict}")
    print(f"   BTC:  {btc_verdict}")

    # Сохраняем в CSV
    print("\n💾 Сохранение в CSV...")
    save_to_csv(moex, crypto, sber_verdict, sber_reason, btc_verdict, btc_reason)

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
