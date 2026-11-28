# Do natural disasters change the vote for the incumbent? — A systematic review and meta-analysis

Federico Catella · Julijan Marc · Marina Miotto · Giulia Pellitta · Edoardo Stronati
MSc in Economic and Social Sciences, Bocconi University — 20886 Foundations of Social Sciences, Module I (group project, November 2026)

This repository holds every file behind the review: the protocol, the search exports and logs, the screening, full-text,
extraction and risk-of-bias sheets with the AI prompts and outputs, the final dataset, the Stata code and its outputs, the
GRADE assessment, the project log and the PRISMA 2020 checklist. Every number in the report can be traced to a file here;
the report's appendices (A–J) use the same letters as the folders below.

**Report:** `report/REPORT.pdf` (LaTeX source in `report/latex/`, compile with `pdflatex main.tex`, three runs).

**Slides:** `report/SLIDES.pdf` (Beamer source in `report/slides_latex/`), presented on 30 November 2026.

## Folders

| Folder | Report appendix | Contents |
|---|---|---|
| `A_search/` | A | Search register (one row per source and query string, with dates, limits and counts); the raw exports of 7 November 2026 from Scopus, Web of Science, EconLit, IDEAS/RePEc and the Zotero libraries (Google Scholar, SSRN), with dated screenshots and the small scripts that fixed each export before import. |
| `B_deduplication/` | B | The rule-based deduplication (scripts in `scripts/`), the AI instructions for the 153 pairs the rules could not settle, the hand check of the 21 AI removals and of a random sample of 30 rule-based removals, and the final run of 20 November 2026 (2,440 unique records, duplicates log, summary). |
| `C_screening/` | C | Stage 5 pilot (five independent screening sheets, consensus workbook, the AI prompt verbatim and its two runs); stage 6 AI screening (25 input batches, 25 output files, batch index, checker script); stage 7 blind audit of a random 10 % (five screening sheets, adjudication sheets, results). |
| `D_fulltext/` | D | Retrieval sheets (allocation, per-person sheets, merged list of the 30 reports not retrieved); independent assessment by two readers per report (per-person sheets, allocation key); third-author adjudication and the final full-text results (`FULLTEXT_RESULTS_coordinator.xlsx`: 86 reports of 58 studies included, 193 excluded with reason codes F1–F5). |
| `E_extraction/` | E | Codebook, AI extraction prompt and allocation; the five author extraction sheets; the 58 AI extraction outputs (one text file per study); the field-by-field comparison and the second-author resolution sheets; the frozen final dataset (`FINAL_DATASET_resolved.xlsx`) and its variable table. |
| `F_risk_of_bias/` | F | ROBINS-E prompts (signalling questions and decision rules), calibration pilot, the five rating sheets, the blind 20 % re-rating with its sample file, and the final judgements (`ROBINS-E_FINAL.xlsx`) with the summary figure. |
| `G_synthesis/` | G | `01_data/` frozen inputs and analysis datasets; `02_code/` the four Stata do-files (`00_master.do` runs everything); `03_output/` the log, results tables, overlap decisions, SWiM table and all figures; `04_rerun_second_author/` the independent re-run (StataNow 19.5) and its file-by-file comparison. |
| `H_grade/` | H | GRADE summary-of-findings assessment, domain by domain. |
| `I_protocol/` | I | The protocol as written on 5 November 2026 (DOCX and PDF) and its search-strategy appendix. Amendments and clarifications are logged in `J_log/PROJECT_LOG.xlsx`. |
| `J_log/` | J | `PROJECT_LOG.xlsx` (amendments, clarifications, corrections, and every AI session with model, date, interface and settings); `REPORT_NUMBERS.xlsx` (every number quoted in the report, with its source file). The filled PRISMA 2020 checklist is Table J30 of the report. |
| `report/` | — | The report and the slides (PDF and LaTeX source), and the Word sources of Table 1, Table 2 and the PRISMA flow diagram. |

File names ending in `_person_1` … `_person_5` are the five authors' individual sheets; the mapping from number to
author was fixed at the start of the project and is the same at every stage. Files marked `coordinator_only` or `KEY`
were the blinding keys (which records went to whom, which half of the pilot was keyword-matched); they are published now
that every stage is closed.

## Reproducing the synthesis

1. Install Stata 18 or later with the `meta` suite (built in).
2. Open `G_synthesis/02_code/00_master.do`, set the global `root` to the path of `G_synthesis` on your computer, and run it.
3. It rebuilds `01_data/analysis_*.csv` from the frozen inputs in `01_data/raw/`, then writes every table and figure to
   `03_output/`. `03_output/synthesis_log.log` is the log of the run reported in the paper;
   `04_rerun_second_author/` shows that an independent run on another machine reproduced every file.

## Use of AI

Following the course guidelines and the MAER-Net 2026 reporting guidelines, an AI assistant (Claude, Anthropic; Opus 5.5
for screening and extraction) was used as the first screener of titles and abstracts (calibrated on a 100-record pilot
and audited blind on a random 10 %), as the second, independent extractor of every included study, to write the
conversion and deduplication scripts and propose decisions for the unresolved duplicate pairs, to help draft the protocol
text and the do-files, and to edit the language of the report. It was not used for full-text eligibility decisions,
risk-of-bias judgements or analytic choices. Every prompt, output and session setting is in folders C, E and J.

## What is not here

The full texts of the 278 reports assessed are under copyright and are not distributed; every included study is
identified by its ID, DOI or URL in Tables D8–D10 of the report.

## Licence

CC BY 4.0 — see `LICENSE.md`.
