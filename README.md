# What should a dollar cost in rupees? PPP and its base year

**Problem.** Purchasing power parity (PPP) is often quoted as the rupee's "fair value". How much does the answer depend on choices the analyst makes, and does it forecast?

**Data.** World Bank World Development Indicators, annual, 1982-2024: consumer price index for Pakistan and the US (`FP.CPI.TOTL`), official exchange rate, period average (`PA.NUS.FCRF`). Saved in `data/`.

**Method.**
1. Fair rate in 2024 = rate in base year x growth in (Pakistan CPI / US CPI) since then, for every base year 1982-2014.
2. Forecast test over 1, 3, 5, 10 years against two naive rules, using only information available at the time.

## Results

Actual 2024 average rate: Rs 279 per US$.

| Fair rate in 2024 | Base year |
|---|---|
| Rs 129 (lowest) | 1982 |
| Rs 302 (highest) | 2001 |

31 of 33 base years put the fair rate below the actual rate, 2 above.

Median absolute forecast error, %:

| Horizon | No change | Past 5y inflation gap | Past 5y rupee trend | Inflation known in advance (not a forecast) |
|---|---|---|---|---|
| 1 year | 7.3 | 4.4 | 4.0 | 4.1 |
| 3 years | 20.7 | 12.7 | 8.5 | 9.6 |
| 5 years | 31.2 | 20.7 | 18.1 | 12.2 |
| 10 years | 46.2 | 26.8 | 23.0 | 23.1 |

PPP beats "no change" but not simple trend extrapolation.

## Run

```
pip install -r requirements.txt
python ppp.py            # add --refresh to re-download
```

## Caveats

- Annual average official rates, not open-market or month-end rates; data end in 2024 (latest US CPI in the download).
- Bilateral with the US dollar, so the dollar's own swings are included. CPI baskets differ.
- Overlapping windows; long horizons have few independent observations.
- Not a currency view or investment advice.
