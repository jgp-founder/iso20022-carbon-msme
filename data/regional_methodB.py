"""Method B with a finer reference rate: regional and island means (added after v1.4.0).

A bank knows where a payer is, so it can price a category-only payment (Method B) at the
mean rate of the payer's region or island instead of the national mean. Same assumptions
as run_analysis.py (params.json): every on-grid utility equally likely, payer rate uniform
within +/-w of the utility rate. Utility rates are October 2026 rates from the DOE workbook.
Reference = mean of the utility rates in the payer's region (or island), the payer's own
utility included, as a registry built from the same table would do.
Input (local only): data/icsc_rates/Rates_per_Costumer_Class_Per_DU_Per_Region.xlsx
Outputs: output/regional_methodB_oct2026.csv (base spread from params.json)
        output/regional_methodB_by_w_oct2026.csv (spread w = 0, 5, 10 and 15%)
        output/regional_methodB_weighted_oct2026.csv (101 utilities weighted by 2022 captive
        customers from data/ddp_customers_2022.csv; reference means use the same weights;
        Meralco's customers split across NCR, Region 3 and Region 4A per
        data/meralco_region_split.csv, with 'ncr_only' kept for comparison with v1.8.0)
Usage: python data/regional_methodB.py
"""
import csv, datetime as dt, json, pathlib
import numpy as np
import openpyxl

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "icsc_rates" / "Rates_per_Costumer_Class_Per_DU_Per_Region.xlsx"
MONTH = (2026, 10)


def load(ws):
    """{DU: (region, island, rate)} for on-grid utilities with an October 2026 rate."""
    out, hdr = {}, None
    for r in ws.iter_rows(values_only=True):
        if r[0] == "DU Name":
            hdr = r
            continue
        if hdr and r[0] and r[1] == "ONGRID":
            d = {(h.year, h.month): v for h, v in zip(hdr[5:], r[5:])
                 if isinstance(h, dt.datetime) and isinstance(v, (int, float))}
            if MONTH in d:
                out.setdefault(r[0].strip(), (r[2], r[3], float(d[MONTH])))
    return out


def mape(T_u, ref, eps):
    return 100 * np.mean(np.abs(T_u[:, None] * (1 + eps[None, :]) / ref[:, None] - 1))


def meralco_splits():
    """{scenario: {region: share}} of Meralco customers (data/meralco_region_split.csv).
    'ncr_only' reproduces v1.8.0, which placed all Meralco customers in NCR."""
    out = {"ncr_only": {"NCR": 1.0}}
    for r in csv.DictReader(open(ROOT / "data" / "meralco_region_split.csv")):
        out.setdefault(r["scenario"], {})[r["region"]] = float(r["share"])
    for s in out.values():
        assert abs(sum(s.values()) - 1) < 1e-6, s
    return out


def split_units(keys, region, weight, split):
    """Weighted units (utility, region, weight). Meralco becomes one unit per region it serves,
    so it enters each of those regional means and its customers are compared with their own region's mean."""
    units = []
    for k in keys:
        parts = split.items() if k == "MERALCO" else [(region[k], 1.0)]
        units += [(k, g, weight[k] * s) for g, s in parts]
    return units


