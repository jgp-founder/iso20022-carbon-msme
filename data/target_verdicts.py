"""How often does the conversion rate reverse a lender's verdict on a 15% grid-use target?

Every on-grid utility, every pair of months from January to October 2026 with a published
residential rate in both. A borrower pays the published rate and truly cuts use by 20%
(target met) or 10% (target missed). Bills are converted at the national mean rate, the
regional mean rate, or the utility's own rate. Each is reported without (w0) and with (w5) a
borrower-specific departure from the published rate, drawn independently in each month,
uniform within +/-5% (probability by numerical integration).

Input (local only): data/icsc_rates/Rates_per_Costumer_Class_Per_DU_Per_Region.xlsx
Output: output/target_verdicts.csv (equal weight per utility and month pair, all on-grid utilities)
        output/target_verdicts_weighted.csv (101 utilities with 2022 captive customer counts; each
        utility's month pairs are averaged, then utilities are weighted equally or by customers,
        and the national and regional means use the same weights; Meralco's customers are split
        across NCR, Region 3 and Region 4A per data/meralco_region_split.csv, with 'ncr_only'
        kept for comparison with v1.8.0)
        output/target_verdicts_margin.csv (added in v1.10.0: reversal shares when the true cut lies
        1 to 10 points above or below the target; equal weights, all on-grid utilities, no bootstrap)
Both outputs add 95% percentile intervals from a utility-level bootstrap (2,000 resamples of
utilities with replacement, seed 20261210; reference means held at their full-sample values).
The utilities are a near-census, so the intervals show how much each share depends on which
utilities are present, not sampling error in the usual sense.
Usage: python data/target_verdicts.py
"""
import csv, itertools, pathlib
import numpy as np
import openpyxl
from icsc_rate_checks import load, SRC, OUT
from regional_methodB import meralco_splits

TARGET, W = 0.15, 0.05
B, SEED = 2000, 20261210


def boot_ci(groups, values, weights):
    """95% percentile interval of sum(w*v)/sum(w), resampling groups (utilities) with replacement.
    values: (n_items, k); weights: (n_items,); groups: (n_items,) integer group ids."""
    rng = np.random.default_rng(SEED)
    ids = np.unique(groups)
    idx = {g: np.flatnonzero(groups == g) for g in ids}
    wv = np.array([(weights[idx[g], None] * values[idx[g]]).sum(0) for g in ids])
    ww = np.array([weights[idx[g]].sum() for g in ids])
    draws = rng.integers(0, len(ids), size=(B, len(ids)))
    est = wv[draws].sum(1) / ww[draws].sum(1)[:, None]
    lo, hi = np.percentile(100 * est, [2.5, 97.5], axis=0)
    return [round(float(x), 1) for x in lo], [round(float(x), 1) for x in hi]


def regions(ws):
    return {(r[0].strip(), r[1]): r[2] for r in ws.iter_rows(values_only=True)
            if r[0] and r[1] == "ONGRID"}


def reversals(res, reg, weight, group=lambda k: k[:2]):
    """Shares of verdicts reversed when utilities and reference means carry the given weights."""
    months = [(2026, m) for m in range(1, 11)]

    def mean(m, g=None):
        s = [(weight[k], v[m]) for k, v in res.items() if m in v and (g is None or reg[k] == g)]
        return sum(a * b for a, b in s) / sum(a for a, _ in s) if s else None

    nat = {m: mean(m) for m in months}
    rmean = {(g, m): mean(m, g) for g in set(reg[k] for k in res) for m in months}
    e = (np.arange(1000) + 0.5) / 1000 * 2 * W - W
    dep = np.sort(((1 + e[None, :]) / (1 + e[:, None])).ravel())
    out = []
    for true_cut in (0.20, 0.10):
        met = true_cut >= TARGET
        total, mass = np.zeros(6), 0.0
        gv, gw, gg = [], [], []
        for k, v in res.items():
            pairs = [(a, b) for a, b in itertools.combinations(months, 2) if a in v and b in v]
            if not pairs:
                continue
            flips = np.zeros(6)
            for m1, m2 in pairs:
                bill = (1 - true_cut) * v[m2] / v[m1]
                refs = ((nat[m1], nat[m2]), (rmean[reg[k], m1], rmean[reg[k], m2]), (v[m1], v[m2]))
                for i, (r1, r2) in enumerate(refs):
                    ratio = bill * r1 / r2
                    flips[i] += (1 - ratio >= TARGET - 1e-12) != met
                    share_met = np.searchsorted(dep, (1 - TARGET) / ratio, side="right") / dep.size
                    flips[i + 3] += 1 - share_met if met else share_met
            total += weight[k] * flips / len(pairs)
            mass += weight[k]
            gv.append(flips / len(pairs)); gw.append(weight[k]); gg.append(group(k))
        names = sorted(set(gg)); gid = np.array([names.index(g) for g in gg])
        lo, hi = boot_ci(gid, np.array(gv), np.array(gw))
        out.append([f"{true_cut:.0%}", "met" if met else "missed"]
                   + [round(float(x), 1) for x in 100 * total / mass] + lo + hi)
    return out


