03_SCREENING (protocol stages 5-7; report supplement C)

Input: the 2,440 unique records from 02_SEARCH AND DEDUPLICATION.
Read in order (each subfolder has its own README with the file list):
  01_PILOT (stage 5)/        100 records screened independently by all five authors and by the AI (two runs);
                             Fleiss' kappa 0.664 among authors; consensus meeting fixed the criteria and the
                             AI prompt (AI_prompt_verbatim.txt). AI on the 100: recall 100%, specificity 95.2%,
                             kappa 0.865 against consensus.
  02_AI SCREENING (stage 6)/ the 2,440 records screened by the AI in 25 batches (inputs = records sent,
                             outputs = answers saved unedited, batch_index.csv = log; check_ai_output.py checks
                             completeness). The AI forwarded 316 (65 include + 251 unsure) and excluded 2,124; after the 8
                             human overrides (4 pilot consensus, 4 audit adjudications) 308 went to full text.
  03_AUDIT (stage 7)/        blind audit of a random 10% (244 records): five authors re-screened them without
                             seeing the AI decision (allocation key kept by the coordinator until the end);
                             agreement 96.3%, kappa 0.832, 0 of 211 AI exclusions were wrongly excluded
                             (95% CI 0-1.7%). AUDIT ADJUDICATION: the 9 disagreements decided by a third author;
                             AUDIT_RESULTS_coordinator.xlsx = the statistics quoted in the report.
Output: 308 records sought for retrieval (04_FULL TEXT).
