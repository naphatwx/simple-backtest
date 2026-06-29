# Simple Backtest — MA Crossover

A minimal trading-strategy backtest using [`backtesting.py`](https://kernc.github.io/backtesting.py/)
and free price data from `yfinance`. Strategy: short SMA crossing the long SMA.

## Setup

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

## Run

```bash
python ma_crossover.py          # default ticker: AAPL
python ma_crossover.py MSFT     # any Yahoo Finance symbol
```

Prints performance stats to the console and generates a self-contained HTML
report at `reports/<TICKER>_report.html`, then opens it in your browser. The
report has headline metric cards, the full statistics table, the trade list,
and an interactive price/equity chart — all embedded, so it works offline.

## Tune the strategy

- **Change windows**: edit `n1` (short) and `n2` (long) in `MaCross`.
- **Optimize**: replace `bt.run()` with the snippet below to search for the best pair.

```python
stats = bt.optimize(n1=range(5, 20, 5), n2=range(20, 60, 10), maximize="Sharpe Ratio")
```

## Beginner traps to avoid

- **Overfitting** — tuning until the curve looks perfect on past data won't hold in the future.
- **Lookahead bias** — never use data the strategy couldn't have known at decision time.
- **Survivorship bias** — testing only on stocks that still exist hides the losers.
- Always include realistic `commission` (and ideally slippage).
