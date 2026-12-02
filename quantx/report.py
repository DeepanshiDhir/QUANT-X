import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

COLORS = ["#52657a", "#00756b", "#a44713"]


def save_chart(ax, path, title, ylabel):
    ax.set_title(title, loc="left", fontweight="bold")
    ax.set_ylabel(ylabel)
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    ax.figure.savefig(path, dpi=150, bbox_inches="tight", pad_inches=0.25)
    plt.close(ax.figure)


def write_report(folder, backtest, summary, weights, risk, sensitivity, historical):
    folder.mkdir(exist_ok=True)

    growth = (1 + backtest).cumprod() * 100
    ax = growth.plot(figsize=(9, 4), color=COLORS, linewidth=2)
    ax.axhline(100, color="#777777", linestyle="--", linewidth=1)
    ax.set_xlabel("Evaluation date")
    save_chart(ax, folder / "growth.png", "Growth of an initial 100", "Portfolio value")

    allocation = weights.copy()
    allocation.index = allocation.index.str.removesuffix(".NS")
    ax = allocation.plot.bar(figsize=(9, 4), color=COLORS, rot=35)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    save_chart(ax, folder / "allocations.png", "Latest allocation by stock", "Portfolio weight")

    ax = sensitivity.plot.bar(figsize=(9, 4), color=COLORS, rot=0)
    ax.set_xticklabels(["Baseline", "Shorter lookback", "Slower updates"])
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    save_chart(ax, folder / "robustness.png", "Returns under three backtest settings", "Cumulative return")

    performance_table = summary.to_html(formatters={
        "Cumulative return": "{:.2%}".format,
        "Annualized volatility": "{:.2%}".format,
        "Sharpe ratio": "{:.3f}".format,
    })
    risk_table = risk.to_html(float_format="{:.2%}".format)
    sensitivity_table = sensitivity.to_html(float_format="{:.2%}".format)
    historical_table = historical.to_html(float_format="{:.2%}".format)

    (folder / "index.html").write_text(f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Quant-X results</title>
<style>
body {{ font: 1rem/1.55 system-ui, sans-serif; color: #182b36; background: #f5f7f8; margin: 0; }}
main {{ max-width: 900px; margin: auto; padding: 2rem 1rem 4rem; }}
h1 {{ font-size: 2.4rem; margin-bottom: .25rem; }}
nav a {{ display: inline-block; margin: .2rem 1rem .2rem 0; color: #00685e; }}
section {{ background: white; padding: 1.25rem; margin: 1.5rem 0; border: 1px solid #dde4e8; border-radius: .5rem; }}
h2 {{ margin-top: 0; }}
img {{ display: block; width: 100%; height: auto; }}
.table {{ overflow-x: auto; }}
table {{ width: 100%; border-collapse: collapse; border: 0; font-variant-numeric: tabular-nums; }}
th, td {{ border: 0; border-bottom: 1px solid #dde4e8; padding: .65rem; text-align: right; }}
thead {{ background: #edf3f5; }}
tbody th {{ text-align: left; }}
</style>
<main>
<h1>Quant-X results</h1>
<p>Three portfolio strategies across ten NSE stocks. The walk-forward evaluation
ran from {backtest.index[0]:%d %b %Y} to {backtest.index[-1]:%d %b %Y}.
The simulation recalculates target weights every 21 trading days, applies those weights
daily within each block, and excludes trading costs.</p>
<nav aria-label="Report sections">
<a href="#performance">Performance</a><a href="#allocation">Allocation</a>
<a href="#risk">Risk and stress</a><a href="#robustness">Robustness</a>
</nav>
<section id="performance">
<h2>How did the strategies perform?</h2>
<p>The chart shows how an initial 100 units of money would have grown.
The table compares the total gain, the size of daily swings on an annual scale,
and return above the assumed 6% annual risk-free rate per unit of volatility.</p>
<img src="growth.png" alt="Line chart comparing portfolio growth for Equal Weight, GMV, and Max Sharpe">
<div class="table">{performance_table}</div>
<p>Max Sharpe had the highest cumulative return and the largest daily swings.
GMV had the lowest annualized volatility.</p>
</section>
<section id="allocation">
<h2>Where did each strategy allocate its money?</h2>
<p>These are the weights estimated from the latest training window. Equal Weight gives
every stock 10%. GMV targets the lowest estimated variance, and Max Sharpe
targets the highest estimated excess return per unit of volatility.</p>
<img src="allocations.png" alt="Grouped bars showing the most recent weight of each stock by strategy">
</section>
<section id="risk">
<h2>How exposed were the latest allocations to losses?</h2>
<p>One-day historical VaR shows the loss threshold for roughly the worst 5% of days in
the sample. The remaining rows show signed returns under specific shocks or
historical periods. Negative figures indicate losses.</p>
<div class="table">{risk_table}</div>
<h3>Walk-forward returns during historical stress periods</h3>
<p>These figures use the weights estimated at the time and cover the trading days
that overlap the evaluation period.</p>
<div class="table">{historical_table}</div>
</section>
<section id="robustness">
<h2>How much did the settings affect returns?</h2>
<p>Each run uses the same evaluation dates. The shorter lookback uses 126 trading days
of training data. The slower schedule updates target weights every 42 trading days.
The baseline uses 252 training days and updates every 21 trading days.</p>
<img src="robustness.png" alt="Grouped bars comparing strategy returns under three backtest settings">
<div class="table">{sensitivity_table}</div>
<p>Max Sharpe returned {sensitivity["Max Sharpe"].iloc[0]:.2%} in the baseline and
{sensitivity["Max Sharpe"].iloc[1]:.2%} with the shorter lookback. The same market
dates produced different results because the strategy used a different window to estimate weights.</p>
</section>
</main>
</html>
""", encoding="utf-8")