def weighted(res, reg):
    path = pathlib.Path(__file__).resolve().parent / "ddp_customers_2022.csv"
    cu = {r["icsc_code"]: r for r in csv.DictReader(open(path))}
    sub = {k: v for k, v in res.items() if k[0] in cu}
    assert len(sub) == len(cu), (len(sub), len(cu))
    rows = []
    for split_name, split in meralco_splits().items():
        # Meralco becomes one unit per region it serves (same rates), so it enters each of those
        # regional means and its customers are compared with their own region's mean.
        units, ureg, base = {}, {}, {}
        for k, v in sub.items():
            for g, s in (split.items() if k[0] == "MERALCO" else [(reg[k], 1.0)]):
                units[k + (g,)], ureg[k + (g,)], base[k + (g,)] = v, g, (k, s)
        for name, col in (("equal", None), ("total customers", "captive_customers_total_2022"),
                          ("commercial customers", "commercial_2022")):
            weight = {u: s * (1.0 if col is None else float(cu[k[0]][col])) for u, (k, s) in base.items()}
            rows += [[split_name, name, len(sub)] + r for r in reversals(units, ureg, weight)]
    with open(OUT / "target_verdicts_weighted.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["meralco_split", "weighting", "n_utilities", "true_cut", "true_verdict"]
                   + [f"reversed_{n}_w{w_}_pct" for w_ in (0, 5) for n in ("national", "regional", "utility")] + [f"reversed_{n}_w{w_}_pct_{b}" for b in ("lo95", "hi95") for w_ in (0, 5) for n in ("national", "regional", "utility")])
        w.writerows(rows)
    for r in rows:
        print(r)


def main():
    wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
    res = {k: v for k, v in load(wb.worksheets[0]).items() if k[1] == "ONGRID"}
    reg = regions(wb.worksheets[0])
    months = [(2026, m) for m in range(1, 11)]
    nat = {m: np.mean([v[m] for v in res.values() if m in v]) for m in months}
    rmean = {(g, m): np.mean([v[m] for k, v in res.items() if reg[k] == g and m in v])
             for g in set(reg[k] for k in res) for m in months
             if any(reg[k] == g and m in v for k, v in res.items())}
    e = (np.arange(1000) + 0.5) / 1000 * 2 * W - W          # midpoints of U(-w, w)
    dep = np.sort(((1 + e[None, :]) / (1 + e[:, None])).ravel())  # (1+e2)/(1+e1)
    rows = []
    for true_cut in (0.20, 0.10):
        met = true_cut >= TARGET
        flips = {(name, w): [] for w in (0, 5) for name in ("national", "regional", "utility")}
        grp = []
        for k, v in res.items():
            for m1, m2 in itertools.combinations(months, 2):
                if m1 not in v or m2 not in v:
                    continue
                bill = (1 - true_cut) * v[m2] / v[m1]       # later bill / earlier bill
                grp.append(k)
                for name, r1, r2 in (("national", nat[m1], nat[m2]),
                                     ("regional", rmean[reg[k], m1], rmean[reg[k], m2]),
                                     ("utility", v[m1], v[m2])):
                    ratio = bill * r1 / r2                  # estimated later use / earlier use
                    flips[name, 0].append((1 - ratio >= TARGET - 1e-12) != met)
                    share_met = np.searchsorted(dep, (1 - TARGET) / ratio, side="right") / dep.size
                    flips[name, 5].append(1 - share_met if met else share_met)
        n = len(flips["national", 0])
        names = sorted(set(grp)); gid = np.array([names.index(g) for g in grp])
        vals = np.array([np.asarray(x, dtype=float) for x in flips.values()]).T
        lo, hi = boot_ci(gid, vals, np.ones(n))
        rows.append([f"{true_cut:.0%}", "met" if met else "missed", len(names), n]
                    + [round(float(np.mean(x)) * 100, 1) for x in flips.values()] + lo + hi)
    with open(OUT / "target_verdicts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["true_cut", "true_verdict", "n_utilities", "n_utility_month_pairs"]
                   + [f"reversed_{n}_w{w_}_pct" for w_ in (0, 5) for n in ("national", "regional", "utility")] + [f"reversed_{n}_w{w_}_pct_{b}" for b in ("lo95", "hi95") for w_ in (0, 5) for n in ("national", "regional", "utility")])
        w.writerows(rows)
    for r in rows:
        print(r)
    margin_curve(res, reg, nat, rmean, months, dep)
    weighted(res, reg)


def margin_curve(res, reg, nat, rmean, months, dep, distances=range(1, 11)):
    """Reversal share as a function of the distance between the true cut and the 15% target.
    For each distance d (percentage points), the true cut is 15+d (target met) or 15-d (missed).
    Equal weight per utility and month pair, all on-grid utilities, as in target_verdicts.csv."""
    rows = []
    for d in distances:
        for true_cut, met in ((TARGET + d / 100, True), (TARGET - d / 100, False)):
            flips = {(name, w): [] for w in (0, 5) for name in ("national", "regional", "utility")}
            for k, v in res.items():
                for m1, m2 in itertools.combinations(months, 2):
                    if m1 not in v or m2 not in v:
                        continue
                    bill = (1 - true_cut) * v[m2] / v[m1]
                    for name, r1, r2 in (("national", nat[m1], nat[m2]),
                                         ("regional", rmean[reg[k], m1], rmean[reg[k], m2]),
                                         ("utility", v[m1], v[m2])):
                        ratio = bill * r1 / r2
                        flips[name, 0].append((1 - ratio >= TARGET - 1e-12) != met)
                        share_met = np.searchsorted(dep, (1 - TARGET) / ratio, side="right") / dep.size
                        flips[name, 5].append(1 - share_met if met else share_met)
            rows.append([d, f"{true_cut:.0%}", "met" if met else "missed", len(flips["national", 0])]
                        + [round(float(np.mean(x)) * 100, 1) for x in flips.values()])
    with open(OUT / "target_verdicts_margin.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["distance_pts", "true_cut", "true_verdict", "n_utility_month_pairs"]
                   + [f"reversed_{n}_w{w_}_pct" for w_ in (0, 5) for n in ("national", "regional", "utility")])
        w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
