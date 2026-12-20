"""Master one-command reproducibility script for Study Paper 1 ('iso20022-carbon-msme').

Reproduces end-to-end (run from any location; all paths are relative to this file):
  1. Synthetic MSME world, ISO 20022 pacs.008.001.08 XML generation & XSD validation,
     Methods A/B/C/C2 scenario grid, Figure 1 (.png/.pdf/.eps), electricity sensitivity,
     30-seed & structural robustness checks, closed-form analytical verification,
     borrower-year & PCAF portfolio attribution checks, purpose-code miscoding, and
     DOE regional fuel-price decomposition (run_analysis.py)
  2. Section 3.7 business-tariff case study across ALECO, VECO, Davao Light, and
     Meralco rate schedules (business_tariffs/table7.py)
  3. Real-rate monthly & commercial/residential checks (data/icsc_rate_checks.py) and
     2022 DOE Distribution Development Plan customer-weighted Method B check
     (data/ddp_weighting.py), regional references and the wrong-utility scenario
     (data/regional_methodB.py, data/wrong_match.py), executed automatically when the
     local-only DOE rate workbook is staged in data/icsc_rates/
  4. Commercial-rate base case (data/commercial_basecase.py, needs the same DOE
     workbook) and the US EIA-861 second-setting check (data/us_eia861_check.py, needs
     Sales_Ult_Cust_2025.xlsx staged in data/eia861/; see the README)
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROOT_XSD = ROOT / "pacs.008.001.08.xsd"
SCHEMA_XSD = ROOT / "schemas" / "pacs.008.001.08.xsd"
EIA_XLSX = ROOT / "data" / "eia861" / "Sales_Ult_Cust_2025.xlsx"
UCI_TXT = ROOT / "data" / "uci_load" / "LD2011_2014.txt"
ICSC_XLSX = ROOT / "data" / "icsc_rates" / "Rates_per_Costumer_Class_Per_DU_Per_Region.xlsx"
REF_ICSC_XLSX = (
    ROOT / "references" / "Utility Grid Master File" / "Rates per Costumer Class, Per DU, Per Region.xlsx"
)


def main() -> None:
    if not ROOT_XSD.exists() and SCHEMA_XSD.exists():
        shutil.copy2(SCHEMA_XSD, ROOT_XSD)
    if not ICSC_XLSX.exists() and REF_ICSC_XLSX.exists():
        ICSC_XLSX.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REF_ICSC_XLSX, ICSC_XLSX)

    steps: list[tuple[str, Path]] = [
        ("run_analysis.py", ROOT),
        ("business_tariffs/table7.py", ROOT / "business_tariffs"),
        ("business_tariffs/within_class_spread.py", ROOT),
    ]
    if ICSC_XLSX.exists():
        steps.extend([
            ("data/du_region.py", ROOT),
            ("data/icsc_rate_checks.py", ROOT),
            ("data/ddp_weighting.py", ROOT),
            ("data/commercial_basecase.py", ROOT),
            ("data/regional_methodB.py", ROOT),
            ("data/wrong_match.py", ROOT),
            ("data/target_verdicts.py", ROOT),
        ])
    else:
        print("Note: local DOE rate workbook not present in data/icsc_rates/; skipping DOE rate checks.")

    commands = [([sys.executable, str(ROOT / rel)], workdir, rel) for rel, workdir in steps]
    if EIA_XLSX.exists():
        commands.append((
            [sys.executable, str(ROOT / "data/us_eia861_check.py"), str(EIA_XLSX)], ROOT,
            "data/us_eia861_check.py",
        ))
    else:
        print("Note: data/eia861/Sales_Ult_Cust_2025.xlsx not present; skipping the US EIA-861 check.")

    if UCI_TXT.exists():
        commands.append((
            [sys.executable, "-I", str(ROOT / "business_tariffs/uci_load_spread.py"), str(UCI_TXT)], ROOT,
            "business_tariffs/uci_load_spread.py",
        ))
    else:
        print("Note: data/uci_load/LD2011_2014.txt not present; skipping the measured-load check.")

    if (ROOT / "data" / "billers" / "bpi.html").exists():
        commands.append(([sys.executable, "-I", str(ROOT / "data/biller_coverage.py")], ROOT, "data/biller_coverage.py"))
    else:
        print("Note: saved biller pages not present in data/billers/; skipping the biller coverage check.")

    for cmd, workdir, rel in commands:
        print(f"\n>>> Running {rel} ...")
        subprocess.run(cmd, check=True, cwd=workdir)

    print("\nAll Study Paper 1 checks, tables, XML validations, and figures verified!")


if __name__ == "__main__":
    main()
