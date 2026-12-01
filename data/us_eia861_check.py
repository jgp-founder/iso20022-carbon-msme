"""Second-jurisdiction check of Method B's electricity error: United States, 2025.

Applies the error rule |T / R - 1| (T = rate paid, R = rate the estimator assumes)
to utility-level average revenue per kWh from US EIA Form EIA-861 (2025 final data).
T is an ANNUAL AVERAGE REVENUE per kWh, not a published tariff, and includes demand
and fixed charges. Within-utility spread is not observable, so Method C is not evaluated.

Sample: Part A bundled-service utility-state records with positive sales and revenue;
withheld and adjustment rows excluded; contiguous states only (base case).

Input (public, not redistributed): Sales_Ult_Cust_2025.xlsx from
  https://www.eia.gov/electricity/data/eia861/zip/f8612025.zip
  (downloaded 1 December 2026; zip SHA-256 f59f6c732bf685fe0a1591b32227f5ce572dc0dfd26bb5caaeed128ac4e3a396)
Output (aggregates only): output/us_eia861_methodB_2025.csv
Usage: python data/us_eia861_check.py <path to Sales_Ult_Cust_2025.xlsx>
"""
import csv
import json
import pathlib
import sys

import numpy as np
import openpyxl

ROOT = pathlib.Path(__file__).resolve().parents[1]
SECTORS = {"residential": 9, "commercial": 12}  # column of Revenues; Sales, Customers follow


def load(path):
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True)["States"]
    rows = list(ws.iter_rows(values_only=True))
    assert rows[2][12:15] == ("Thousand Dollars", "Megawatthours", "Count"), "unexpected layout"
    assert rows[0][9] == "RESIDENTIAL" and rows[0][12] == "COMMERCIAL", "unexpected layout"
    return [r for r in rows[3:]
            if r[3] == "A" and r[4] == "Bundled" and isinstance(r[1], int)
            and r[1] not in (88888, 99999)]


def sample(rows, col, contiguous=True, min_mwh=0.0):
    out = []
    for r in rows:
        rev, mwh, cust = r[col:col + 3]
        if not all(isinstance(v, (int, float)) for v in (rev, mwh)) or rev <= 0 or mwh <= 0:
            continue
        if mwh < min_mwh or (contiguous and r[6] in ("AK", "HI")):
            continue
        n = cust if isinstance(cust, (int, float)) else 0
        out.append((rev / mwh, n, r[6]))  # thousand $ per MWh = $ per kWh
    return (np.array([o[0] for o in out]), np.array([o[1] for o in out], float),
            np.array([o[2] for o in out]))


def error(T, R, w, weight):
    """Mean |T(1+e)/R - 1| (%) and mean signed error (%), e ~ U(-w, w)."""
    if w:
        edges = np.linspace(-w, w, 2002)
        eps = (edges[:-1] + edges[1:]) / 2
    else:
        eps = np.zeros(1)
    ratio = T[:, None] * (1 + eps[None, :]) / np.broadcast_to(R, T.shape)[:, None]
    p = weight / weight.sum()
    return (100 * np.sum(p * np.mean(np.abs(ratio - 1), axis=1)),
            100 * np.sum(p * np.mean(ratio - 1, axis=1)))


def main(path):
    P = json.loads((ROOT / "params.json").read_text(encoding="utf-8"))
    W = P["electricity"]["within_du_tariff_variation"]
    rows = load(path)
    out = []

    def add(sector, variant, T, R, w, weight):
        mape, bias = error(T, R, w, weight)
        q = np.percentile(T, [10, 50, 90])
        out.append([sector, variant, len(T), round(float(np.average(T, weights=weight)), 4),
                    *(round(float(v), 4) for v in q), w,
                    round(float(mape), 2), round(float(bias), 2)])

    for sector, col in SECTORS.items():
        T, n, state = sample(rows, col)
        one = np.ones_like(T)
        add(sector, "base: equal utility weight, national mean", T, T.mean(), W, one)
        add(sector, "no within-utility spread", T, T.mean(), 0.0, one)
        lo, hi = np.percentile(T, [1, 99])
        k = (T >= lo) & (T <= hi)
        add(sector, "trim 1st-99th percentile", T[k], T[k].mean(), W, one[k])
        T2, _, _ = sample(rows, col, min_mwh=1000.0)
        add(sector, "utilities with at least 1,000 MWh", T2, T2.mean(), W, np.ones_like(T2))
        T3, _, _ = sample(rows, col, contiguous=False)
        add(sector, "including Alaska and Hawaii", T3, T3.mean(), W, np.ones_like(T3))
        add(sector, "customer weight, unweighted mean", T, T.mean(), W, n)
        add(sector, "customer weight, weighted mean", T, np.average(T, weights=n), W, n)
        means = {s: T[state == s].mean() for s in set(state)}
        add(sector, "equal utility weight, state mean", T,
            np.array([means[s] for s in state]), W, one)

    path_out = ROOT / "output" / "us_eia861_methodB_2025.csv"
    with open(path_out, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["sector", "variant", "n_utility_state_records", "mean_rate_usd_per_kwh",
                     "p10_rate", "median_rate", "p90_rate", "within_utility_w",
                     "methodB_mape_pct", "mean_signed_error_pct"])
        wr.writerows(out)
    for r in out:
        print(*r, sep=" | ")


if __name__ == "__main__":
    main(sys.argv[1])
