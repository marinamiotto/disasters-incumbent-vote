05_DATA EXTRACTION (protocol stage 9; report supplement E)

Input: the 58 included studies (04_FULL TEXT). Each study was extracted twice, independently: by the author it was
allocated to, and by the AI (one conversation per study, PDF attached, fixed prompt).
Read in order:
  01_SETUP (codebook, prompt, allocation)/  extraction_codebook.csv (every field defined), AI_extraction_prompt.txt
                    (fixed prompt), extraction_allocation.csv (58 studies divided at random: 13/12/11/11/11),
                    build_extraction.py (built the five workbooks from the allocation).
  02_AUTHOR EXTRACTION/  EXTRACTION_person_1-5.xlsx, completed before the AI was run; EXTRACTION BY PERSON = the
                    PDFs each author extracted.
  03_AI EXTRACTION/  AI_extraction_txt_person_1-5: the AI's answer for the same studies, saved unedited
                    (<StudyID>_AI_extraction.txt).
  04_SECOND-AUTHOR RESOLUTION/  EXTRACTION_COMPARISON_coordinator.xlsx: author vs AI, field by field (kappa 0.945 on
                    categorical fields, 86.6% exact matches on numbers, 413 discrepancies);
                    RESOLUTION_second_author_person_1-5.xlsx: every discrepancy resolved by a second author against
                    the PDF (RESOLUTION BY SECOND AUTHOR = the PDFs used).
  05_FINAL DATASET (stage 9 output)/  FINAL_DATASET_resolved.xlsx (CURRENT: 96 rows, 58 studies; tab "Resolution
                    log" lists every value changed at resolution) and FINAL_DATASET_variable_table.xlsx (per field:
                    definition and share of final values that came from the AI).
Output: FINAL_DATASET_resolved.xlsx, copied unchanged to 07_SYNTHESIS/01_data/raw.
