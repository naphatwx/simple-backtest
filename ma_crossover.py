"""
Moving Average Crossover backtest — the "Hello World" of trading strategies.

Buy when the short SMA crosses above the long SMA; close when it crosses back below.
Run: python ma_crossover.py [TICKER]   (default: AAPL)
"""

import sys
import webbrowser
from datetime import datetime
from pathlib import Path

import yfinance as yf
from backtesting import Backtest, Strategy
from backtesting.lib import crossover

from report import generate_report


def SMA(values, n):
    """Simple moving average over n periods."""
    return values.rolling(n).mean()


class MaCross(Strategy):
    n1 = 10  # short window
    n2 = 30  # long window

    def init(self):
        close = self.data.Close.s
        self.sma1 = self.I(SMA, close, self.n1)
        self.sma2 = self.I(SMA, close, self.n2)

    def next(self):
        if crossover(self.sma1, self.sma2):
            self.buy()
        elif crossover(self.sma2, self.sma1):
            self.position.close()


def load_data(ticker, start="2020-01-01", end="2024-12-31"):
    data = yf.download(
        ticker, start=start, end=end,
        auto_adjust=True, multi_level_index=False, progress=False,
    )
    if data.empty:
        raise SystemExit(f"No data for '{ticker}'. Check the symbol or date range.")
    return data


def main():
    ticker = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    start, end = "2020-01-01", "2024-12-31"
    data = load_data(ticker, start, end)

    bt = Backtest(data, MaCross, cash=10_000, commission=0.002, finalize_trades=True)
    stats = bt.run()
    print(stats)

    # Bokeh chart object, without opening or writing its own file.
    fig = bt.plot(open_browser=False, results=stats)

    out_dir = Path(__file__).parent / "reports"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"{ticker}_report.html"
    generate_report(
        stats, fig, ticker, start, end,
        datetime.now().strftime("%Y-%m-%d %H:%M"), out_path,
    )
    print(f"\nReport written to: {out_path}")
    webbrowser.open(out_path.resolve().as_uri())


if __name__ == "__main__":
    main()
