"""Empirical within-class spread of effective rates, Meralco October 2026 (added after v1.4.0).

Method C prices a business payment at the utility's class rate. Its error is the spread of
the effective rate (total bill / kWh) around that class rate. For Meralco the bill is
rebuilt from the Summary Schedule of Rates (meralco_bill.py) over a grid of consumption
(GS-A) or demand and load factor (GS-B, GP medium secondary). The class rate is the median
effective rate over the grid. With T/R - 1 = e, MAPE_C = E|e|; for a uniform spread +/-w this
equals w/2, so the equivalent w is 2 x MAPE_C. This covers load-driven variation only (no
supplier discounts, billing adjustments or unpublished surcharges), so it is a lower bound.
The load-factor range is an assumption, so the two demand-charge classes are also recomputed
over other ranges.
Outputs: output/within_class_spread_meralco_oct2026.csv
         output/within_class_spread_ranges_meralco_oct2026.csv
Usage: python business_tariffs/within_class_spread.py   (run from the repository root or this folder)
"""
import csv, json, pathlib, sys
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from meralco_bill import bill  # noqa: E402

H = 730  # hours per month
# Load-factor ranges tested for the classes with demand charges; (0.2, 0.5) is the main case.
LOAD_RANGES = [(0.3, 0.5), (0.4, 0.8), (0.2, 0.4), (0.2, 0.5), (0.15, 0.6), (0.1, 0.8)]


def demand_grid(kw_lo, kw_hi, lf_lo=0.2, lf_hi=0.5):
    return [(kw * H * lf, kw) for kw in np.linspace(kw_lo, kw_hi, 40)
            for lf in np.linspace(lf_lo, lf_hi, 61)]


GRIDS = {
    "GS-A, 200-500 kWh": ("GSA", [(k, 0.0) for k in np.linspace(200, 500, 61)]),
    "GS-B, 5-40 kW, 20-50% load": ("GSB", demand_grid(5, 40)),
    "GP medium secondary, 40-200 kW, 20-50% load": ("GP_MED_SEC", demand_grid(40, 200)),
}


def spread(cls, pts):
    """Median effective rate, MAPE_C around it, and the 5th and 95th percentile errors."""
    eff = np.array([bill(cls, k, kw)[0] / k for k, kw in pts])
    e = eff / np.median(eff) - 1
    return (float(np.median(eff)), 100 * np.mean(np.abs(e)),
            100 * np.percentile(e, 5), 100 * np.percentile(e, 95))

def main():
    rows = []
    for label, (cls, pts) in GRIDS.items():
        med, mape, p5, p95 = spread(cls, pts)
        rows.append([label, len(pts), round(med, 3), round(mape, 2), round(2 * mape, 1),
                     round(p5, 1), round(p95, 1)])
    path = ROOT / "output" / "within_class_spread_meralco_oct2026.csv"
    with open(path, "w", newline="") as f:
        cw = csv.writer(f)
        cw.writerow(["class_and_grid", "n_points", "class_median_rate_php_per_kwh", "mape_c_pct",
                     "equivalent_uniform_w_pct", "p5_error_pct", "p95_error_pct"])
        cw.writerows(rows)
    for r in rows:
        print(*r, sep=" | ")
    ranges = []
    for label, cls, kw_lo, kw_hi in [("GS-B, 5-40 kW", "GSB", 5, 40),
                                     ("GP medium secondary, 40-200 kW", "GP_MED_SEC", 40, 200)]:
        for lo, hi in LOAD_RANGES:
            pts = demand_grid(kw_lo, kw_hi, lo, hi)
            med, mape, p5, p95 = spread(cls, pts)
            ranges.append([label, round(100 * lo), round(100 * hi), len(pts), round(med, 3),
                           round(mape, 2), round(2 * mape, 1), round(p5, 1), round(p95, 1)])
    with open(ROOT / "output" / "within_class_spread_ranges_meralco_oct2026.csv", "w", newline="") as f:
        cw = csv.writer(f)
        cw.writerow(["class_and_demand", "load_factor_low_pct", "load_factor_high_pct", "n_points",
                     "class_median_rate_php_per_kwh", "mape_c_pct", "equivalent_uniform_w_pct",
                     "p5_error_pct", "p95_error_pct"])
        cw.writerows(ranges)
    for r in ranges:
        print(*r, sep=" | ")
    P = json.loads((ROOT / "params.json").read_text(encoding="utf-8"))
    share = P["category_mix"]["electricity"] if "category_mix" in P else None
    print("params keys:", list(P.keys()), "electricity share:", share)


if __name__ == "__main__":
    main()
