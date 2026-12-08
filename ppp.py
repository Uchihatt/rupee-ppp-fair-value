"""What is the rupee's "fair value"? Purchasing power parity (PPP) on World Bank annual data.
Run: python ppp.py            (uses the saved data/*.json)
     python ppp.py --refresh  (re-downloads from the World Bank API)"""
import json, os, sys, urllib.request
import numpy as np
import pandas as pd
from slides import Deck, ACCENT, WARN, GOOD, MUTED, FG

OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(f"{OUT}/png", exist_ok=True)
os.makedirs(f"{OUT}/data", exist_ok=True)

SERIES = {"pak_cpi": ("PAK", "FP.CPI.TOTL"), "us_cpi": ("USA", "FP.CPI.TOTL"), "pak_fx": ("PAK", "PA.NUS.FCRF")}


def load(name):
    path = f"{OUT}/data/{name}.json"
    if "--refresh" in sys.argv or not os.path.exists(path):
        c, ind = SERIES[name]
        urllib.request.urlretrieve(f"https://api.worldbank.org/v2/country/{c}/indicator/{ind}?format=json&per_page=200", path)
    rows = json.load(open(path))[1]
    return pd.Series({int(r["date"]): r["value"] for r in rows if r["value"] is not None}).sort_index()


d = pd.DataFrame({k: load(k) for k in SERIES}).dropna()
d = d.loc[1982:]                     # rupee left the fixed dollar peg in 1982
END = int(d.index.max())
d.to_csv(f"{OUT}/data/annual.csv", index_label="year")

s = np.log(d.pak_fx)                 # log PKR per USD
p = np.log(d.pak_cpi / d.us_cpi)     # log relative price level
actual = float(d.pak_fx[END])

# 1) Fair value in END year for every possible base year
bases = range(1982, END - 9)
fair = pd.Series({b: float(np.exp(s[b] + p[END] - p[b])) for b in bases})

# 2) Forecast test: predict the change in log PKR/USD over h years
tests = {}
for h in (1, 3, 5, 10):
    z = pd.DataFrame({
        "y": s.shift(-h) - s,
        "foresight": p.shift(-h) - p,          # PPP knowing FUTURE inflation (not a forecast)
        "past_inflation": (p - p.shift(5)) / 5 * h,
        "past_fx": (s - s.shift(5)) / 5 * h,
        "no_change": 0.0,
    }).dropna()
    err = {k: float((np.expm1(z[k] - z.y)).abs().median() * 100) for k in z.columns if k != "y"}
    tests[str(h)] = {"n_windows": len(z), "median_abs_error_pct": err,
                     "corr_past_inflation": float(np.corrcoef(z.y, z.past_inflation)[0, 1])}

results = {
    "source": "World Bank WDI: FP.CPI.TOTL (PAK, USA), PA.NUS.FCRF (PAK); annual averages",
    "first_year": 1982, "end_year": END, "actual_rate": actual,
    "fair_min": float(fair.min()), "fair_min_base": int(fair.idxmin()),
    "fair_max": float(fair.max()), "fair_max_base": int(fair.idxmax()),
    "fair_by_base": {int(k): v for k, v in fair.items()},
    "n_bases": len(fair), "bases_overvalued": int((fair > actual).sum()),
    "fx_multiple": float(d.pak_fx[END] / d.pak_fx[1982]),
    "relative_price_multiple": float(np.exp(p[END] - p[1982])),
    "tests": tests,
}
json.dump(results, open(f"{OUT}/results.json", "w"), indent=1)
R = results
print({k: v for k, v in R.items() if k != "fair_by_base"})

# ------------------------- slides -------------------------
rs = lambda x: f"Rs {x:,.0f}"
deck = Deck(f"{OUT}/carousel.pdf")
deck.text("Rupee vs dollar, 1982 to %d" % END,
          "What should a dollar cost? Same formula, same data, two answers.",
          f"Rupees per dollar in {END}, the lowest and highest answers. The only thing that changed is the starting year. "
          f"The actual average rate was {rs(actual)}.",
          big=f"{R['fair_min']:,.0f} or {R['fair_max']:,.0f}", big_color=WARN)
deck.text("The idea",
          "Purchasing power parity: the currency should fall by the inflation gap.",
          "If prices rise faster in Pakistan than in the US, the rupee should weaken by about that difference.\n\n"
          "To use it you pick a year when the rate was 'fair', then roll it forward with the two inflation rates.\n\n"
          "World Bank annual data. 1982 onwards, after the fixed dollar peg ended.")


