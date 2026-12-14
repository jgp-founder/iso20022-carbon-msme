"""How many on-grid utilities are named billers in public bill-payment lists (first pass, 2026-12-14).

Reads saved copies of public biller pages from data/billers/ (third-party, not redistributed), matches
names to the 101 utilities in ddp_customers_2022.csv, and weights the result by 2022 captive customers.
A listed biller shows that a channel can name the utility. It does not show that payment messages carry
an identifier. Usage: python -I data/biller_coverage.py
"""
import csv, glob, html, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE / "billers"
CHANNELS = {
    "BPI (bank)": ["bpi.html"], "Metrobank (bank)": ["metrobank.html"], "EastWest (bank)": ["eastwest.html"], "BDO (bank)": ["bdo.txt"], "GCash (e-wallet)": ["gcash_app.txt"], "Maya (e-wallet)": ["maya_app.txt"],
    "Bayad (aggregator)": ["bayad.txt"], "ECPay (aggregator)": ["ecpay_p*.html"], "Cebuana Lhuillier (outlet)": ["cebuana.html"],
}
# code -> patterns on the normalised name (upper case, punctuation removed)
A = {
 "ABRECO": "ABRECO|^ABRA ELECTRIC", "AEC": "ANGELES ELECTRIC", "AKELCO": "AKELCO|AKLAN ELECTRIC",
 "ALECO": "ALECO\\b|ALBAY ELECTRIC COOP", "ANECO": "\\bANECO|AGUSAN DEL NORTE ELECTRIC",
 "AURELCO": "AURELCO|AURORA ELECTRIC", "BATELEC I": "BATANGAS ELECTRIC 1\\b|BATELEC (1|I)\\b|BATANGAS (1|I) ELECTRIC",
 "BATELEC II": "\\bBATELEC ?(2|II)\\b|BATANGAS (2|II) ELECTRIC", "BENECO": "BENECO|BENGUET ELECTRIC",
 "BILECO": "BILECO|BILIRAN ELECTRIC", "BLCI": "BLCI|BOHOL LIGHT",
 "BOHECO I": "BOHECO (1|I)\\b|BOHOL (1|I) ELECTRIC", "BOHECO II": "BOHECO (2|II)\\b|BOHOL (2|II) ELECTRIC",
 "CAGELCO I": "CAGELCO (1|I)\\b|CAGAYAN (1|I) ELECTRIC", "CAGELCO II": "CAGELCO (2|II)\\b|CAGAYAN ?(2|II) ELECTRIC",
 "CAMELCO": "CAMELCO|CAMIGUIN ELECTRIC", "CANORECO": "CANORECO|CAMARINES NORTE ELECTRIC",
 "CASURECO1": "CASURECO ?(1|I)\\b|CAMARINES SUR (1|I) ELECTRIC", "CASURECO2": "CASURECO ?(2|II)\\b|CAMARINES SUR (2|II) ELECTRIC",
 "CASURECO3": "CAMARINES SUR ELECTRIC COOPERATIVE( INC)? III\\b|CASURECO ?(3|III)\\b|CAMARINES SUR (3|III) ELECTRIC", "CASURECO4": "CAMARINES SUR ELECTRIC COOPERATIVE( INC)? (4|IV)\\b|CASURECO ?(4|IV)\\b|CAMARINES SUR (4|IV) ELECTRIC",
 "CEBECO I": "CEBECO (1|I)\\b|CEBU (1|I) ELECTRIC", "CEBECO III": "CEBECO (3|III)\\b|CEBU (3|III) ELECTRIC",
 "CELCOR": "CELCOR|CABANATUAN ELECTRIC", "CENECO/NEPC": "CENECO|NEGROS ELECTRIC AND POWER|CENTRAL NEGROS ELECTRIC",
 "CENPELCO": "CENPELCO|CENTRAL PANGASINAN ELECTRIC", "CEPALCO": "CEPALCO|CAGAYAN ELECTRIC POWER",
 "CLPC": "CLPC|COTABATO LIGHT", "COTELCO": "^(?!.*PPALMA).*(\\bCOTELCO\\b|^COTABATO ELECTRIC COOP)",
 "DASURECO": "DASURECO|DAVAO DEL SUR", "DECORP": "DECORP|DAGUPAN ELECTRIC", "DLPC": "DLPC|DAVAO LIGHT",
 "ESAMELCO": "ESAMELCO|EASTERN SAMAR ELECTRIC", "FIBECO": "FIBECO|FIRST BUKIDNON", "FLECO": "FLECO\\b|FIRST LAGUNA ELECTRIC",
 "GUIMELCO": "GUIMELCO|GUIMARAS ELECTRIC", "IEEC": "IBAAN", "IFELCO": "IFELCO|IFUGAO ELECTRIC",
 "ILECO I": "ILOILO ELECTRIC 1\\b|ILECO ?(1|I)\\b|ILOILO (1|I) ELECTRIC", "ILECO II": "ILOILO ELECTRIC 2\\b|ILECO ?(2|II)\\b|ILO ?ILO (2|II) ELECTRIC",
 "ILECO III": "ILOLO III ELECTRIC|ILECO ?(3|III)\\b|ILOILO (3|III) ELECTRIC", "ILPI": "ILPI\\b|ILIGAN LIGHT", "INEC": "\\bINEC\\b|ILOCOS NORTE ELECTRIC",
 "ISECO": "\\bISECO|ILOCOS SUR ELECTRIC", "ISELCO I": "ISELCO (1|I)\\b|ISABELA (1|I) ELECTRIC",
 "ISELCO II": "ISELCO (2|II)\\b|ISABELA (2|II) ELECTRIC", "KAELCO": "KAELCO|KALINGA APAYAO ELECTRIC",
 "LANECO": "\\bLANECO|LANAO DEL NORTE ELECTRIC", "LASURECO": "LASURECO|LANAO DEL SUR ELECTRIC",
 "LEYECO 1/DORELCO": "DORELCO|LEYECO (1|I)\\b|DON ORESTES", "LEYECO II": "LEYTE ELECTRIC 2\\b|LEYECO ?(2|II)\\b|LEYTE (2|II) ELECTRIC",
 "LEYECO IV": "LEYECO ?(4|IV)\\b|LEYTE (4|IV) ELECTRIC", "LEYECO V": "LEYECO ?(5|V)\\b|LEYTE (5|V) ELECTRIC",
 "LUECO": "LUECO\\b|LA UNION ELECTRIC (COMPANY|CO\\b)", "LUELCO": "LUELCO|LA UNION ELECTRIC COOP",
 "MECO": "\\bMECO\\b|MACTAN ELECTRIC", "MERALCO": "MERALCO|MANILA ELECTRIC",
 "MOELCI I": "MOELCI (1|I)\\b|MISAMIS OCCIDENTAL (1|I) ELECTRIC", "MOELCI II": "MOELCI (2|II)\\b|MISAMIS OCCIDENTAL (2|II) ELECTRIC",
 "MOPRECO": "MOPRECO|MOUNTAIN PROVINCE ELECTRIC", "MORE Power": "MORE ELECTRIC|MORE POWER",
 "MORESCO II": "MORESCO (2|II)\\b|MISAMIS ORIENTAL (2|II) ",
 "NEECO I": "NEECO (1|I)\\b|NUEVA ECIJA (1|I) ELECTRIC",
 "NEECO II  AREA I": "NEECO (2|II).*AREA (1|I)\\b|NEECO2A1\\b|NUEVA ECIJA (2|II) ELECTRIC.*AREA (1|I)\\b",
 "NEECO II  AREA II": "NEECO (2|II).*AREA (2|II)\\b|NEECO2A2\\b|NUEVA ECIJA (2|II) ELECTRIC.*AREA (2|II)\\b",
 "NORECO I": "NORECO (1|I)\\b|NEGROS ORIENTAL (1|I) ELECTRIC", "NORECO II": "NORECO (2|II)\\b|NEGROS ORIENTAL (2|II) ELECTRIC",
 "NORSAMELCO": "NORSAMELCO|NORTHERN SAMAR ELECTRIC", "NUVELCO": "NUEVA VIZACAYA|NUVELCO|NUEVA VIZCAYA ELECTRIC",
 "OEDC": "OEDC|OLONGAPO ELECTRICITY", "PANELCO I": "PANGASINAN ELECTRIC 1\\b|PANELCO (1|I)\\b|PANGASINAN (1|I) ELECTRIC",
 "PANELCO III": "PANGASINAN ELECTRIC 3\\b|PANELCO (3|III)\\b|PANGASINAN (3|III) ELECTRIC", "PELCO I": "\\bPELCO ?(1|I)\\b|PAMPANGA (1|I) ELECTRIC",
 "PELCO II": "PELCO (2|II)\\b|PAMPANGA (2|II) ELECTRIC", "PELCO III": "\\bPELCO ?(3|III)\\b|PAMPANGA (3|III) ELECTRIC",
 "PENELCO": "PENELCO|PENINSULA ELECTRIC", "PPALMA": "PPALMA", "PRESCO": "PRESCO\\b|PAMPANGA RURAL ELECTRIC",
 "QUEZELCO I": "QUEZELCO (1|I)\\b|QUEZON (1|I) ELECTRIC", "QUEZELCO II": "QUEZELCO (2|II)\\b|QUEZON (2|II) ELECTRIC",
 "QUIRELCO": "QUIRELCO|QUIRINO ELECTRIC", "SAJELCO": "SAJELCO|SAN JOSE CITY ELECTRIC",
 "SAMELCO I": "(?<!E)SAMELCO (1|I)\\b|^SAMAR (1|I) ELECTRIC", "SAMELCO II": "(?<!E)SAMELCO (2|II)\\b|^SAMAR (2|II) ELECTRIC",
 "SFELAPCO": "SAN FERNANDO ELECTRIC LIGHT|SFELAPCO|SAN FERNANDO LIGHT", "SOCOTECO II": "SOCOTECO (2|II)\\b|SOUTH COTABATO (2|II) ELECTRIC",
 "SOLECO": "SOLECO|SOUTHERN LEYTE ELECTRIC", "SORECO2": "SORECO ?(2|II)\\b|SORSOGON (2|II) ELECTRIC",
 "SUKELCO": "SUKELCO|SULTAN KUDARAT ELECTRIC", "SURNECO": "SURNECO|SURIGAO DEL NORTE ELECTRIC",
 "SURSECO I": "SURSECO (1|I)\\b|SURIGAO DEL SUR (1|I) ELECTRIC", "SURSECO II": "SURSECO (2|II)\\b|SURIGAO DEL SUR (2|II) ELECTRIC",
 "TARELCO I": "TARELCO ?(1|I)\\b|TARLAC ?(1|I) ELECTRIC|TARLAC ELECTRIC COOPERATIVE I\\b",
 "TARELCO II": "TARELCO (2|II)\\b|TARLAC (2|II) ELECTRIC", "TEI": "\\bTEI\\b|TARLAC ELECTRIC INC",
 "VECO": "\\bVECO\\b|VISAYAN ELECTRIC", "ZAMCELCO": "ZAMCELCO|ZAMBOANGA CITY ELECTRIC",
 "ZAMECO I": "ZAMECO (1|I)\\b|ZAMBALES (1|I) ELECTRIC", "ZAMECO II": "ZAMECO (2|II)\\b|ZAMBALES (2|II) ELECTRIC",
 "ZAMSURECO II": "ZAMSURECO (2|II)\\b|ZAMBOANGA DEL SUR (2|II) ELECTRIC", "ZANECO": "ZANECO|ZAMBOANGA DEL NORTE ELECTRIC",
}


