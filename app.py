import streamlit as st
import pandas as pd
import requests
from io import StringIO
import altair as alt
import base64

st.set_page_config(page_title="Финансовый Директор", page_icon="🤖", layout="wide")

AVATAR_URL = "https://raw.githubusercontent.com/ttsvetkova1980-creator/fin-agent/main/avatar.png"

try:
    avatar_response = requests.get(AVATAR_URL, timeout=10)
    avatar_b64 = base64.b64encode(avatar_response.content).decode()
    avatar_html = '<img src="data:image/png;base64,' + avatar_b64 + '" width="120">'
except:
    avatar_html = "🤖"

col1, col2 = st.columns([1, 4])
with col1:
    st.markdown(avatar_html, unsafe_allow_html=True)
with col2:
    st.title("Финансовый Директор")
    st.markdown("*Автономный ИИ-агент для анализа рынка*")
st.markdown("---")

CSV_URL = "https://raw.githubusercontent.com/ttsvetkova1980-creator/fin-agent/main/decisions_log.csv"

@st.cache_data(ttl=300)
def load_data():
    try:
        response = requests.get(CSV_URL)
        response.raise_for_status()
        df = pd.read_csv(StringIO(response.text))
        return df
    except Exception as e:
        st.error("Не удалось загрузить данные")
        return pd.DataFrame()

df = load_data()

if df.empty:
    st.warning("Пока нет данных. Агент ещё не запускался.")
    st.stop()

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

st.subheader("📈 Динамика цен")
col1, col2 = st.columns(2)

with col1:
    st.markdown("**SBER**")
    sber_df = df[df['Тикер'] == 'SBER'].copy()
    if not sber_df.empty:
        chart_sber = alt.Chart(sber_df).mark_line(point=True).encode(
            x=alt.X('Дата:N', title='Дата'),
            y=alt.Y('Цена:Q', title='Цена (RUB)'),
            tooltip=['Дата', 'Цена', 'Вердикт']
        ).properties(height=250)
        st.altair_chart(chart_sber, use_container_width=True)

with col2:
    st.markdown("**BTC**")
    btc_df = df[df['Тикер'] == 'BTC'].copy()
    if not btc_df.empty:
        chart_btc = alt.Chart(btc_df).mark_line(point=True, color='orange').encode(
            x=alt.X('Дата:N', title='Дата'),
            y=alt.Y('Цена:Q', title='Цена (USD)'),
            tooltip=['Дата', 'Цена', 'Вердикт']
        ).properties(height=250)
        st.altair_chart(chart_btc, use_container_width=True)

st.markdown("---")

st.subheader("🎯 Распределение вердиктов")
col1, col2 = st.columns(2)

with col1:
    st.markdown("**SBER**")
    sber_verdicts = sber_df['Вердикт'].value_counts().reset_index()
    sber_verdicts.columns = ['Вердикт', 'Количество']
    chart_sber_v = alt.Chart(sber_verdicts).mark_bar().encode(
        x=alt.X('Вердикт:N', title='Вердикт'),
        y=alt.Y('Количество:Q', title='Количество'),
        color=alt.Color('Вердикт:N', scale=alt.Scale(
            domain=['ПОКУПАТЬ', 'ДЕРЖАТЬ', 'ПРОДАВАТЬ'],
            range=['green', 'blue', 'red']
        )),
        tooltip=['Вердикт', 'Количество']
    ).properties(height=200)
    st.altair_chart(chart_sber_v, use_container_width=True)

with col2:
    st.markdown("**BTC**")
    btc_verdicts = btc_df['Вердикт'].value_counts().reset_index()
    btc_verdicts.columns = ['Вердикт', 'Количество']
    chart_btc_v = alt.Chart(btc_verdicts).mark_bar().encode(
        x=alt.X('Вердикт:N', title='Вердикт'),
        y=alt.Y('Количество:Q', title='Количество'),
        color=alt.Color('Вердикт:N', scale=alt.Scale(
            domain=['ПОКУПАТЬ', 'ДЕРЖАТЬ', 'ПРОДАВАТЬ'],
            range=['green', 'blue', 'red']
        )),
        tooltip=['Вердикт', 'Количество']
    ).properties(height=200)
    st.altair_chart(chart_btc_v, use_container_width=True)

st.markdown("---")

st.subheader("🔍 Фильтр по активу")
ticker = st.selectbox("Выберите актив:", ["Все", "SBER", "BTC"])

if ticker == "Все":
    st.dataframe(df, use_container_width=True, hide_index=True)
else:
    filtered = df[df['Тикер'] == ticker]
    st.dataframe(filtered, use_container_width=True, hide_index=True)

st.markdown("---")

st.subheader("🎯 Последнее решение Директора")
last_sber = df[df['Тикер'] == 'SBER'].iloc[-1] if not df[df['Тикер'] == 'SBER'].empty else None
last_btc = df[df['Тикер'] == 'BTC'].iloc[-1] if not df[df['Тикер'] == 'BTC'].empty else None

col1, col2 = st.columns(2)
with col1:
    if last_sber is not None:
        date_sber = last_sber['Дата']
        price_sber = last_sber['Цена']
        verdict_sber = last_sber['Вердикт']
        reason_sber = last_sber['Причина']
        st.markdown("**SBER** (" + str(date_sber) + ")")
        st.markdown("Цена: **" + str(price_sber) + "**")
        if verdict_sber == 'ПОКУПАТЬ':
            st.success("Вердикт: " + verdict_sber)
        elif verdict_sber == 'ПРОДАВАТЬ':
            st.error("Вердикт: " + verdict_sber)
        else:
            st.info("Вердикт: " + verdict_sber)
        st.caption(reason_sber)
with col2:
    if last_btc is not None:
        date_btc = last_btc['Дата']
        price_btc = last_btc['Цена']
        verdict_btc = last_btc['Вердикт']
        reason_btc = last_btc['Причина']
        st.markdown("**BTC** (" + str(date_btc) + ")")
        st.markdown("Цена: **" + str(price_btc) + "**")
        if verdict_btc == 'ПОКУПАТЬ':
            st.success("Вердикт: " + verdict_btc)
        elif verdict_btc == 'ПРОДАВАТЬ':
            st.error("Вердикт: " + verdict_btc)
        else:
            st.info("Вердикт: " + verdict_btc)
        st.caption(reason_btc)
