"""Deduplication of the records identified for the systematic review
"Do Voters Punish Politicians for Acts of God?" (FSS 20886, group project).

Input : the five Zotero collection exports (CSV, UTF-8), one per source.
Output: records_dedup_<date>.csv   one row per unique record, ready for title/abstract screening
        duplicates_log_<date>.csv  every removed record, the record kept, and the rule applied
        check_manual_<date>.csv    candidate pairs NOT removed automatically (to check by hand)
        dedup_summary_<date>.txt   counts for the PRISMA flow diagram

Principle (PRISMA 2020): only DUPLICATE RECORDS of the same report are removed.
Different versions of a study (working paper vs journal article, thesis vs article,
earlier vs later working paper) are different REPORTS and are kept; they are listed
in check_manual so they can be linked to the same STUDY at full-text stage.

Rules (a pair is merged if ANY rule applies; groups are formed transitively):
  R1  same DOI, provided the two titles are similar (normalised-title similarity >= 85)
      and neither is a correction/retraction notice of the other;
      same DOI with dissimilar titles is not merged and goes to check_manual.
  R2  same repository identifier (SSRN abstract id, arXiv id, HAL id, RePEc handle, Zotero 'Issue:' id).
  R3  both PUBLISHED (journal article in a named journal, book, chapter, conference paper),
      same normalised title + same first-author surname + no conflicting DOIs, and EITHER
      (a) same first page and |year difference| <= 1 (online-first vs issue year), OR
      (b) page missing on at least one side, compatible venue (same journal/book, or one
          venue missing), same year if both records come from the same source, |year
          difference| <= 1 if they come from different sources.
  R5  both PUBLISHED, same normalised title, same venue, same volume and same first page,
      |year difference| <= 1, no conflicting DOIs (catches the same article whose author
      names are written differently by different databases, e.g. compound surnames).
  R6  both from Google Scholar: same normalised title, first author, year and venue
      (the same Scholar hit saved twice, e.g. by two overlapping queries).
  R7  both PUBLISHED, titles nearly identical (similarity >= 95, e.g. punctuation or a
      running head appended), same first author, compatible venue and year as in R3b,
      same first page or page missing.
Venue and page caveats: Scholar page data are ignored (unreliable); for WoS conference
papers the 'Publication Title' holds the organising institution and is ignored.
  R4  both GREY (working paper, preprint, thesis, report, unpublished manuscript):
      same normalised title + same first-author surname + same year + identical
      normalised abstract + no conflicting DOI/identifier.
Kept record in a group: the one with an abstract, then with a DOI, then by source
priority Scopus > WoS > EconLit > Scholar > WP. Missing DOI/abstract of the kept
record are filled from the removed duplicates (logged in column 'Campi integrati').

  M   pairs flagged for manual check and judged DUPLICATO after reading both records
      (decisions file: Key 1, Key 2, Decisione = DUPLICATO / VERSIONE DIVERSA / STUDI DIVERSI, Nota).

Usage: python dedup.py <dir with the 5 csv> <output dir> <date YYYY-MM-DD> [manual_decisions.csv]
"""
import glob, html, re, sys, unicodedata
from collections import defaultdict
import pandas as pd
from rapidfuzz import fuzz, process

SRC = [("Scopus", "01_scopus", "A1"), ("WoS", "02_wos", "A2"), ("EconLit", "03_econlit", "A3"),
       ("Scholar", "04_scholar", None), ("WP", "05_wp", None)]
PRIORITY = {s[0]: i for i, s in enumerate(SRC)}
PUBLISHED_TYPES = {"journalArticle", "book", "bookSection", "conferencePaper"}
GREY_VENUE = re.compile(r"ssrn|working paper|discussion paper|arxiv|nber|mpra|econstor|\bosf\b|preprint|"
                        r"available at|research square|repec|\bideas\b|\bhal\b|manuscript|\.edu\b|\.com\b|"
                        r"policy research working", re.I)

