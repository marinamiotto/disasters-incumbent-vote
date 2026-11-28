"""Random draws for title/abstract screening, as specified in the protocol
(Screening > Sampling and sample size > Random draws).

One generator, numpy.random.default_rng(20886), sampling without replacement, in this order:
  1. Pilot: 50 records from the keyword-matched group, then 50 from the rest.
     (Second pilot, only if needed: 100 more records drawn the same way from the records not yet drawn.)
  2. Audit: from all records outside the pilot(s), max(10% of all records rounded up, 100) records.
  3. Allocation: the audit records are shuffled and split into five equal shares, one per author.
Because every later draw continues the same generator, each run replays the earlier draws first,
so the outputs of an earlier stage never change.

Keyword rules: the text searched is the title and abstract of each record, joined by a space and
lower-cased; a missing abstract counts as empty. A record is keyword-matched if its text matches
BOTH regular expressions below. Records are considered in the order of the record file (by ID).

Usage:
  python screening_draws.py <records_dedup_2026-11-20.csv> <output folder> pilot
  python screening_draws.py <records_dedup_2026-11-20.csv> <output folder> pilot2   # only if needed
  python screening_draws.py <records_dedup_2026-11-20.csv> <output folder> audit [--with-pilot2]
"""
import math, re, sys, os
import numpy as np
import pandas as pd

SEED = 20886
HAZARD = re.compile(r"disaster|flood|hurricane|earthquake|wildfire|forest fire|bushfire|storm|tornado|typhoon|cyclone|drought|extreme weather|natural hazard|tsunami|landslide|rainfall|precipitation|volcan")
OUTCOME = re.compile(r"incumben|re-?elect|vote share|vote-share|share of (the )?vote|retrospective|electoral (accountab|punish|reward|support|outcome|consequence|effect|impact|return|fortune|performance|success|penalt|cost|benefit)|punish|vote for (the )?(incumbent|governing|ruling)|governing part|ruling part|mayor")

def load(path):
    d = pd.read_csv(path, dtype=str).fillna("")
    # accept the English or the Italian output of dedup.py
    d = d.rename(columns={"Tipo": "Type", "Titolo": "Title", "Zotero keys": "Zotero keys"})
    for c in ["ID", "Type", "Title", "Abstract", "Zotero keys"]:
        assert c in d.columns, f"column {c} missing"
    d = d.sort_values("ID").reset_index(drop=True)
    text = (d["Title"] + " " + d["Abstract"]).str.lower()
    d["matched"] = [bool(HAZARD.search(t)) and bool(OUTCOME.search(t)) for t in text]
    return d

def draw_pilot(rng, d, taken):
    m = [i for i in d.index[d["matched"]] if i not in taken]
    o = [i for i in d.index[~d["matched"]] if i not in taken]
    pm = list(rng.choice(m, 50, replace=False))
    po = list(rng.choice(o, 50, replace=False))
    return pm, po

def main():
    src, out, stage = sys.argv[1], sys.argv[2], sys.argv[3]
    with_p2 = "--with-pilot2" in sys.argv or stage == "pilot2"
    os.makedirs(out, exist_ok=True)
    d = load(src)
    rng = np.random.default_rng(SEED)
    n = len(d)
    print(f"records: {n}; keyword-matched: {int(d['matched'].sum())}; other: {int((~d['matched']).sum())}")

    taken = set()
    pm, po = draw_pilot(rng, d, taken); taken |= set(pm) | set(po)
    pilots = [("pilot", pm, po)]
    if with_p2:
        pm2, po2 = draw_pilot(rng, d, taken); taken |= set(pm2) | set(po2)
        pilots.append(("pilot2", pm2, po2))

    def write_pilot(name, pm, po):
        key = pd.concat([d.loc[pm].assign(group="keyword-matched"), d.loc[po].assign(group="other")])
        key["draw_order"] = range(1, len(key) + 1)
        key = key.sort_values("ID")
        key[["ID", "Zotero keys", "group", "draw_order"]].to_csv(f"{out}/{name}_KEY_coordinator_only.csv", index=False)
        recs = key[["ID", "Type", "Title", "Abstract"]]
        recs.rename(columns=str.upper).to_csv(f"{out}/{name}_records_for_AI.csv", index=False)
        recs.to_csv(f"{out}/{name}_records.csv", index=False)
        print(f"{name}: {len(recs)} records written")

    if stage in ("pilot", "pilot2"):
        name, a, b = pilots[-1] if stage == "pilot2" else pilots[0]
        write_pilot(name, a, b)
        return

    if stage == "audit":
        size = max(math.ceil(0.10 * n), 100)
        pool = [i for i in d.index if i not in taken]
        audit = list(rng.choice(pool, size, replace=False))
        perm = list(rng.permutation(audit))
        shares = np.array_split(np.array(perm), 5)
        rows = []
        for k, sh in enumerate(shares, start=1):
            for i in sh:
                rows.append({"ID": d.at[i, "ID"], "Zotero keys": d.at[i, "Zotero keys"], "share": k})
        a = pd.DataFrame(rows).sort_values(["share", "ID"])
        a.to_csv(f"{out}/audit_allocation_KEY.csv", index=False)
        for k in range(1, 6):
            ids = a.loc[a["share"] == k, "ID"]
            d[d["ID"].isin(ids)][["ID", "Type", "Title", "Abstract"]].to_csv(f"{out}/audit_share_{k}_records.csv", index=False)
        print(f"audit: {size} records in 5 shares of {[len(s) for s in shares]}")

if __name__ == "__main__":
    main()
