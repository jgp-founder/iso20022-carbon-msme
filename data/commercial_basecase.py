"""Commercial-rate base case for electricity, October 2026 (added after v1.3.0).

Same estimators and assumptions as run_analysis.py (params.json), applied to the
on-grid utilities that report BOTH a residential and a commercial rate in the ICSC
rate workbook, so the two rate classes are compared on one identical sample.
Expected errors are computed by numerical integration; a Monte Carlo draw checks them.

Input (local only, not redistributed): data/icsc_rates/Rates_per_Costumer_Class_Per_DU_Per_Region.xlsx
Output (aggregates only): output/commercial_basecase_oct2026.csv
Usage: python data/commercial_basecase.py
"""
import csv
import json
import pathlib
import sys

import numpy as np
import openpyxl

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "data")]
import run_analysis as ra  # noqa: E402
from icsc_rate_checks import SRC, load  # noqa: E402

MONTH = (2026, 10)


def rates():
    wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
    res, com = load(wb.worksheets[0]), load(wb.worksheets[1])
    keys = [k for k in res if k[1] == "ONGRID" and MONTH in res[k] and MONTH in com.get(k, {})]
    return (np.array([res[k][MONTH] for k in keys], float),
            np.array([com[k][MONTH] for k in keys], float))


def evaluate(P, payer, reference, registry):
    """Errors (%) when payers pay `payer` rates (+/-w), Method B divides by
    `reference` and Method C by each utility's `registry` rate."""
    w = P["electricity"]["within_du_tariff_variation"]
    ef = P["grid_emission_factor_kgco2_per_kwh"]["value"]
    eps = ra._uniform_grid(-w, w, 4001)
    T = payer[:, None] * (1 + eps[None, :])
    # Spend-only factor: rebuilt around the same reference tariff
    ra.du_table = lambda _P: ([str(i) for i in range(len(payer))], np.full(len(payer), reference))
    k_blind = ra.public_averages(P)["k_blind"]
    out = {}
    for name, ratio in (("A", k_blind * T / ef),
                        ("B", T / reference),
                        ("C", T / registry[:, None])):
        out[name] = (100 * np.mean(np.abs(ratio - 1)), 100 * (np.mean(ratio) - 1))
    return out


def monte_carlo(P, payer, reference, registry, n=1_000_000):
    rng = np.random.default_rng(P["seed"])
    w = P["electricity"]["within_du_tariff_variation"]
    i = rng.integers(0, len(payer), n)
    T = payer[i] * rng.uniform(1 - w, 1 + w, n)
    return (100 * np.mean(np.abs(T / reference - 1)),
            100 * np.mean(np.abs(T / registry[i] - 1)))


def main():
    P = json.loads((ROOT / "params.json").read_text(encoding="utf-8"))
    res, com = rates()
    cases = [
        ("residential payers, residential references", res, res.mean(), res),
        ("commercial payers, commercial references", com, com.mean(), com),
        ("commercial payers, residential references", com, res.mean(), res),
    ]
    original = ra.du_table
    rows = []
    for label, payer, reference, registry in cases:
        ra.du_table = original
        out = evaluate(P, payer, reference, registry)
        mc_b, mc_c = monte_carlo(P, payer, reference, registry)
        assert abs(mc_b - out["B"][0]) < 0.1 and abs(mc_c - out["C"][0]) < 0.1, "Monte Carlo mismatch"
        for m, (mape, bias) in out.items():
            rows.append([label, m, len(payer), round(float(reference), 4),
                         round(float(mape), 2), round(float(bias), 2)])
    ra.du_table = original
    path = ROOT / "output" / "commercial_basecase_oct2026.csv"
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["case", "method", "n_utilities", "reference_rate_php_per_kwh",
                    "mape_pct", "mean_signed_error_pct"])
        w.writerows(rows)
    for r in rows:
        print(*r, sep=" | ")


if __name__ == "__main__":
    main()
