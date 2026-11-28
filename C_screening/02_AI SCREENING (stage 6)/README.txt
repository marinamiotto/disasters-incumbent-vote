02_AI SCREENING (stage 6): the AI screens all 2,440 records on title and abstract (first screener)

Result: 25 batches run on 22-23 Nov 2026 with the pilot prompt unchanged ("go" of 23/11). The AI forwarded 316
records (65 include + 251 unsure) and excluded 2,124. Integrity check passed for every batch (batch 02 needed one
re-run of the records the check flagged: batch_02_AI_output_rerun.txt, logged as its own row).

Files
  inputs/batch_01.csv ... batch_25.csv   all 2,440 records sorted by ID, 100 per batch (the last has 40); columns
                                         ID, TYPE, TITLE, ABSTRACT only. batch_index.csv says which IDs are in which
                                         batch. batch_02_AI_output_RERUN.csv = the records re-sent for batch 02.
  AI_prompt_verbatim.txt                 the prompt from the protocol, word for word; the same text for every batch.
  outputs/batch_XX_AI_output.txt         each AI reply saved unedited (header ID;Q1;Q2;Q3;DECISION;CODE;TAG;REASON,
                                         one line per record).
  check_ai_output.py                     the integrity check required by the protocol: every ID exactly once, every
                                         field an allowed value; writes a _RERUN.csv with any missing/invalid record.

Procedure followed for each batch
  1. New chat on claude.ai, outside any Project, memory and past-chat search off, web search and connectors off,
     Claude Opus 5.5 (default settings).
  2. Batch file attached, the whole prompt pasted unchanged, nothing else written.
  3. Reply checked (first and last line = first and last ID of the batch in batch_index.csv). A reply that stopped
     early was saved as it was and completed by a re-run of the missing records in another new chat.
  4. Reply copied exactly into a plain-text file outputs/batch_XX_AI_output.txt.
  5. One row per batch (and per re-run) in PROJECT_LOG.xlsx > AI sessions.
  6. check_ai_output.py run on every output.
Blinding: the author who ran the batches had completed their own audit sheet (03_AUDIT (stage 7)) before opening
any AI output, and the AI decisions were not shown to the group until all five audit sheets were in.