def norm_text(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

NOTICE = re.compile(r"^(corrigendum|erratum|correction|retraction|addendum|expression of concern)\b")
def is_notice(t):  # 'RETRACTED: <title>' is the article itself, 'Retraction: <title>' is a notice
    return bool(NOTICE.match(t))

def norm_doi(s):
    s = (s or "").strip().lower()
    s = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", s)
    s = s.split()[0] if s else ""
    return s.rstrip(".;,")

def first_surname(a):
    a = (a or "").split(";")[0]
    return norm_text(a.split(",")[0]) if a.strip() else ""

def repo_ids(r):
    ids, txt = set(), " ".join([r["Url"], r["Extra"], r["DOI"], r["Number"]])
    m = re.search(r"SSRN\s*(\d{5,})", r["Publication Title"])
    if m:
        ids.add("ssrn:" + m.group(1))
    m = re.search(r"arXiv[:\s]*(\d{4}\.\d{4,5})", r["Publication Title"], re.I)
    if m:
        ids.add("arxiv:" + m.group(1))
    for pat, tag in [(r"ssrn\.com/(?:abstract=|sol3/papers\.cfm\?abstract_id=)(\d+)", "ssrn"),
                     (r"10\.2139/ssrn\.(\d+)", "ssrn"),
                     (r"arxiv[:.\s/]*(?:abs/)?(\d{4}\.\d{4,5})", "arxiv"),
                     (r"repec\.org/p/arx/papers/(\d{4}\.\d{4,5})", "arxiv"),
                     (r"(hal-\d{8}|tel-\d{8})", "hal"),
                     (r"ideas\.repec\.org/([a-z])/([a-z]{3})/([^/]+)/([^/.]+)", "repec")]:
        for m in re.finditer(pat, txt, re.I):
            ids.add(tag + ":" + "/".join(g.lower() for g in m.groups()))
    m = re.search(r"Issue:\s*(\S+)", r["Extra"])
    if m and r["Source"] == "WP":
        ids.add("issue:" + m.group(1).lower())
    return ids

def is_published(r):
    t = r["Item Type"]
    if t not in PUBLISHED_TYPES:
        return False
    if t == "journalArticle":
        pt = r["Publication Title"].strip()
        return bool(pt) and not GREY_VENUE.search(pt)
    return True

STOP = {"of", "the", "and", "in", "on", "for", "a", "an", "de", "la", "le", "des", "und"}
def venue_compatible(a, b):
    a, b = norm_text(a), norm_text(b)
    if not a or not b or a == b:
        return True
    if fuzz.partial_ratio(a, b) >= 85:
        return True
    ta = [w for w in a.split() if w not in STOP]
    tb = [w for w in b.split() if w not in STOP]
    short, long_ = (ta, tb) if len(" ".join(ta)) <= len(" ".join(tb)) else (tb, ta)
    return len(short) == len(long_) and all(l.startswith(x) for x, l in zip(short, long_))

def first_page(r):
    m = re.match(r"\s*([A-Za-z]?\d+)", r["Pages"] or "")
    return m.group(1).lower() if m else ""

ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}
def norm_vol(v):
    v = (v or "").strip().lower()
    if v and all(c in ROMAN for c in v):
        n = 0
        for c, nxt in zip(v, v[1:] + " "):
            n += -ROMAN[c] if nxt in ROMAN and ROMAN[nxt] > ROMAN[c] else ROMAN[c]
        return str(n)
    return re.sub(r"\D", "", v)

def year(r):
    y = re.match(r"\d{4}", r["Publication Year"] or "")
    return int(y.group()) if y else None

# ------------------------------------------------------------------ load
indir, outdir, date = sys.argv[1:4]
decisions = None
if len(sys.argv) > 4:  # optional: manual decisions on the flagged pairs (Key 1, Key 2, Decisione, Nota)
    decisions = pd.read_csv(sys.argv[4], dtype=str, keep_default_na=False)
frames = []
for name, stem, row in SRC:
    f = glob.glob(f"{indir}/*{stem}.csv")
    assert len(f) == 1, f"{stem}: found {f}"
    d = pd.read_csv(f[0], dtype=str, keep_default_na=False)
    d["Source"] = name
    frames.append(d)
    print(f"{name:8s} {len(d):5d}")
df = pd.concat(frames, ignore_index=True)
n0 = len(df)
print(f"{'TOTAL':8s} {n0:5d}")
assert df["Key"].is_unique

# search-row label (registro ID) for each record
def search_label(r):
    if r["Source"] in ("Scopus", "WoS", "EconLit"):
        return {"Scopus": "A1", "WoS": "A2", "EconLit": "A3"}[r["Source"]]
    tags = [t.strip() for t in r["Manual Tags"].split(";") if re.match(r"\s*(GS|WP)-B\d+", t)]
    if r["Source"] == "Scholar" and not tags:
        return "GS-B1 (tag assente in Zotero)"
    return "; ".join(tags)
