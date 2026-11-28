"""Clean RIS records exported from IDEAS/RePEc (refs.cgi) so Zotero imports them correctly.
Fixes: TT (unsupported in Zotero) -> TI (a second TT, i.e. original-language title, -> N1 note);
strips HTML from abstracts; repairs mojibake (UTF-8 read as Latin-1) and words\nbroken by lost PDF ligatures; trims whitespace; drops 'DO - None' and empty KW;
Y1 'YYYY///Mon' -> PY YYYY + DA YYYY/MM; natural-order author names -> 'Last, First';
retypes HAL theses (tel-) as THES; adds the search tag (e.g. WP-B5) as KW so Zotero assigns it on import.
Usage: python ideas_ris_clean.py TAG input.ris output.ris"""
import re, sys
MONTHS = {m: i for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
# words broken by lost PDF ligatures (ff, fi, fl) in some IDEAS abstracts
LIGATURE_FIXES = {"e ects": "effects", "e ect": "effect", "di erences": "differences",
    "di erence": "difference", "di erent": "different", "bene ted": "benefited",
    "speci cations": "specifications", "bene cial": "beneficial", "in- ow": "inflow", " nds ": " finds "}

def fix_text(v):
    if "\u00c3" in v:  # UTF-8 read as Latin-1 (e.g. 'ThÃ©orie')
        try:
            v = v.encode("latin-1").decode("utf-8")
        except UnicodeError:
            pass
    return v

# compound surnames that the 'last word = surname' rule would split wrongly
SURNAME_OVERRIDE = {"Nima Taheri Hosseinkhani": "Taheri Hosseinkhani, Nima"}

def fix_author(v):
    if "," in v or not v:
        return v
    if v in SURNAME_OVERRIDE:
        return SURNAME_OVERRIDE[v]
    parts = v.split()
    return f"{parts[-1]}, {' '.join(parts[:-1])}" if len(parts) > 1 else v

tag, src, dst = sys.argv[1:4]
out = []
for line in open(src, encoding="utf-8-sig").read().splitlines():
    m = re.match(r"^([A-Z][A-Z0-9])  -(.*)$", line)
    if not m:
        continue
    k, v = m.group(1), fix_text(m.group(2).strip())
    if k == "TY":
        title_seen, rec_start = False, len(out)
    if k == "ER":
        # HAL theses (identifier 'tel-...') are exported as RPRT: retype as THES
        if any(l.startswith("IS  - tel-") for l in out[rec_start:]):
            out[rec_start] = "TY  - THES"
        out += [f"KW  - {tag}", "ER  - ", ""]
        continue
    if k == "DO" and v.lower() in ("", "none"):
        continue
    if k == "KW" and not v:
        continue
    if k == "TT":
        if title_seen:  # second TT = title in original language -> note
            out.append(f"N1  - Original-language title: {v.strip('[]')}")
            continue
        k, title_seen = "TI", True
    if k == "N2":  # drop IDEAS HTML annotations such as <br><small>(...)</small>
        v = re.sub(r"<br>\s*<small>.*?</small>", "", v)
        v = re.sub(r"<[^>]+>", "", v).strip()
        for bad, good in LIGATURE_FIXES.items():
            v = v.replace(bad, good)
    if k in ("A1", "AU"):
        k, v = "AU", fix_author(v)
    if k == "Y1":
        y = re.match(r"(\d{4})(?:/+(\w+))?", v)
        out.append(f"PY  - {y.group(1)}")
        mon = y.group(2)
        if mon and mon[:3] in MONTHS:
            out.append(f"DA  - {y.group(1)}/{MONTHS[mon[:3]]:02d}")
        continue
    out.append(f"{k}  - {v}")
open(dst, "w", encoding="utf-8").write("\n".join(out) + "\n")
