"""Wrong-utility scenario for Method C (added after v1.13.0, uncommitted draft).

Method C assumes that a resolved creditor identifier names the payer's utility. Here a share m of
electricity payments resolves to a different utility, so the payment is converted at that utility's
published rate. Nothing else changes from run_analysis.py: October 2026 residential rates of the 101
on-grid utilities (DOE workbook, as in data/regional_methodB.py), payer rate uniform within +/-w of the payer's
own utility rate (w from params.json), purpose code present (p = 1), identifier present (q = 1).

Per-payment electricity error when the wrong utility v is used for payer u (estimate / true = T_v... see
Section 2.1: estimate is x T_u (1+e) / T_v, so the ratio is T_u (1+e) / T_v):
    W = E | T_u (1 + e) / T_v - 1 |,   e ~ U(-w, w),   v != u
Expected error with a wrong-match share m (Eq. 3 with one more term):
    MAPE_C(m) = (1 - m) * w/2 + m * W
Two ways to be wrong:
    any    - v drawn with equal probability from the other utilities
    region - v drawn from the other utilities of the payer's region (payers in a region with a single
             utility are left out; Meralco is coded to NCR only in data/du_region.csv)
Two payer weightings, matching Section 3.5: equal, and 2022 total captive customers (data/ddp_customers_2022.csv).
The wrong utility is always drawn with equal probability, so the weighted case changes who the payers are.
References for Methods B (national mean) and B-reg (regional mean) are read from
output/regional_methodB_weighted_oct2026.csv (meralco_split = base, w = 5%), so they match the manuscript.

Outputs: output/wrong_match_oct2026.csv (per case and m) and output/wrong_match_summary_oct2026.csv
         (W, signed bias, and the share m* at which Method C stops beating each reference).
Usage: .venv/Scripts/python.exe data/wrong_match.py
"""
import csv
import json
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
SHARES = (0.0, 0.05, 0.10, 0.20, 0.30)
N_EPS = 2001


def load():
    """Rates and regions of the 101 on-grid utilities from the DOE workbook (as in regional_methodB.py),
    with 2022 captive customers from data/ddp_customers_2022.csv."""
    import importlib.util
    import openpyxl
    spec = importlib.util.spec_from_file_location("rb", ROOT / "data" / "regional_methodB.py")
    rb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rb)
    res = rb.load(openpyxl.load_workbook(rb.SRC, read_only=True, data_only=True).worksheets[0])
    rows = list(csv.DictReader(open(ROOT / "data" / "ddp_customers_2022.csv")))
    t = pd.DataFrame({"code": [r["icsc_code"] for r in rows],
                      "region": [res[r["icsc_code"]][0] for r in rows],
                      "rate": [res[r["icsc_code"]][2] for r in rows],
                      "customers": [float(r["captive_customers_total_2022"]) for r in rows]})
    w = json.load(open(ROOT / "params.json"))["electricity"]["within_du_tariff_variation"]
    return w, t


def pair_errors(T, w):
    """E|T_u (1+e)/T_v - 1| for every pair (u, v) as a fraction, and the signed mean T_u/T_v - 1."""
    eps = (np.arange(N_EPS) + 0.5) / N_EPS * 2 * w - w
    ratio = T[:, None] / T[None, :]
    absd = np.abs(ratio[:, :, None] * (1 + eps)[None, None, :] - 1).mean(axis=2)
    return absd, ratio - 1


def references(weighting):
    name = {"equal": "equal", "total customers": "total customers"}[weighting]
    d = pd.read_csv(OUT / "regional_methodB_weighted_oct2026.csv")
    r = d[(d["meralco_split"] == "base") & (d["weighting"] == name) & (d["within_utility_w_pct"] == 5)].iloc[0]
    return float(r["mape_B_national"]), float(r["mape_B_regional"]), float(r["mape_C"])


def main():
    w, t = load()
    T = t["rate"].to_numpy(dtype=float)
    n = len(T)
    absd, signed = pair_errors(T, w)
    same_region = (t["region"].to_numpy()[:, None] == t["region"].to_numpy()[None, :]) & ~np.eye(n, dtype=bool)
    any_other = ~np.eye(n, dtype=bool)
    rows, summ = [], []
    for weighting in ("equal", "total customers"):
        pay = np.ones(n) if weighting == "equal" else t["customers"].to_numpy()
        B, Breg, C_file = references(weighting)
        C = 100 * w / 2
        assert abs(C - C_file) < 0.01, (C, C_file)
        for kind, mask in (("any other utility", any_other), ("same region", same_region)):
            ok = mask.any(axis=1)                       # payers who have a wrong utility to be matched to
            wt = pay * ok / (pay * ok).sum()
            cnt = mask.sum(axis=1)
            W_u = np.where(ok, (absd * mask).sum(axis=1) / np.maximum(cnt, 1), 0.0)
            S_u = np.where(ok, (signed * mask).sum(axis=1) / np.maximum(cnt, 1), 0.0)
            W = 100 * float((wt * W_u).sum())
            S = 100 * float((wt * S_u).sum())
            for m in SHARES:
                rows.append({"weighting": weighting, "wrong_utility": kind, "wrong_match_share_pct": int(round(100 * m)),
                             "mape_C_pct": round((1 - m) * C + m * W, 2),
                             "mean_signed_error_pct": round(m * S, 2),
                             "ref_B_national_pct": B, "ref_B_regional_pct": Breg})
            def breakeven(ref):
                return round(100 * (ref - C) / (W - C), 1) if W > C else float("nan")
            summ.append({"weighting": weighting, "wrong_utility": kind,
                         "payers_in_case": int(ok.sum()), "share_of_payers_pct": round(100 * float((pay * ok).sum() / pay.sum()), 1),
                         "W_error_when_wrong_pct": round(W, 2), "signed_bias_when_wrong_pct": round(S, 2),
                         "C_error_pct": C, "B_national_pct": B, "B_regional_pct": Breg,
                         "breakeven_vs_B_regional_pct": breakeven(Breg), "breakeven_vs_B_national_pct": breakeven(B)})
    pd.DataFrame(rows).to_csv(OUT / "wrong_match_oct2026.csv", index=False)
    pd.DataFrame(summ).to_csv(OUT / "wrong_match_summary_oct2026.csv", index=False)
    # Monte Carlo check of the equal-weight "any other utility" case (seed from params.json)
    rng = np.random.default_rng(json.load(open(ROOT / "params.json"))["seed"] + 77)
    N = 400_000
    u = rng.integers(0, n, N)
    v = (u + rng.integers(1, n, N)) % n
    e = rng.uniform(-w, w, N)
    mc = 100 * np.mean(np.abs(T[u] * (1 + e) / T[v] - 1))
    an = 100 * float((absd * any_other).sum() / any_other.sum())
    print(f"Check, equal weights, any other utility: analytical {an:.2f}%, Monte Carlo {mc:.2f}%")
    print(pd.DataFrame(summ).to_string(index=False))
    print(pd.DataFrame(rows).pivot_table(index=["weighting", "wrong_utility"], columns="wrong_match_share_pct",
                                         values="mape_C_pct").round(1).to_string())


if __name__ == "__main__":
    main()