def base_plot(ax):
    ax.plot(fair.index, fair.values, color=ACCENT, lw=3)
    ax.axhline(actual, color=WARN, lw=2, ls="--")
    ax.text(1983, actual + 5, f"actual {END}: {rs(actual)}", color=WARN, fontsize=16)
    for b, dy in ((R["fair_min_base"], -17), (R["fair_max_base"], 9)):
        ax.scatter([b], [fair[b]], color=FG, s=60, zorder=3)
        ax.text(b, fair[b] + dy, f"{b}: {rs(fair[b])}", ha="left" if b < 1990 else "right", fontsize=16)
    ax.set_ylim(100, max(R["fair_max"], actual) + 45)
    ax.set_xlabel("Year assumed to be 'fair'"); ax.set_ylabel(f"Implied fair rate in {END}, Rs per US$")


deck.chart("Result 1", f"The 'fair' {END} rate depends on where you start", base_plot,
           f"{R['n_bases']} possible starting years (1982 to {END - 10}). {R['n_bases'] - R['bases_overvalued']} put the fair rate below the actual one, "
           f"{R['bases_overvalued']} put it above. Choose your year, choose your story.")


def path_plot(ax):
    ax.plot(d.index, d.pak_fx, color=FG, lw=3, label="Actual rate")
    for b, c in ((R["fair_min_base"], GOOD), (R["fair_max_base"], WARN)):
        ax.plot(d.index, np.exp(s[b] + p - p[b]), color=c, lw=2.5, label=f"PPP from {b}")
    ax.set_ylabel("Rs per US$"); ax.legend(frameon=False, labelcolor=FG, loc="upper left")


deck.chart("Result 2", "Both lines are 'PPP'", path_plot,
           f"Since 1982 the dollar's rupee price rose {R['fx_multiple']:.1f} times. The inflation gap alone accounts for "
           f"a {R['relative_price_multiple']:.1f} times rise. The two have not moved one for one.")

H = ["1", "3", "5", "10"]


def err_plot(ax):
    x = np.arange(len(H)); w = 0.27
    for j, (k, lab, c) in enumerate((("no_change", "Assume no change", MUTED),
                                     ("past_inflation", "Past 5y inflation gap", ACCENT),
                                     ("past_fx", "Past 5y rupee trend", GOOD))):
        v = [R["tests"][h]["median_abs_error_pct"][k] for h in H]
        ax.bar(x + (j - 1) * w, v, w, color=c, label=lab)
        for i in range(len(H)):
            ax.text(x[i] + (j - 1) * w, v[i] + 0.6, f"{v[i]:.0f}", ha="center", fontsize=14)
    ax.set_xticks(x); ax.set_xticklabels([f"{h} yr" for h in H])
    ax.set_ylabel("Typical (median) miss, %"); ax.legend(frameon=False, labelcolor=FG, loc="upper left")


t5 = R["tests"]["5"]["median_abs_error_pct"]
deck.chart("Result 3", "As a forecast, a lazier rule did slightly better", err_plot,
           f"Using only what was known at the time. Five years ahead: inflation gap misses by {t5['past_inflation']:.0f}%, "
           f"simply extending the rupee's own recent trend misses by {t5['past_fx']:.0f}%.")
f1, f10 = (R["tests"][h]["median_abs_error_pct"]["foresight"] for h in ("1", "10"))
deck.text("Even with a crystal ball",
          "Knowing future inflation exactly still leaves a big miss.",
          f"I gave PPP the real inflation numbers in advance.\n\nTypical miss one year ahead: {f1:.0f}%.\nTen years ahead: {f10:.0f}%.\n\n"
          "The rupee often holds still for years and then moves sharply. A smooth inflation formula cannot tell you when.")
deck.text("What to do with this",
          "Use PPP as a direction, not a price target.",
          "1. If someone quotes a 'fair value', ask which base year. Then try two others.\n\n"
          "2. In a budget or business plan, run a range of rates, not one number.\n\n"
          "3. Test any forecast against a naive rule using only data available at the time.")
deck.text("Caveats",
          "What this does not show.",
          f"Annual average official rates, not open-market rates. Data end in {END}.\n\n"
          "Dollar only, so it mixes rupee moves with the dollar's own swings. Consumer price indices measure different baskets.\n\n"
          "Overlapping windows, so the longer horizons rest on few independent periods.\n\n"
          "Not a currency view or investment advice.")
deck.save(png_dir=f"{OUT}/png")
