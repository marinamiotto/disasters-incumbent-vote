03_AUDIT (stage 7): humans check the AI screening on a random 10%, blind to the AI

Result: 244 records audited (10% of 2,440, as the protocol and the MAER-Net guidelines require); agreement human
vs AI 96.3%, Cohen's kappa 0.832; 9 disagreements adjudicated (7 screener-exclude / AI-forward, 2 the reverse);
AI false negatives after adjudication 0 of 211 (false-negative rate 0, exact 95% CI 0-1.7%), so the contingency
(full human screening of the AI exclusions) was not triggered. 29 audited records went to full text; 4 records the
AI had forwarded were excluded at adjudication.

Files
  AUDIT_screening_sheet_1.xlsx ... _5.xlsx     one sheet per screener (sheet k = the author who had pilot sheet k),
                                               49/49/49/49/48 records, no AI decision shown; Q1-Q3, DECISION, CODE,
                                               TAG and a REASON for every record.
  audit_allocation_KEY_coordinator_only.csv    which records went to which screener; kept by the coordinator until
                                               all sheets were in.
  AUDIT ADJUDICATION (stage 7)/                adjudication_assignments.csv (each disagreement to an author other
                                               than its screener), AUDIT_ADJUDICATION_adjudicator_1-5.xlsx (the
                                               decisions, with both original decisions and reasons visible, logged
                                               with date and reason; initial decisions left unchanged), and
                                               AUDIT_RESULTS_coordinator.xlsx (sheet Results = the statistics above).
Sample: drawn from the records outside the pilot with 01_PILOT (stage 5)/screening_draws.py, command "audit",
seed 20886, split at random into five shares.

Procedure followed
  Each screener filled in their own sheet alone, with the pilot rules plus the clarifications in PROJECT_LOG.xlsx,
  without AI tools and without opening 02_AI SCREENING (stage 6)/outputs; decisions were not changed once recorded.
  The coordinator screened their own sheet before opening any AI output, checked every sheet for blanks, then built
  the adjudication file. When in doubt the adjudicator sent the record forward.
