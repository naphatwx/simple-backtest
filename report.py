"""
HTML report generation for a backtest run.

Builds a self-contained HTML file (inline CSS + Bokeh JS) with key metrics,
the full stats table, an interactive price/equity chart, and the trade list.
"""

from datetime import timedelta

import pandas as pd
from bokeh.embed import components
from bokeh.resources import INLINE


def _fmt(value):
    """Human-friendly formatting for a single stat value."""
    if isinstance(value, float):
        return f"{value:,.2f}"
    if isinstance(value, (pd.Timestamp,)):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, (pd.Timedelta, timedelta)):
        return str(value).split(".")[0]
    return str(value)


# Headline metrics shown as cards. (stat key, label, suffix)
_CARDS = [
    ("Return [%]", "Strategy Return", "%"),
    ("Buy & Hold Return [%]", "Buy & Hold", "%"),
    ("Sharpe Ratio", "Sharpe Ratio", ""),
    ("Max. Drawdown [%]", "Max Drawdown", "%"),
    ("# Trades", "Trades", ""),
    ("Win Rate [%]", "Win Rate", "%"),
]


def _cards_html(stats):
    cells = []
    for key, label, suffix in _CARDS:
        if key not in stats.index:
            continue
        raw = stats[key]
        val = f"{raw:,.2f}{suffix}" if isinstance(raw, float) else f"{raw}{suffix}"
        cls = ""
        if isinstance(raw, (int, float)) and key not in ("# Trades",):
            cls = " pos" if raw >= 0 else " neg"
        cells.append(
            f'<div class="card"><div class="card-label">{label}</div>'
            f'<div class="card-value{cls}">{val}</div></div>'
        )
    return "\n".join(cells)


def _stats_table_html(stats):
    rows = []
    for key, value in stats.items():
        if key.startswith("_"):  # skip internal objects
            continue
        rows.append(f"<tr><th>{key}</th><td>{_fmt(value)}</td></tr>")
    return "\n".join(rows)


def _trades_table_html(stats):
    trades = stats.get("_trades")
    if trades is None or len(trades) == 0:
        return "<p class='muted'>No trades.</p>"

    cols = [c for c in ["EntryTime", "ExitTime", "Size", "EntryPrice",
                        "ExitPrice", "PnL", "ReturnPct"] if c in trades.columns]
    df = trades[cols].copy()

    head = "".join(f"<th>{c}</th>" for c in cols)
    body = []
    for _, r in df.iterrows():
        tds = []
        for c in cols:
            v = r[c]
            if c == "ReturnPct" and isinstance(v, (int, float)):
                cls = "pos" if v >= 0 else "neg"
                tds.append(f'<td class="{cls}">{v * 100:,.2f}%</td>')
            elif isinstance(v, float):
                tds.append(f"<td>{v:,.2f}</td>")
            elif isinstance(v, pd.Timestamp):
                tds.append(f"<td>{v.strftime('%Y-%m-%d')}</td>")
            else:
                tds.append(f"<td>{v}</td>")
        body.append("<tr>" + "".join(tds) + "</tr>")
    return (f"<table class='trades'><thead><tr>{head}</tr></thead>"
            f"<tbody>{''.join(body)}</tbody></table>")


_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{ticker} — Backtest Report</title>
{bokeh_resources}
<style>
  :root {{ --bg:#0f1117; --panel:#181b24; --line:#262a36; --txt:#e6e8ee;
           --muted:#8b90a0; --accent:#4f8cff; --pos:#2ecc71; --neg:#ff5c5c; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--txt);
          font:15px/1.5 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif; }}
  .wrap {{ max-width:1100px; margin:0 auto; padding:32px 20px 64px; }}
  h1 {{ margin:0 0 4px; font-size:26px; }}
  .sub {{ color:var(--muted); margin-bottom:28px; }}
  .cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
            gap:14px; margin-bottom:32px; }}
  .card {{ background:var(--panel); border:1px solid var(--line);
           border-radius:12px; padding:16px 18px; }}
  .card-label {{ color:var(--muted); font-size:12px; text-transform:uppercase;
                 letter-spacing:.04em; }}
  .card-value {{ font-size:24px; font-weight:600; margin-top:6px; }}
  .pos {{ color:var(--pos); }}
  .neg {{ color:var(--neg); }}
  h2 {{ font-size:18px; margin:36px 0 14px; border-bottom:1px solid var(--line);
        padding-bottom:8px; }}
  .chart {{ background:var(--panel); border:1px solid var(--line);
            border-radius:12px; padding:8px; overflow:auto; }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  .stats {{ display:grid; grid-template-columns:1fr 1fr; gap:0 32px; }}
  .stats th, .stats td {{ text-align:left; padding:7px 0;
                          border-bottom:1px solid var(--line); }}
  .stats th {{ color:var(--muted); font-weight:500; }}
  .stats td {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .trades th, .trades td {{ padding:8px 10px; border-bottom:1px solid var(--line);
                            text-align:right; font-variant-numeric:tabular-nums; }}
  .trades th {{ color:var(--muted); font-weight:500; }}
  .trades th:first-child, .trades td:first-child {{ text-align:left; }}
  .muted {{ color:var(--muted); }}
  footer {{ margin-top:40px; color:var(--muted); font-size:12px; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>{ticker} — MA Crossover Backtest</h1>
  <div class="sub">{start} → {end} &nbsp;·&nbsp; generated {generated}</div>

  <div class="cards">{cards}</div>

  <h2>Equity &amp; Price Chart</h2>
  <div class="chart">{chart_div}</div>

  <h2>Full Statistics</h2>
  <table class="stats"><tbody>{stats_rows}</tbody></table>

  <h2>Trades</h2>
  {trades_table}

  <footer>Built with backtesting.py · for research/education only, not investment advice.</footer>
</div>
{chart_script}
</body>
</html>"""


def generate_report(stats, fig, ticker, start, end, generated, out_path):
    """Render the backtest into a standalone HTML file at out_path."""
    script, div = components(fig)
    html = _TEMPLATE.format(
        ticker=ticker,
        start=start,
        end=end,
        generated=generated,
        bokeh_resources=INLINE.render(),
        cards=_cards_html(stats),
        chart_div=div,
        chart_script=script,
        stats_rows=_stats_table_html(stats),
        trades_table=_trades_table_html(stats),
    )
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return out_path
