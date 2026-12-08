"""How often does the conversion rate reverse a lender's verdict on a 15% grid-use target?

Every on-grid utility, every pair of months from January to October 2026 with a published
residential rate in both. A borrower pays the published rate and truly cuts use by 20%
(target met) or 10% (target missed). Bills are converted at the national mean rate, the
regional mean rate, or the utility's own rate. Each is reported without (w0) and with (w5) a
borrower-specific departure from the published rate, drawn independently in each month,
uniform within +/-5% (probability by numerical integration).

Input (local only): data/icsc_rates/Rates_per_Costumer_Class_Per_DU_Per_Region.xlsx
Output: output/target_verdicts.csv
Usage: python data/target_verdicts.py
"""
import csv, itertools, pathlib
import numpy as np
import openpyxl
from icsc_rate_checks import load, SRC, OUT

TARGET, W = 0.15, 0.05


def regions(ws):
    return {(r[0].strip(), r[1]): r[2] for r in ws.iter_rows(values_only=True)
            if r[0] and r[1] == "ONGRID"}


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
        for k, v in res.items():
            for m1, m2 in itertools.combinations(months, 2):
                if m1 not in v or m2 not in v:
                    continue
                bill = (1 - true_cut) * v[m2] / v[m1]       # later bill / earlier bill
                for name, r1, r2 in (("national", nat[m1], nat[m2]),
                                     ("regional", rmean[reg[k], m1], rmean[reg[k], m2]),
                                     ("utility", v[m1], v[m2])):
                    ratio = bill * r1 / r2                  # estimated later use / earlier use
                    flips[name, 0].append((1 - ratio >= TARGET - 1e-12) != met)
                    share_met = np.searchsorted(dep, (1 - TARGET) / ratio, side="right") / dep.size
                    flips[name, 5].append(1 - share_met if met else share_met)
        n = len(flips["national", 0])
        rows.append([f"{true_cut:.0%}", "met" if met else "missed", len(res), n]
                    + [round(float(np.mean(x)) * 100, 1) for x in flips.values()])
    with open(OUT / "target_verdicts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["true_cut", "true_verdict", "n_utilities", "n_utility_month_pairs"]
                   + [f"reversed_{n}_w{w_}_pct" for w_ in (0, 5) for n in ("national", "regional", "utility")])
        w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
