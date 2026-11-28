"""Converte l'export CSV di EconLit (EBSCO, 'Detailed citation', tutti i campi, abstract inclusi) in RIS per Zotero.
Uso: python econlit_csv_to_ris.py econlit_2026-11-07.csv econlit_2026-11-07_clean.ris
Il contenuto dei campi non viene modificato: cambia solo il formato."""
import sys, pandas as pd
TYPES = {"Journal Article": "JOUR", "Working Paper": "RPRT", "Dissertation": "THES", "Book": "BOOK"}
def split(v, sep=";"):
    return [x.strip() for x in str(v).split(sep) if x.strip()] if pd.notna(v) else []
def num(v):
    s = str(v); return s[:-2] if s.endswith(".0") else s
df = pd.read_csv(sys.argv[1], dtype=str, encoding="utf-8-sig")
out = []
for _, r in df.iterrows():
    L = [f"TY  - {TYPES.get(r.docType, 'GEN')}"]
    L += [f"AU  - {a}" for a in split(r.authors)]
    L.append(f"TI  - {r.title.strip()}")
    if pd.notna(r.publicationDate):
        d = str(r.publicationDate); L.append(f"PY  - {d[:4]}"); L.append(f"DA  - {d[:4]}/{d[4:6]}/{d[6:8]}")
    if pd.notna(r.source): L.append(f"T2  - {r.source.strip()}")
    for tag, col in [("VL", "volume"), ("IS", "issue"), ("SP", "pageStart"), ("EP", "pageEnd")]:
        if pd.notna(r[col]): L.append(f"{tag}  - {num(r[col])}")
    L += [f"SN  - {s}" for s in split(r.issn)]
    L += [f"SN  - {s}" for s in split(r.isbn)]
    if pd.notna(r.doi): L.append(f"DO  - {r.doi.strip()}")
    if pd.notna(r.publisher): L.append(f"PB  - {r.publisher.strip()}")
    if pd.notna(r.publisherLocation): L.append(f"CY  - {r.publisherLocation.strip()}")
    if pd.notna(r.abstract): L.append("AB  - " + " ".join(str(r.abstract).split()))
    L += [f"KW  - {k}" for k in split(r.subjects)]
    L += [f"KW  - {k}" for k in split(r.keywords)]
    if pd.notna(r.language): L.append(f"LA  - {r.language}")
    if pd.notna(r.seriesTitle): L.append(f"T3  - {r.seriesTitle.strip()}")
    L.append(f"AN  - EconLit:{r.accessionNumber}")
    if pd.notna(r.plink): L.append(f"UR  - {r.plink}")
    L.append("DB  - EconLit")
    L.append(f"N1  - Document type: {r.docType}; Peer reviewed: {r.peerReviewed}")
    L.append("ER  - ")
    out.append("\n".join(L))
open(sys.argv[2], "w", encoding="utf-8").write("\n\n".join(out) + "\n")
print("records written:", len(out))
