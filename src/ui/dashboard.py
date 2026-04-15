from __future__ import annotations

import streamlit as st

from src.core.config import DB_PATH, DEFAULT_DASHBOARD_PAIRS, DEFAULT_INTERVAL
from src.data.mexc_client import fetch_account_balances
from src.data.portfolio import (
    get_pnl_by_mode,
    get_symbol_close_df,
    get_trade_history_df,
    get_trade_summary_df,
    get_virtual_balances_df,
)
from src.data.sqlite_store import SQLiteStore

st.set_page_config(page_title="Trading Monitor", layout="wide")
st.title("OpenClaw Trading Monitor")

interval = st.sidebar.text_input("Interval", value=DEFAULT_INTERVAL)
rows_limit = st.sidebar.slider("Rows per chart", min_value=100, max_value=2000, value=300, step=100)
trade_history_limit = st.sidebar.slider("Trade history rows", min_value=50, max_value=1000, value=200, step=50)
st.sidebar.caption("Pairs fixed to top-5 watchlist")

st.sidebar.markdown("---")
st.sidebar.subheader("Тестовый счет")
reset_usdt = st.sidebar.number_input("USDT для теста", min_value=0.0, value=100.0, step=10.0)
if st.sidebar.button("Обновить тестовый счет"):
    store = SQLiteStore(DB_PATH)
    store.upsert_virtual_balance("USDT", float(reset_usdt), 0)
    store.upsert_virtual_balance("BTC", 0.0, 0)
    store.upsert_virtual_balance("ETH", 0.0, 0)
    st.sidebar.success(f"Тестовый счет обновлен: USDT={float(reset_usdt):.2f}")
    st.rerun()

st.header("1) Балансы и текущие монеты")
real_balances = fetch_account_balances()
virtual_balances_df = get_virtual_balances_df(DB_PATH)

real_balances_nonzero = [b for b in real_balances if float(b.get("free", 0)) + float(b.get("locked", 0)) > 0]
real_assets_count = len(real_balances_nonzero)
test_assets_count = len(virtual_balances_df)
real_total_coins = sum(float(b.get("free", 0)) + float(b.get("locked", 0)) for b in real_balances_nonzero)
test_total_coins = float(virtual_balances_df["total"].sum()) if not virtual_balances_df.empty else 0.0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Реальных активов", real_assets_count)
c2.metric("Тестовых активов", test_assets_count)
c3.metric("Всего монет (реал)", f"{real_total_coins:.6f}")
c4.metric("Всего монет (тест)", f"{test_total_coins:.6f}")

left, right = st.columns(2)
with left:
    st.subheader("Текущие монеты на прод-балансе")
    if real_balances_nonzero:
        st.dataframe(real_balances_nonzero, use_container_width=True)
    else:
        st.info("Нет данных прод-баланса (проверьте MEXC_API_KEY / MEXC_API_SECRET)")

with right:
    st.subheader("Текущие монеты на тест-балансе")
    if not virtual_balances_df.empty:
        st.dataframe(virtual_balances_df, use_container_width=True)
    else:
        st.info("Нет тестовых балансов в БД. Можно заполнить через: python -m scripts.seed_demo")

st.header("2) История торгов + сколько куплено/продано + прибыль")
trade_summary_df = get_trade_summary_df(DB_PATH)
trade_history_df = get_trade_history_df(DB_PATH, limit=trade_history_limit)
pnl_mode_df = get_pnl_by_mode(DB_PATH)

if trade_summary_df.empty:
    st.warning("Нет записей о сделках в таблице trades")
else:
    total_real_bought = trade_summary_df[trade_summary_df["mode"] == "real"]["bought_qty"].sum()
    total_test_bought = trade_summary_df[trade_summary_df["mode"] == "test"]["bought_qty"].sum()
    total_real_sold = trade_summary_df[trade_summary_df["mode"] == "real"]["sold_qty"].sum()
    total_test_sold = trade_summary_df[trade_summary_df["mode"] == "test"]["sold_qty"].sum()

    real_pnl = 0.0
    test_pnl = 0.0
    if not pnl_mode_df.empty:
        real_row = pnl_mode_df[pnl_mode_df["mode"] == "real"]
        test_row = pnl_mode_df[pnl_mode_df["mode"] == "test"]
        real_pnl = float(real_row["pnl_total"].iloc[0]) if not real_row.empty else 0.0
        test_pnl = float(test_row["pnl_total"].iloc[0]) if not test_row.empty else 0.0

    m1, m2, m3 = st.columns(3)
    m1.metric("Куплено (real/test)", f"{float(total_real_bought):.6f} / {float(total_test_bought):.6f}")
    m2.metric("Продано (real/test)", f"{float(total_real_sold):.6f} / {float(total_test_sold):.6f}")
    m3.metric("Прибыль PnL (real/test)", f"{real_pnl:.4f} / {test_pnl:.4f}")

    st.subheader("Сводка по символам")
    st.dataframe(trade_summary_df, use_container_width=True)

st.subheader("История торгов")
if trade_history_df.empty:
    st.info("История сделок пока пустая")
else:
    st.dataframe(trade_history_df, use_container_width=True)

st.header("3) Графики 5 пар")
for pair in DEFAULT_DASHBOARD_PAIRS:
    df = get_symbol_close_df(DB_PATH, symbol=pair, interval=interval, limit=rows_limit)
    st.subheader(pair)
    if df.empty:
        st.caption("Нет данных по паре в локальной БД")
    else:
        st.line_chart(df.set_index("ts")["close_price"])
