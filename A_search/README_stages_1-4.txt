02_SEARCH AND DEDUPLICATION (protocol stages 1-4; report supplement A and B)

Read in order:
  01_SEARCH STRATEGY (stage 1)/      01_SEARCH REGISTER (stage 1).xlsx: one row per source and query string, with
                                     date, limits (none) and number of records returned.
  02_DATABASE EXPORTS (stages 2-3)/  the raw exports of 7 November 2026, one subfolder per source:
                                     SCOPUS 1,997 records; WOS 1,203; ECONLIT 206; IDEAS 16 (one .ris per block);
                                     ZOTERO = the five libraries as merged in Zotero (01_scopus ... 05_wp, where
                                     04_scholar = Google Scholar 262 and 05_wp = SSRN 7). Total 3,691.
                                     Screenshots document each search as run; the small .py scripts in SCOPUS, WOS,
                                     ECONLIT and IDEAS are the fixes applied to each export before import into Zotero
                                     (document-type labels, merged WoS parts, CSV to RIS, RIS cleaning).
  03_DEDUPLICATION (stage 4)/        dedup_2026-11-07 - with hand check.xlsx: the rule-based script's decisions and
                                     the 153 pairs the rules could not settle (AI-assisted, checked by hand: 21 removed,
                                     1 decision reversed = Correction 1 in PROJECT_LOG);
                                     Sample 30 - check of removed duplicates.xlsx: random check of 30 rule-based
                                     removals, 30/30 true duplicates; deduplication_AI_instructions.docx: the prompt.
                                     FINAL RUN 2026-11-20/: the definitive run after the hand check:
                                     records_dedup_2026-11-20.csv = the 2,440 unique records (the output of this
                                     stage), duplicates_log (the 1,251 removed, with the rule and the record kept),
                                     check_manual (the 153 pairs and their decisions), dedup_summary.txt (counts by
                                     rule), dedup_2026-11-20.xlsx (the workbook).
                                     ARCHIVE_ITA/: the scripts (dedup.py, dedup_xlsx.py) and the Italian working
                                     files from which the English versions above were produced.
Result: 1,251 duplicates removed (R1 956, R3a 128, R3b 110, manual 21, R6 11, R2 9, R4 8, R7 5, R5 3);
2,440 unique records (202 without abstract).
Output: FINAL RUN 2026-11-20/records_dedup_2026-11-20.csv, split into the 25 batch files in
03_SCREENING/02_AI SCREENING (stage 6)/inputs.
Numbers: 08_REPORT/REPORT_NUMBERS_coordinator.xlsx, tab "PRISMA flow"; 01_PROTOCOL/PROTOCOL_Appendix_A.
