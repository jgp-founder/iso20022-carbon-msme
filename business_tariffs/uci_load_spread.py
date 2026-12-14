"""Meralco within-class spread on measured load (added in v1.12.0).

Applies the October 2026 Meralco business schedule (meralco_bill.py) to every client-month of
UCI ElectricityLoadDiagrams20112014 (Trindade, 2015; CC BY 4.0; 370 Portuguese clients,
15-minute kW; not redistributed, place LD2011_2014.txt in data/uci_load/). Billing demand is
taken as the month's highest 15-minute reading (an assumption). Clients are placed in a class
by their median monthly peak in the year. Portuguese load shapes are not Philippine ones.
Output: output/uci_load_spread_meralco_oct2026.csv
Usage: python -I business_tariffs/uci_load_spread.py data/uci_load/LD2011_2014.txt
"""
import csv, pathlib, sys
import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from meralco_bill import bill  # noqa: E402

CLASSES = {"GS-B": ("GSB", 5, 40), "GP medium secondary": ("GP_MED_SEC", 40, 200)}


def monthly(path):
    d = pd.read_csv(path, sep=";", decimal=",", index_col=0, parse_dates=True, dtype=None)
    d = d.astype("float32")
    d.index = d.index - pd.Timedelta(minutes=15)  # stamp marks the end of the interval
    g = d.groupby(d.index.to_period("M"))
    kwh, peak = g.sum() / 4.0, g.max()
    zero = (d == 0).groupby(d.index.to_period("M")).mean()
    hours = pd.Series(g.size() / 4.0, index=kwh.index)
    started = (kwh > 0).cumsum() > 1  # drop months before and including the first one
    ok = started & (zero < 0.05) & (kwh > 0)
    return kwh.where(ok), peak.where(ok), hours


def main(path):
    kwh, peak, hours = monthly(path)
    rows = []
    for year in (2012, 2013, 2014):
        k, p = kwh[kwh.index.year == year], peak[peak.index.year == year]
        h = hours[hours.index.year == year]
        full = k.notna().sum() == 12
        med = p.median()
        for label, (cls, lo, hi) in CLASSES.items():
            ids = [c for c in k.columns if full[c] and lo <= med[c] < hi]
            if not ids:
                continue
            kk, pp = k[ids].to_numpy(float), p[ids].to_numpy(float)  # months x clients
            b = np.array([[bill(cls, x, y)[0] for x, y in zip(r, s)] for r, s in zip(kk, pp)])
            eff = b / kk
            R = np.median(eff)
            e = eff / R - 1
            lf = kk / (pp * h.to_numpy()[:, None])
            annual = b.sum(0) / R / kk.sum(0) - 1
            rows.append({
                "year": year, "class": label, "clients": len(ids), "client_months": kk.size,
                "load_factor_p5": round(100 * np.percentile(lf, 5), 1),
                "load_factor_median": round(100 * np.median(lf), 1),
                "load_factor_p95": round(100 * np.percentile(lf, 95), 1),
                "class_median_rate": round(float(R), 3),
                "mape_month_pct": round(100 * np.mean(np.abs(e)), 2),
                "equivalent_uniform_w_pct": round(200 * np.mean(np.abs(e)), 1),
                "error_p5_pct": round(100 * np.percentile(e, 5), 1),
                "error_p95_pct": round(100 * np.percentile(e, 95), 1),
                "mape_client_year_pct": round(100 * np.mean(np.abs(annual)), 2),
            })
    out = HERE.parent / "output" / "uci_load_spread_meralco_oct2026.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(pd.DataFrame(rows).T.to_string())


if __name__ == "__main__":
    main(sys.argv[1])
