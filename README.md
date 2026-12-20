# ISO 20022 payment metadata and borrower-level financed emissions — code and data

[![DOI](https://zenodo.org/badge/1465087918.svg)](https://doi.org/10.5281/zenodo.24411217)

Code and data for the journal manuscript *ISO 20022 payment metadata and borrower-level financed emissions: the error in payment-based energy estimates* (version v1.14.0, which adds the wrong-utility scenario for Method C; v1.13.0 added the check of utilities named in public biller lists; v1.12.0 added the Meralco spread computed on measured load profiles; v1.11.0 reported the tariff-implied spread over several load-factor ranges and adds the regional-mean method to the borrower-year and portfolio runs; v1.10.0 reported the energy-reduction target test by distance between the true cut and the target and adds a portfolio check with consumption correlated with utility rates; v1.9.0 split Manila Electric Company customers across the three regions its franchise covers and added utility-level bootstrap intervals to the target test). Versions v1.4.0, v1.5.0 and v1.6.0 accompanied intermediate drafts, and version v1.3.0 accompanied an earlier version of the manuscript (Zenodo preprint https://doi.org/10.5281/zenodo.24535399, titled *Payment Rails as Climate Data Infrastructure: Can ISO 20022 Metadata Improve Borrower-Level Financed-Emissions Estimates?*). Versions v1.0.0 and v1.1.0 accompany an earlier working-paper draft (*Can ISO 20022 Payment Metadata Improve Borrower-Level Carbon Estimates? A Field Mapping and Scenario Analysis of MSME Payments on Philippine Retail Payment Rails*).

## Files
- `params.json` — every input, with its source or marked ASSUMPTION
- `run_analysis.py` — builds the synthetic world, writes and parses pacs.008 XML, runs the scenarios
- `data_dictionary.csv` — RQ1 field-to-GHG-category mapping
- `data/presyo_oct2026_residential.csv` — October 2026 residential rates of 113 distribution utilities (101 on-grid used), transcribed from ICSC PRESYO-PH National Overview (archived https://web.archive.org/web/20261120151637/https://presyo.icsc.ngo/national)
- `data/doe_fuel_prices_2026-10-20.csv` — DOE weekly retail pump price ranges, 20–26 October 2026, for 341 monitored cities and municipalities in NCR, North Luzon, South Luzon, the Visayas and Mindanao (one range per product and location, recomputed from the brand columns, with DOE's own overall range kept alongside; two outlying prices flagged but used as reported). Built by `data/extract_doe_fuel.py`; sources in `data/doe_fuel_SOURCE.txt`
- `output/scenario_results.csv` — error by method, category, p and q
- `output/sensitivity_electricity.csv` — one-at-a-time sensitivity
- `output/xsd_validation.csv` — result of validating every generated pacs.008 document against the official schema
- `output/robustness_runs.csv` — full-coverage results for 30 extra seeds, alternative category mixes, within-utility variation, diesel shares, NCR-only fuel prices and fuel prices without the two flagged outliers
- `output/robustness_seed_summary.csv` — mean, min, max and SD across the 30 seeds
- `output/analytical_vs_simulated.csv` — expected MAPE computed from the assumptions alone (no random draws), compared with the simulation at full coverage, plus the expected MAPE along the coverage grid (MAPE is linear in p)
- `output/borrower_year.csv` — electricity error per payment and per borrower-year (12 monthly bills), with within-utility variation redrawn monthly or fixed per borrower
- `output/portfolio_attributed.csv` — error in the bank's total attributed (financed) electricity emissions, with borrowers weighted by assumed PCAF attribution factors (outstanding loan / total assets; see `portfolio` in `params.json`)
- `output/miscoding.csv` — full-coverage errors when 5%, 10% or 20% of electricity and fuel payments carry a wrong purpose code (swapped between ELEC and FUEL, or a non-energy code), for methods B, C and C2
- `output/fuel_by_area.csv` — fuel error (method B) by DOE monitoring area, with the national average price and with each area's own average price
- `output/fig_error_vs_coverage.png` — main figure (`.pdf` and `.eps` vector copies for journal submission)
- `business_tariffs/` — Section 3.7 case study: `meralco_bill.py` (bill model from Meralco's October 2026 Summary Schedule of Rates) and `table7.py`, which reproduces Table 4 (ALECO, VECO and Davao Light class rates, and Meralco business classes; VECO and Davao Light values are transcribed in `data/` because their pages could not be archived) into `table7_business_tariffs.csv`. Run it from inside that folder: `cd business_tariffs` then `python table7.py`.
- `data/icsc_rate_checks.py` — real-rate checks from the Department of Energy's workbook of rates per customer class, per distribution utility (2018–2026; linked from https://doe.gov.ph/data-and-prices/electricity and kept locally in `data/icsc_rates/`, not redistributed). Writes `output/icsc_methodB_by_month_2026.csv` (Method B's expected electricity error for each month, January–October 2026, using the same analytical formula) and `output/icsc_commercial_vs_residential_oct2026.csv` (commercial-to-residential rate ratio for each on-grid utility, October 2026). The file's October 2026 on-grid residential rates are identical to `data/presyo_oct2026_residential.csv`.
- `data/ddp_customers_2022.csv` — 2022 captive customers (total, residential, commercial) for each of the 101 on-grid utilities, from the DOE 2023–2032 Distribution Development Plan; matching notes and source in `data/ddp_customers_SOURCE.txt`. `data/ddp_weighting.py` uses them to compute Method B's expected electricity error with utilities weighted by customers, written to `output/weighted_methodB.csv`.
- `data/meralco_region_split.csv` — added in v1.9.0. Estimated share of Manila Electric Company customers in NCR, Region 3 and Region 4A (its franchise spans all three), with a sensitivity case. Derivation and sources in `data/meralco_region_split_SOURCE.txt`. Used by the customer-weighted analyses in `data/regional_methodB.py` and `data/target_verdicts.py`; the `ncr_only` rows in their weighted outputs reproduce v1.8.0, which placed all Meralco customers in NCR.
- `data/commercial_basecase.py` — added in v1.4.0. Electricity error for the 77 on-grid utilities that report both residential and commercial rates, for matched and mismatched rate classes (needs the local DOE rate workbook). Writes `output/commercial_basecase_oct2026.csv`
- `data/us_eia861_check.py` — added in v1.4.0. Method B's electricity error for US utilities from Form EIA-861 (2025 final data, released 7 October 2026), as a second setting. Annual average revenue per kWh is used in place of a tariff, and Method C is not evaluated. Download `f8612025.zip` from https://www.eia.gov/electricity/data/eia861/, extract `Sales_Ult_Cust_2025.xlsx` (zip SHA-256 f59f6c732bf685fe0a1591b32227f5ce572dc0dfd26bb5caaeed128ac4e3a396), place it in `data/eia861/` (not redistributed), then run `python data/us_eia861_check.py data/eia861/Sales_Ult_Cust_2025.xlsx`. Writes `output/us_eia861_methodB_2025.csv`
- `data/du_region.csv` — region of each of the 101 on-grid utilities, used by `run_analysis.py` for method B-reg (purpose code plus the payer's region). Built by `data/du_region.py` from the local DOE rate workbook
- `data/regional_methodB.py` — added in v1.5.0. Method B priced at the payer's regional or island mean rate instead of the national mean, for the 101 on-grid utilities and the 77 with both rate classes, at within-utility spreads of 0, 5, 10 and 15% (needs the local DOE rate workbook). Writes `output/regional_methodB_oct2026.csv`, `output/regional_methodB_by_w_oct2026.csv` and the customer-weighted `output/regional_methodB_weighted_oct2026.csv`
- `data/wrong_match.py` — added in v1.14.0. Method C when a share of creditor identifiers names the wrong utility (any other utility, or one in the payer's region), at 5, 10, 20 and 30%, with equal and customer weights, plus the share at which Method C stops beating the regional and national references. Needs the local DOE rate workbook and the output of `data/regional_methodB.py`. Writes `output/wrong_match_oct2026.csv` and `output/wrong_match_summary_oct2026.csv`
- `business_tariffs/within_class_spread.py` — added in v1.5.0. Spread of Meralco effective rates around the class median rate (general service A, general service B, general power medium secondary), the empirical counterpart to the assumed within-utility spread. Writes `output/within_class_spread_meralco_oct2026.csv` and, over other load-factor ranges for the classes with demand charges, `output/within_class_spread_ranges_meralco_oct2026.csv`
- `business_tariffs/uci_load_spread.py` — added in v1.12.0. Spread of Meralco effective rates on the measured load of UCI ElectricityLoadDiagrams20112014 (Trindade, 2015, https://doi.org/10.24432/C58C86, CC BY 4.0). Download https://archive.ics.uci.edu/static/public/321/electricityloaddiagrams20112014.zip (SHA-256 f6c4d0e0df12ecdb9ea008dd6eef3518adb52c559d04a9bac2e1b81dcfc8d4e1), extract `LD2011_2014.txt` into `data/uci_load/` (not redistributed; about 700 MB), then run `python -I business_tariffs/uci_load_spread.py data/uci_load/LD2011_2014.txt`. Writes `output/uci_load_spread_meralco_oct2026.csv`
- `data/biller_coverage.py` — added in v1.13.0. Which of the 101 on-grid utilities are named in public bill-payment biller lists, weighted by customers. Save the pages listed in `data/biller_SOURCE.txt` into `data/billers/` (not redistributed; convert the BDO PDF to `bdo.txt` with `pdftotext -layout`; type the GCash and Maya app lists into `gcash_app.txt` and `maya_app.txt`), then run `python -I data/biller_coverage.py`. Pages change over time, so a later copy may give different counts. Writes `output/biller_coverage_summary.csv` and `output/biller_coverage_by_utility.csv`
- `data/target_verdicts.py` — added in v1.7.0. Share of utility and month-pair cases (January–October 2026) in which converting bills at the national mean, regional mean or utility rate reverses the verdict on a 15% grid-use reduction target, without and with a ±5% borrower departure (needs the local DOE rate workbook). Writes `output/target_verdicts.csv`, `output/target_verdicts_margin.csv` (v1.10.0: reversal shares at true cuts 1 to 10 points from the target) and the customer-weighted `output/target_verdicts_weighted.csv`. From v1.9.0 both files add 95% intervals from a utility-level bootstrap (2,000 resamples, seed 20261210; columns ending `_lo95` and `_hi95`), and `n_utilities` in `target_verdicts.csv` counts only utilities with at least one month pair (115; v1.8.0 reported 120, counting all on-grid utilities in the workbook)
- `output/sample_pacs008.xml` — five example messages
- `output/synthetic_world.csv` — the 10,000 synthetic payments with true quantities and emissions
- `output/portfolio_correlation.csv` — added in v1.10.0. Error in the attributed electricity total when borrower consumption is correlated with the utility rate (correlations 0 to −0.6; written by `run_analysis.py`)

## Run
Tested with Python 3.15 on Windows; package versions are pinned in `requirements.txt`.
```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt      # Windows (macOS/Linux: .venv/bin/python)
python run_all.py   # one command; steps whose local inputs are missing are skipped with a note
```
Place your own copy of `pacs.008.001.08.xsd` (ISO 20022 message archive, Payments Clearing and Settlement V09) in this folder first; it is not redistributed here. Runs in about 20 seconds. The seed is fixed, so results are reproducible.

On Windows, keep the folder path short (for example `D:\iso20022-carbon`). If the full path to `.venv` is too long, lxml and pillow fail with "DLL load failed ... The filename or extension is too long".

## Design
Methods compared (estimators see only message fields plus public averages, never the true tariff, fuel type or quantity):
- **A** spend-only, category-blind: amount × one blended kg CO2/PHP factor
- **B** purpose code known: amount × category factor (DOE grid factor ÷ unweighted mean of the utility rates, ₱13.28/kWh; fuel CO2 factor ÷ average pump price)
- **B-reg** purpose code + payer region: electricity amount ÷ mean utility rate of the payer's region × grid factor; fuel as B
- **C** purpose code + creditor ID: electricity amount ÷ that utility's published tariff × grid factor
- **C2** creditor ID only (added in v1.1.0): as C, but applied to every payment whose creditor ID resolves to a utility in the registry, with or without a purpose code

Scenarios: p = share of messages with a purpose code (0–100%); q = share of coded electricity messages whose creditor ID resolves to a known utility (0, 50, 100%).

## Headline results (base case)
All prices are for October 2026: residential rates of the 101 on-grid distribution utilities in ICSC PRESYO-PH (₱5.33–19.36/kWh, mean ₱13.28; each utility equally likely); DOE weekly pump price ranges for 20–26 October 2026 at 341 monitored locations in five areas (each area equally likely, then each location; price uniform within the location's range; regular diesel and gasoline across grades). Setting `fuel.price_source` to `range` in `params.json` uses the NCR ranges only (diesel ₱88.00–98.50/L, gasoline ₱75.10–101.10/L).

| MAPE per payment (%) | A | B (p=100%) | C (p=100%, q=100%) |
|---|---|---|---|
| Electricity | 17.4 | 12.3 | 2.5 |
| Fuel | 64.1 | 5.8 | 5.8 |
| All | 36.1 | 9.7 | 3.8 |

Method B-reg (purpose code plus the payer's region, p = 100%) gives 7.5% for electricity, 5.8% for fuel and 6.8% for all payments.

Method A misstates category totals (electricity −15.1%, fuel +63.4% at p = 100%); these errors offset in the combined portfolio (+0.8%) under the assumed mix. Methods B and C are within 0.2% of each category's true total at full coverage. Knowing a fuel station's DOE area barely helps (fuel error 5.8% → 5.7%). Excluding the two flagged outlier prices (`fuel.exclude_flagged`) gives 5.7%, because prices vary more within areas than between them.

## Main caveats
- Synthetic payments. Utility rates are real and residential only; the base case weights every utility equally, and `output/weighted_methodB.csv` reweights them by 2022 customer counts. Results depend on the assumptions in `params.json`; `output/analytical_vs_simulated.csv` shows which assumption drives each error.
- Setting `tariff_source` to `synthetic` in `params.json` reproduces the earlier design (20 utilities between ALECO and Meralco).
- C's remaining 2.5% electricity error comes entirely from the assumed ±5% variation within each utility.
- `FUEL` (Fuel/Gas) was registered in ExternalPurpose1Code on 28 Aug 2026 (CR1639). Domestic schemes still need to adopt it; until then, fuel payments cannot be tagged and stay at method A's error.
- CO2 only for fuel; CH4 and N2O excluded. Fuel densities are assumed.


## Schema validation (optional but recommended)
Download the official `pacs.008.001.08.xsd` from the ISO 20022 message archive
(https://www.iso20022.org/catalogue-messages/iso-20022-messages-archive?page=6 → Payments Clearing and Settlement V09 → pacs.008.001.08 → XSD)
and place it in the same folder as `run_analysis.py`. The script then validates every generated document and stops if any is invalid.
The schema is not included in this repository because it is ISO material; download it from the source.

## Message types

The simulation uses pacs.008.001.08 (credit transfer). The data dictionary also maps the direct-debit message pacs.003.001.08 (FIToFICustomerDirectDebitV08, Payments Clearing and Settlement V10 in the ISO 20022 message archive), which has the same purpose, creditor, ultimate creditor and remittance elements plus two direct-debit-only elements (creditor scheme identification and mandate related information). Neither schema file is redistributed here.

## Author
John Goyena Pardiñas, independent researcher · ORCID [0009-0004-1092-671X](https://orcid.org/0009-0004-1092-671X)

## How to cite
If you use this code, data or outputs, please cite:

Pardiñas, J. G. (2026). *iso20022-carbon-msme: Code and data for 'ISO 20022 payment metadata and borrower-level financed emissions: the error in payment-based energy estimates'* (Version v1.14.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.24411217

Version v1.14.0, used in the current manuscript, is https://doi.org/10.5281/zenodo.25440659. Version v1.13.0 is https://doi.org/10.5281/zenodo.25176369. Version v1.12.0 is https://doi.org/10.5281/zenodo.25175428. Version v1.11.0 is https://doi.org/10.5281/zenodo.25174534. Version v1.10.0 is https://doi.org/10.5281/zenodo.25130347. Version v1.9.0 is https://doi.org/10.5281/zenodo.25036500. Version v1.8.0 is https://doi.org/10.5281/zenodo.24992066. Version v1.7.1 is https://doi.org/10.5281/zenodo.24962783. Version v1.7.0 is https://doi.org/10.5281/zenodo.24962228. Version v1.6.0 is https://doi.org/10.5281/zenodo.24923300. Version v1.5.0 is https://doi.org/10.5281/zenodo.24914538. Version v1.4.0 is https://doi.org/10.5281/zenodo.24913902. Version v1.3.0 is https://doi.org/10.5281/zenodo.24507246. Version v1.2.0 is https://doi.org/10.5281/zenodo.24504021. Version v1.1.0, used in the earlier working-paper draft, is https://doi.org/10.5281/zenodo.24412491, and version 1.0.0 is https://doi.org/10.5281/zenodo.24411218. The DOI https://doi.org/10.5281/zenodo.24411217 covers all versions and resolves to the latest.

GitHub's "Cite this repository" button gives the same citation in APA and BibTeX (from `CITATION.cff`).

## Licence
The code and the author's own data and outputs are released under the MIT licence (see `LICENSE`); any copy or substantial portion must keep the copyright notice. Tariff figures in `data/` are transcribed from third-party public sources (ICSC PRESYO-PH, DOE, Meralco, VECO, Davao Light, ALECO) and remain subject to their owners' terms; their sources are listed in `params.json`, the `data/*_SOURCE.txt` files and the comments in `business_tariffs/`.