df["Ricerca"] = df.apply(search_label, axis=1)
df["t"] = df["Title"].map(norm_text)
df["doi"] = df["DOI"].map(norm_doi)
df["fa"] = df["Author"].map(first_surname)
df["yr"] = df.apply(year, axis=1)
df["pub"] = df.apply(is_published, axis=1)
df["abs_n"] = df["Abstract Note"].map(norm_text)
df["ids"] = df.apply(repo_ids, axis=1)
df["fp"] = df.apply(first_page, axis=1)
# Scholar page data are unreliable: treated as missing. WoS conference papers carry the
# organising institution in 'Publication Title': venue treated as missing.
df.loc[df["Source"] == "Scholar", "fp"] = ""
df["venue"] = df["Publication Title"]
df.loc[(df["Source"] == "WoS") & (df["Item Type"] == "conferencePaper"), "venue"] = ""
df["vol"] = df["Volume"].map(norm_vol)

# ------------------------------------------------------------------ union-find
parent = list(range(n0))
def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i
edges = defaultdict(list)  # record -> [(other record, rule)]
def union(i, j, rule):
    edges[i].append((j, rule)); edges[j].append((i, rule))
    a, b = find(i), find(j)
    if a != b:
        parent[b] = a
manual = []  # (i, j, reason)

def doi_conflict(i, j):
    a, b = df.at[i, "doi"], df.at[j, "doi"]
    return bool(a) and bool(b) and a != b

# R1 DOI
for doi, g in df[df["doi"] != ""].groupby("doi"):
    idx = list(g.index)
    for j in idx[1:]:
        i = idx[0]
        if is_notice(df.at[i, "t"]) != is_notice(df.at[j, "t"]):
            manual.append((i, j, "stesso DOI ma uno e' una nota (corrigendum/erratum/retraction notice): non unito"))
        elif fuzz.ratio(df.at[i, "t"], df.at[j, "t"]) >= 85:
            union(i, j, "R1 stesso DOI")
        else:
            manual.append((i, j, "stesso DOI ma titoli diversi: non unito"))

# R2 repository identifiers
by_id = defaultdict(list)
for i, s in df["ids"].items():
    for x in s:
        by_id[x].append(i)
for x, idx in by_id.items():
    for j in idx[1:]:
        if doi_conflict(idx[0], j):
            manual.append((idx[0], j, f"stesso identificativo {x} ma DOI diversi: non unito"))
        else:
            union(idx[0], j, f"R2 stesso identificativo ({x.split(':')[0]})")

# R3/R4 exact normalised title + first author
for (t, fa), g in df[df["t"] != ""].groupby(["t", "fa"]):
    idx = list(g.index)
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            i, j = idx[a], idx[b]
            yi, yj = df.at[i, "yr"], df.at[j, "yr"]
            if doi_conflict(i, j):
                if find(i) != find(j):
                    manual.append((i, j, "stesso titolo e autore, DOI diversi (versioni/ristampe?): non unito"))
                continue
            if df.at[i, "pub"] and df.at[j, "pub"]:
                dy = abs(yi - yj) if yi is not None and yj is not None else 99
                same_src = df.at[i, "Source"] == df.at[j, "Source"]
                pi, pj = df.at[i, "fp"], df.at[j, "fp"]
                ven = venue_compatible(df.at[i, "venue"], df.at[j, "venue"])
                if pi and pj and pi == pj and dy <= 1:
                    union(i, j, "R3a pubblicato: stesso titolo, primo autore, prima pagina, anno +-1")
                elif (not pi or not pj) and ven and (dy == 0 or (dy == 1 and not same_src)):
                    union(i, j, "R3b pubblicato: stesso titolo, primo autore, sede compatibile, anno " + ("uguale" if dy == 0 else "+-1 tra fonti diverse"))
                elif find(i) != find(j):
                    manual.append((i, j, "pubblicato, stesso titolo e autore, ma pagine/sede/anno non coincidono (edizione o sede diversa?): non unito"))
            elif not df.at[i, "pub"] and not df.at[j, "pub"]:
                if yi == yj and df.at[i, "abs_n"] and df.at[i, "abs_n"] == df.at[j, "abs_n"]:
                    union(i, j, "R4 letteratura grigia: stesso titolo, autore, anno e abstract identico")
                elif (df.at[i, "Source"] == df.at[j, "Source"] == "Scholar" and yi == yj
                      and norm_text(df.at[i, "venue"]) == norm_text(df.at[j, "venue"])):
                    union(i, j, "R6 stesso risultato Google Scholar salvato due volte (titolo, autore, anno e sede identici)")
                elif find(i) != find(j):
                    manual.append((i, j, "letteratura grigia, stesso titolo e autore ma anno o abstract diversi/assenti: possibile altra versione, non unito"))
            elif find(i) != find(j):
                manual.append((i, j, "stesso titolo e autore, uno pubblicato e uno grigio: versioni diverse dello stesso studio, non unito"))