def norm(s):
    s = re.sub(r"[^A-Z0-9 ]", " ", s.upper().replace("-", " "))
    s = re.sub(r"(?<=[A-Z]{3})(?=\d\b)", " ", s)  # "QUEZELCO1" -> "QUEZELCO 1"
    return re.sub(r"\s+", " ", s).strip()


def names(patterns):
    out = set()
    for pat in patterns:
        for f in glob.glob(str(SRC / pat)):
            s = pathlib.Path(f).read_text(encoding="utf-8", errors="replace")
            s = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", " ", s)
            for line in re.split(r"<[^>]+>|\n", s):
                t = re.sub(r"\s+", " ", html.unescape(line)).strip()
                if 3 < len(t) < 100:
                    out.add(t)
    return out


def main():
    rows = list(csv.DictReader(open(HERE / "ddp_customers_2022.csv", encoding="utf-8")))
    codes = [r["icsc_code"] for r in rows]
    assert set(codes) == set(A), (set(codes) ^ set(A))
    listed = {c: names(p) for c, p in CHANNELS.items()}
    assert all(listed.values()), "a saved page is missing"
    hit = {}
    for ch, ns in listed.items():
        for code in codes:
            m = sorted(n for n in ns if re.search(A[code], norm(n)))
            if m:
                hit[(code, ch)] = m[0]
    out = HERE.parent / "output"
    with open(out / "biller_coverage_by_utility.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["icsc_code"] + list(CHANNELS) + ["any", "matched_names"])
        for code in codes:
            flags = [int((code, ch) in hit) for ch in CHANNELS]
            w.writerow([code] + flags + [int(any(flags)), " | ".join(sorted({v for (c, _), v in hit.items() if c == code}))])
    weights = {"utilities": [1.0] * len(rows),
               "total_customers": [float(r["captive_customers_total_2022"]) for r in rows],
               "commercial_customers": [float(r["commercial_2022"]) for r in rows]}
    groups = {c: [c] for c in CHANNELS}
    groups["any bank list"] = [c for c in CHANNELS if "(bank)" in c]
    groups["any list"] = list(CHANNELS)
    with open(out / "biller_coverage_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["channel", "utilities_listed", "of"] + [f"share_{k}_pct" for k in weights])
        for g, chs in groups.items():
            flag = [any((c, ch) in hit for ch in chs) for c in codes]
            row = [g, sum(flag), len(codes)] + [round(100 * sum(x for x, h in zip(v, flag) if h) / sum(v), 1) for v in weights.values()]
            w.writerow(row)
            print(*row, sep=" | ")
    print("not found anywhere:", [c for c in codes if not any((c, ch) in hit for ch in CHANNELS)])


if __name__ == "__main__":
    main()
