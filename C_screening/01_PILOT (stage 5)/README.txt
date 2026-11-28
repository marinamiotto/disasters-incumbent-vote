01_PILOT (stage 5): calibration of the screening criteria on 100 records

Result: five authors, Fleiss' kappa 0.664 (forward vs exclude); 75/100 unanimous; the 25 splits settled at the
consensus meeting (23 Nov 2026: criteria clarified, prompt kept). AI on the same 100 records, two runs:
recall 16/16 = 100%, specificity 95.2%, kappa 0.865 against the consensus -> "go" for stage 6.

Files
  PILOT_screening_sheet_1.xlsx ... _5.xlsx   one sheet per screener, filled in independently (initials on the
                                             first tab); nobody opened another sheet before everyone had finished.
  PILOT_consensus_workbook.xlsx              the five decisions side by side and the consensus decision per record.
  PILOT_consensus_with_AI_coordinator_only.xlsx   consensus vs the two AI runs (tabs Agreement, AI vs consensus):
                                             the statistics quoted in the report.
  pilot_records_for_AI.csv                   the same 100 records as sent to the AI (ID, TYPE, TITLE, ABSTRACT;
                                             an empty ABSTRACT means no abstract).
  AI_prompt_verbatim.txt                     the prompt from the protocol, word for word.
  pilot_AI_run1.txt, pilot_AI_run2.txt       the two AI replies, saved unedited.
  pilot_KEY_coordinator_only.csv             which half (keyword-matched / other) each record came from, and its
                                             Zotero key; kept by the coordinator until the pilot was over.
  screening_draws.py                         the script that drew the sample: numpy default_rng(20886),
                                             50 keyword-matched + 50 other records from
                                             02_SEARCH AND DEDUPLICATION/03_DEDUPLICATION/FINAL RUN 2026-11-20/
                                             records_dedup_2026-11-20.csv. Re-running it gives the same 100 records;
                                             the same script later drew the audit sample (it replays the pilot draw first).

AI runs (same settings as every AI session of the project, logged in PROJECT_LOG.xlsx > AI sessions): claude.ai,
new chat outside any Project, memory and past-chat search off, web search and connectors off, Claude Opus 5.5;
the CSV attached, the prompt pasted unchanged, the reply saved verbatim.