# R5 same title + venue + volume + first page (author names written differently)
for t, g in df[(df["t"] != "") & df["pub"] & (df["fp"] != "")].groupby("t"):
    idx = list(g.index)
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            i, j = idx[a], idx[b]
            yi, yj = df.at[i, "yr"], df.at[j, "yr"]
            if (find(i) != find(j) and not doi_conflict(i, j) and df.at[i, "fp"] == df.at[j, "fp"]
                    and df.at[i, "vol"] and df.at[i, "vol"] == df.at[j, "vol"]
                    and yi is not None and yj is not None and abs(yi - yj) <= 1
                    and venue_compatible(df.at[i, "venue"], df.at[j, "venue"])):
                union(i, j, "R5 pubblicato: stesso titolo, sede, volume e prima pagina (autori scritti diversamente)")

# fuzzy candidates (only flagged, never merged): title similarity >= 90
titles = df["t"].tolist()
M = process.cdist(titles, titles, scorer=fuzz.ratio, score_cutoff=90, workers=-1)
seen_pairs = {(min(i, j), max(i, j)) for i, j, _ in manual}
for i in range(n0):
    for j in M[i].nonzero()[0]:
        if j <= i or find(i) == find(j) or (i, j) in seen_pairs:
            continue
        yi, yj = df.at[i, "yr"], df.at[j, "yr"]
        close_year = yi is not None and yj is not None and abs(yi - yj) <= 1
        if not (close_year or df.at[i, "fa"] == df.at[j, "fa"]
                or not df.at[i, "pub"] or not df.at[j, "pub"]):
            continue  # recurring column titles (e.g. 'Commonwealth update') in different years by different authors
        seen_pairs.add((i, j))
        dy = abs(yi - yj) if close_year else 99
        same_src = df.at[i, "Source"] == df.at[j, "Source"]
        pi, pj = df.at[i, "fp"], df.at[j, "fp"]
        if (M[i, j] >= 95 and df.at[i, "pub"] and df.at[j, "pub"] and df.at[i, "fa"] == df.at[j, "fa"]
                and not doi_conflict(i, j) and (dy == 0 or (dy == 1 and not same_src))
                and venue_compatible(df.at[i, "venue"], df.at[j, "venue"])
                and (not pi or not pj or pi == pj)):
            union(i, j, f"R7 pubblicato: titolo quasi identico ({M[i, j]:.0f}), stesso primo autore, sede e anno compatibili")
            continue
        manual.append((i, j, f"titoli molto simili (similarita {M[i, j]:.0f}): controllare"))

# manual decisions: pairs judged DUPLICATO after reading both records are merged
dec_map = {}
if decisions is not None:
    k2i = {k: i for i, k in df["Key"].items()}
    for _, r in decisions.iterrows():
        dec_map[frozenset((r["Key 1"], r["Key 2"]))] = (r["Decisione"], r.get("Nota", ""))
        if r["Decisione"] == "DUPLICATO":
            union(k2i[r["Key 1"]], k2i[r["Key 2"]], "M verifica manuale: " + r.get("Nota", ""))

# ------------------------------------------------------------------ build groups
df["grp"] = [find(i) for i in range(n0)]
def rank(i):
    r = df.loc[i]
    return (r["Abstract Note"].strip() == "", r["doi"] == "", PRIORITY[r["Source"]], i)

keep_rows, log_rows = [], []
for g, sub in df.groupby("grp", sort=False):
    idx = sorted(sub.index, key=rank)
    k = idx[0]
    rec = df.loc[k].copy()
    filled = []
    for j in idx[1:]:
        if not rec["DOI"].strip() and df.at[j, "DOI"].strip():
            rec["DOI"] = df.at[j, "DOI"]; filled.append(f"DOI da {df.at[j, 'Source']}")
        if not rec["Abstract Note"].strip() and df.at[j, "Abstract Note"].strip():
            rec["Abstract Note"] = df.at[j, "Abstract Note"]; filled.append(f"abstract da {df.at[j, 'Source']}")
        rule = "; ".join(sorted({r_ for _, r_ in edges[j]})) or "gruppo transitivo"
        log_rows.append({"Key rimosso": df.at[j, "Key"], "Fonte rimosso": df.at[j, "Source"],
                         "Ricerca rimosso": df.at[j, "Ricerca"], "Titolo rimosso": df.at[j, "Title"],
                         "Anno rimosso": df.at[j, "Publication Year"], "DOI rimosso": df.at[j, "DOI"],
                         "Key tenuto": df.at[k, "Key"], "Fonte tenuto": df.at[k, "Source"],
                         "Titolo tenuto": df.at[k, "Title"], "Regola": rule})
    rec["Fonti"] = "; ".join(sorted({df.at[j, "Source"] for j in idx}, key=PRIORITY.get))
    rec["Ricerche"] = "; ".join(sorted({x.strip() for j in idx for x in df.at[j, "Ricerca"].split(";") if x.strip()}))
    rec["Zotero keys"] = "; ".join(df.at[j, "Key"] for j in idx)
    rec["N record uniti"] = len(idx)
    rec["Campi integrati"] = "; ".join(filled)
    keep_rows.append(rec)

