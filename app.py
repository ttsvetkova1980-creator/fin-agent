import streamlit as st
import pandas as pd
import requests
from io import StringIO

st.set_page_config(page_title="Финансовый Директор", page_icon="🤖", layout="wide")

# Заголовок
st.title("🤖 Финансовый Директор")
st.markdown("*Автономный ИИ-агент для анализа рынка*")
st.markdown("---")

# Загрузка данных с GitHub
CSV_URL = "https://raw.githubusercontent.com/ttsvetkova1980-creator/fin-agent/main/decisions_log.csv"

@st.cache_data(ttl=300)  # кэш на 5 минут
def load_data():
    try:
        response = requests.get(CSV_URL)
        response.raise_for_status()
        df = pd.read_csv(StringIO(response.text))
        return df
    except Exception as e:
        st.error(f"Не удалось загрузить данные: {e}")
        return pd.DataFrame()

df = load_data()

if df.empty:
    st.warning("Пока нет данных. Агент ещё не запускался.")
    st.stop()

# Статистика
st.subheader("📊 Общая статистика")
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Всего решений", len(df))
with col2:
    sber_count = len(df[df['Тикер'] == 'SBER'])
    st.metric("По SBER", sber_count)
with col3:
    btc_count = len(df[df['Тикер'] == 'BTC'])
    st.metric("По BTC", btc_count)

st.markdown("---")

# Фильтр по тику
st.subheader("🔍 Фильтр по активу")
ticker = st.selectbox("Выберите актив:", ["Все", "SBER", "BTC"])

if ticker == "Все":
    st.dataframe(df, use_container_width=True, hide_index=True)
else:
    filtered = df[df['Тикер'] == ticker]
    st.dataframe(filtered, use_container_width=True, hide_index=True)

st.markdown("---")

# Последнее решение
st.subheader("🎯 Последнее решение Директора")
last_sber = df[df['Тикер'] == 'SBER'].iloc[-1] if not df[df['Тикер'] == 'SBER'].empty else None
last_btc = df[df['Тикер'] == 'BTC'].iloc[-1] if not df[df['Тикер'] == 'BTC'].empty else None

col1, col2 = st.columns(2)
with col1:
    if last_sber is not None:
        st.markdown(f"**SBER** ({last_sber['Дата']})")
        st.markdown(f"Цена: **{last_sber['Цена']}**")
        verdict = last_sber['Вердикт']
        if verdict == 'ПОКУПАТЬ':
            st.success(f"Вердикт: {verdict}")
        elif verdict == 'ПРОДАВАТЬ':
            st.error(f"Вердикт: {verdict}")
        else:
            st.info(f"Вердикт: {verdict}")
        st.caption(last_sber['Причина'])
with col2:
    if last_btc is not None:
        st.markdown(f"**BTC** ({last_btc['Дата']})")
        st.markdown(f"Цена: **{last_btc['Цена']}**")
        verdict = last_btc['Вердикт']
        if verdict == 'ПОКУПАТЬ':
            st.success(f"Вердикт: {verdict}")
        elif verdict == 'ПРОДАВАТЬ':
            st.error(f"Вердикт: {verdict}")
        else:
            st.info(f"Вердикт: {verdict}")
        st.caption(last_btc['Причина'])
