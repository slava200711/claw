# OpenClaw + MEXC + SQLite + Streamlit (Scaffold)

## Что есть

- Python-ядро для ingestion и оркестрации.
- MEXC public klines + приватный кошелек (по API key/secret).
- SQLite как локальное хранилище рынка, сделок и тест-балансов.
- Streamlit dashboard: текущие монеты на test/prod, история торгов, сколько куплено/продано, PnL (прибыль), графики 5 пар.
- Health endpoint (`/health`) для liveness/readiness-проверки.
- Профессиональное логирование торговли: JSON-логи + audit-файл сделок/риска.
- Трейдер в двух режимах: `test` (paper) и `prod` (реальные ордера).
- Risk-manager: лимит дневного убытка, max position size, cooldown после серии убытков, emergency stop.
- В дашборде есть кнопка "Обновить тестовый счет" (быстрый reset тестового баланса).

## Быстрый запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
python -m scripts.init_db
python -m scripts.seed_demo   # создаст тестовый кошелек с 100 USDT
python -m scripts.run_updater --once --symbol BTCUSDT --interval 1m --limit 500 --retention-days 30
python -m scripts.run_health
streamlit run src/ui/dashboard.py
```

## Трейдер: test/prod ветки

```bash
# test-ветка (paper trading)
python -m scripts.run_trader --mode test --symbol BTCUSDT --interval 1m --quantity 0.001

# prod-ветка (реальные ордера)
export ENABLE_PROD_TRADING=1
export MEXC_API_KEY=...
export MEXC_API_SECRET=...
python -m scripts.run_trader --mode prod --symbol BTCUSDT --interval 1m --quantity 0.001
```

> В `prod`-режиме ордера отправляются на биржу. Используйте только с пониманием рисков.

## Risk-manager (env)

```bash
export RISK_DAILY_LOSS_LIMIT=100
export RISK_MAX_POSITION_SIZE=0.01
export RISK_LOSS_STREAK_LIMIT=3
export RISK_COOLDOWN_SECONDS=900
export RISK_EMERGENCY_STOP=0
```

## Примеры env-конфига

```bash
export DB_PATH=/workspace/claw/data.db
export RETENTION_DAYS=30
export LOG_JSON=1
export LOG_LEVEL=INFO
export TRADE_AUDIT_LOG=/workspace/claw/logs/trade_audit.log
export HEALTH_HOST=0.0.0.0
export HEALTH_PORT=8081
export DEFAULT_DASHBOARD_PAIRS=BTCUSDT,ETHUSDT,SOLUSDT,XRPUSDT,ADAUSDT
export ENABLE_PROD_TRADING=0
```
