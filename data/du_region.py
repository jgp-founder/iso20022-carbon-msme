"""Region of each on-grid utility in data/presyo_oct2026_residential.csv (added after v1.5.0).

Used by run_analysis.py for method B-reg (purpose code plus the payer's region).
Regions come from the DOE workbook of rates per customer class (local only). Each match is
checked against the workbook's October 2026 residential rate.
Output: data/du_region.csv
Usage: python data/du_region.py
"""
import csv, pathlib, re
import openpyxl
from regional_methodB import load, SRC

ROOT = pathlib.Path(__file__).resolve().parents[1]
ALIAS = {"DORELCO": "LEYECO 1/DORELCO", "MORE": "MORE Power", "NEPC": "CENECO/NEPC",
         "COTELCO - PPALMA": "PPALMA", "IEC": "IEEC",
         "NEECO 2 - A1": "NEECO II  AREA I", "NEECO 2 - A2": "NEECO II  AREA II"}
ROMAN = {"1": "I", "2": "II", "3": "III", "4": "IV", "5": "V"}


def key(name):
    s = re.sub(r"\b([1-5])\b", lambda m: ROMAN[m.group(1)], name.upper())
    s = re.sub(r"([A-Z]{3,})([1-5])$", lambda m: m.group(1) + ROMAN[m.group(2)], s)
    return s.replace(" ", "")


def main():
    res = load(openpyxl.load_workbook(SRC, read_only=True, data_only=True).worksheets[0])
    by_key = {key(k): v for k, v in res.items()}
    rows = []
    with open(ROOT / "data" / "presyo_oct2026_residential.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["grid_class"] != "On-grid":
                continue
            region, _, rate = by_key.pop(key(ALIAS.get(r["code"], r["code"])))
            assert abs(rate - float(r["rate"])) < 0.006, (r["code"], rate, r["rate"])
            rows.append([r["code"], region])
    assert not by_key, f"unmatched workbook utilities: {list(by_key)}"
    with open(ROOT / "data" / "du_region.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["code", "region"])
        w.writerows(rows)
    print(len(rows), "utilities,", len({r[1] for r in rows}), "regions")


if __name__ == "__main__":
    main()