def customer_weighted(res):
    """Same comparison with utilities weighted by customers, in both the average and the references."""
    cu = {r["icsc_code"]: r for r in csv.DictReader(open(ROOT / "data" / "ddp_customers_2022.csv"))}
    keys = list(cu)
    region = {k: res[k][0] for k in keys}
    out = []
    for split_name, split in meralco_splits().items():
        for name, col in (("equal", None),
                          ("total customers", "captive_customers_total_2022"),
                          ("residential customers", "residential_2022"),
                          ("commercial customers", "commercial_2022")):
            wt = {k: 1.0 if col is None else float(cu[k][col]) for k in keys}
            units = split_units(keys, region, wt, split)
            reg = np.array([u[1] for u in units]); W = np.array([u[2] for u in units])
            T = np.array([res[u[0]][2] for u in units])
            nat = np.full(len(T), (W * T).sum() / W.sum())
            rg = np.array([(W * T)[reg == g].sum() / W[reg == g].sum() for g in reg])
            alone = np.array([len({u[0] for u in units if u[1] == g}) == 1 for g in reg])
            for wv in (0.0, 0.05, 0.10, 0.15):
                e = np.linspace(-wv, wv, 2001)
                vals = [100 * np.average(np.abs(T[:, None] * (1 + e[None, :]) / ref[:, None] - 1).mean(axis=1),
                                         weights=W) for ref in (nat, rg, T)]
                out.append([split_name, name, round(100 * wv)] + [round(float(v), 2) for v in vals]
                           + [round(float(100 * W[alone].sum() / W.sum()), 1)])
    with open(ROOT / "output" / "regional_methodB_weighted_oct2026.csv", "w", newline="") as f:
        cw = csv.writer(f)
        cw.writerow(["meralco_split", "weighting", "within_utility_w_pct", "mape_B_national", "mape_B_regional",
                     "mape_C", "share_in_single_utility_region_pct"])
        cw.writerows(out)
    for r in out:
        print(*r, sep=" | ")


def main():
    w = json.loads((ROOT / "params.json").read_text(encoding="utf-8"))["electricity"]["within_du_tariff_variation"]
    eps = np.linspace(-w, w, 2001)
    wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
    res, com = load(wb.worksheets[0]), load(wb.worksheets[1])
    both = [k for k in res if k in com]
    cases = [("residential, 101 utilities", [res[k] for k in res]),
             ("residential, 77 utilities with both rates", [res[k] for k in both]),
             ("commercial, 77 utilities", [com[k] for k in both])]
    rows = []
    for label, recs in cases:
        reg = np.array([r[0] for r in recs]); isl = np.array([r[1] for r in recs])
        T = np.array([r[2] for r in recs])
        ref_nat = np.full(len(T), T.mean())
        ref_isl = np.array([T[isl == i].mean() for i in isl])
        ref_reg = np.array([T[reg == g].mean() for g in reg])
        n_single = int(sum((reg == g).sum() == 1 for g in reg))
        for name, ref in (("B national mean", ref_nat), ("B island mean", ref_isl),
                          ("B regional mean", ref_reg), ("C own utility rate", T)):
            bias = 100 * (np.mean(T[:, None] * (1 + eps[None, :]) / ref[:, None]) - 1)
            rows.append([label, name, len(T), len(set(reg)), n_single, round(mape(T, ref, eps), 2), round(bias, 2)])
    path = ROOT / "output" / "regional_methodB_oct2026.csv"
    with open(path, "w", newline="") as f:
        cw = csv.writer(f)
        cw.writerow(["case", "reference", "n_utilities", "n_regions", "utilities_alone_in_region",
                     "mape_pct", "mean_signed_error_pct"])
        cw.writerows(rows)
    for r in rows:
        print(*r, sep=" | ")
    # Spread grid: how the identifier's advantage over national and regional references changes with w.
    grid = []
    for label, recs in cases:
        reg = np.array([r[0] for r in recs]); T = np.array([r[2] for r in recs])
        refs = {"B national": np.full(len(T), T.mean()),
                "B regional": np.array([T[reg == g].mean() for g in reg]), "C own rate": T}
        for wv in (0.0, 0.05, 0.10, 0.15):
            e = np.linspace(-wv, wv, 2001)
            grid.append([label, round(100 * wv)] + [round(mape(T, ref, e), 2) for ref in refs.values()])
    with open(ROOT / "output" / "regional_methodB_by_w_oct2026.csv", "w", newline="") as f:
        cw = csv.writer(f)
        cw.writerow(["case", "within_utility_w_pct", "mape_B_national", "mape_B_regional", "mape_C"])
        cw.writerows(grid)
    for r in grid:
        print(*r, sep=" | ")
    customer_weighted(res)


if __name__ == "__main__":
    main()
