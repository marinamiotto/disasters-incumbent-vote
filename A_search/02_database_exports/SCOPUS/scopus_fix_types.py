"""Fix non-standard document-type labels in the Scopus RIS export so that Zotero imports them correctly.
Scopus wrote 330 records with internal labels instead of standard RIS types; only these TY lines change:
  TY  - label.ris.referenceType.BOOK_CHAPTER        -> TY  - CHAP  (305 records)
  TY  - label.ris.referenceType.CONFERENCE_REVIEW.p -> TY  - CONF  (16 records)
  TY  - label.ris.referenceType.SHORT_SURVEY        -> TY  - JOUR  (9 records)
All other content is left unchanged. The original export is not modified: the result is written to a copy.
Usage: python scopus_fix_types.py scopus_2026-11-07.ris scopus_2026-11-07_clean.ris"""
import sys
from collections import Counter

FIX = {"TY  - label.ris.referenceType.BOOK_CHAPTER": "TY  - CHAP",
       "TY  - label.ris.referenceType.CONFERENCE_REVIEW.p": "TY  - CONF",
       "TY  - label.ris.referenceType.SHORT_SURVEY": "TY  - JOUR"}

src, dst = sys.argv[1], sys.argv[2]
lines = open(src, encoding="utf-8", newline="").read().split("\n")
done = Counter()
for i, line in enumerate(lines):
    if line in FIX:
        done[line] += 1
        lines[i] = FIX[line]
open(dst, "w", encoding="utf-8", newline="").write("\n".join(lines))
for k, v in done.items():
    print(f"{v:4d}  {k}  ->  {FIX[k]}")
print("total lines changed:", sum(done.values()))
