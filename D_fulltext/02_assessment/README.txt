02_ASSESSMENT: two independent full-text eligibility decisions per retrieved report

Result: 283 reports retrieved at first (5 later found wrong, corrupted or preview-only -> 278 assessed); each read
by two authors independently; 275 reports with both decisions, agreement 93.5%, Cohen's kappa 0.85 (include vs
exclude). Disagreements, missing decisions and "unsure" codes (85 reports) went to a third author (03_ADJUDICATION).

Files
  FULLTEXT_assessment_person_1.xlsx ... _5 (person_4 is .xlsm)   one sheet per author, 112-114 reports each; for every
                                               report Q1-Q4 (the four inclusion criteria) and Retracted, then Include
                                               or Exclude with the code of the first criterion that fails (F1-F5),
                                               and where in the paper the decision comes from.
  FULLTEXT_assessment_ALLOCATION_coordinator_only.xlsx, fulltext_assessment_allocation_KEY.csv
                                               who read what; readers did not know their partner. Versions of the
                                               same study (S01, S02, ...) went to the same pair, one after the other.
  build_assessment.py                          the script that made the allocation
                                               (seed numpy.random.default_rng(202611242)); the sheet order is random,
                                               so a partial assessment would still have been a random sample.
  BY PERSON/PDF_person_1-5                     the PDFs each author read; missing.txt: note that no PDF was
                                               missing from the folders (R0043 and R0442, not retrievable with
                                               Bocconi access, were removed from the assessment: Correction 2).
Rules followed: each author worked only in their own sheet and did not open the others; the AI was not used at this
stage (full-text eligibility was decided by humans only).