kept = pd.DataFrame(keep_rows)
kept = kept.sort_values(["Publication Year", "Title"], ascending=[False, True]).reset_index(drop=True)
kept.insert(0, "ID", [f"R{i:04d}" for i in range(1, len(kept) + 1)])
key2id = {k: rid for rid, ks in zip(kept["ID"], kept["Zotero keys"]) for k in ks.split("; ")}

# manual-check file (pairs whose records are still separate)
man = []
for i, j, why in manual:
    dec, nota = dec_map.get(frozenset((df.at[i, "Key"], df.at[j, "Key"])), ("", ""))
    if find(i) == find(j) and dec != "DUPLICATO":
        continue
    man.append({"Key 1": df.at[i, "Key"], "Key 2": df.at[j, "Key"],"ID 1": key2id[df.at[i, "Key"]], "Fonte 1": df.at[i, "Source"], "Tipo 1": df.at[i, "Item Type"],
                "Anno 1": df.at[i, "Publication Year"], "Autori 1": df.at[i, "Author"][:80],
                "Titolo 1": df.at[i, "Title"], "Pubblicazione 1": df.at[i, "Publication Title"], "DOI 1": df.at[i, "DOI"],
                "ID 2": key2id[df.at[j, "Key"]], "Fonte 2": df.at[j, "Source"], "Tipo 2": df.at[j, "Item Type"],
                "Anno 2": df.at[j, "Publication Year"], "Autori 2": df.at[j, "Author"][:80],
                "Titolo 2": df.at[j, "Title"], "Pubblicazione 2": df.at[j, "Publication Title"], "DOI 2": df.at[j, "DOI"],
                "Motivo segnalazione": why,
                "Decisione": dec, "Nota": nota})
man = pd.DataFrame(man)
man = man[(man["ID 1"] != man["ID 2"]) | (man["Decisione"] == "DUPLICATO")]
man["pair"] = [frozenset((a, b)) for a, b in zip(man["ID 1"], man["ID 2"])]  # one row per pair of records
man = man.drop_duplicates(subset="pair").drop(columns="pair")
if len(man):
    man = man.sort_values(["Motivo segnalazione", "Titolo 1"])

# ------------------------------------------------------------------ write
out = kept.rename(columns={"Item Type": "Tipo", "Publication Year": "Anno", "Author": "Autori",
                           "Title": "Titolo", "Publication Title": "Rivista / serie",
                           "Abstract Note": "Abstract", "Url": "URL"})
out["Abstract presente"] = (out["Abstract"].str.strip() != "").map({True: "si", False: "NO"})
cols = ["ID", "Fonti", "Ricerche", "Tipo", "Anno", "Autori", "Titolo", "Rivista / serie", "DOI", "URL",
        "Abstract presente", "Abstract", "N record uniti", "Campi integrati", "Zotero keys"]
out = out[cols]
out.to_csv(f"{outdir}/records_dedup_{date}.csv", index=False, encoding="utf-8")
pd.DataFrame(log_rows).to_csv(f"{outdir}/duplicates_log_{date}.csv", index=False, encoding="utf-8")
man.to_csv(f"{outdir}/check_manual_{date}.csv", index=False, encoding="utf-8")

removed = n0 - len(out)
by_rule = {k: int(v) for k, v in pd.Series([r["Regola"].split(" ")[0] for r in log_rows]).value_counts().items()}  # first rule listed
summary = [f"Record in ingresso: {n0}",
           *[f"  {s}: {(df.Source == s).sum()}" for s, _, _ in SRC],
           f"Duplicati rimossi: {removed}  (per regola: {by_rule})",
           f"Record unici dopo la deduplicazione: {len(out)}",
           f"  di cui senza abstract: {(out['Abstract presente'] == 'NO').sum()}",
           f"Coppie segnalate per controllo manuale: {len(man)}"
           + (" (decise: " + str({k: int(v) for k, v in man["Decisione"].value_counts().items()}) + ")"
              if decisions is not None else "")]
open(f"{outdir}/dedup_summary_{date}.txt", "w").write("\n".join(summary) + "\n")
print("\n".join(summary))
assert len(out) + len(log_rows) == n0
